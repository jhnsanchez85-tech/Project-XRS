import csv
import io
import json
import pytest
from fastapi import HTTPException
from openpyxl import Workbook
from app.imports import parse_projects


def workbook(headers, rows):
    book = Workbook()
    book.active.append(headers)
    for row in rows:
        book.active.append(row)
    stream = io.BytesIO()
    book.save(stream)
    book.close()
    return stream.getvalue()


@pytest.mark.parametrize('format', ['csv', 'xlsx', 'json'])
def test_spanish_project_fields_dates_and_status_are_preserved(format):
    row = {'nombre': 'Import fixture', 'descripción': 'Declared context', 'tipo': 'Software',
           'fase': 'Planning', 'estado': 'Archivado', 'inicio': '2026-01-01', 'fin': '2026-12-31'}
    if format == 'json':
        content = json.dumps([row]).encode()
    elif format == 'csv':
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(row), delimiter=';')
        writer.writeheader()
        writer.writerow(row)
        content = stream.getvalue().encode('utf-8-sig')
    else:
        content = workbook(list(row), [list(row.values())])
    actual = parse_projects('fixture.' + format, content)[0]
    assert actual.name == 'Import fixture'
    assert actual.description == 'Declared context'
    assert actual.project_type == 'Software'
    assert actual.status == 'archived'
    assert actual.start_date.isoformat() == '2026-01-01'
    assert actual.end_date.isoformat() == '2026-12-31'


@pytest.mark.parametrize('name,content', [
    ('empty.csv', b'name,description\n'),
    ('empty.xlsx', workbook(['name', 'description'], [])),
    ('empty.json', b'[]'),
])
def test_empty_template_reports_no_project_rows(name, content):
    with pytest.raises(HTTPException) as error:
        parse_projects(name, content)
    assert error.value.status_code == 422
    assert 'No projects found' in error.value.detail


def test_alias_collisions_and_unknown_security_fields_are_rejected():
    with pytest.raises(HTTPException) as error:
        parse_projects('fixture.json', b'[{"name":"One","nombre":"Two"}]')
    assert 'Duplicate columns' in error.value.detail[0]['msg']
    with pytest.raises(HTTPException) as error:
        parse_projects('fixture.json', b'[{"nombre":"One","owner_id":"another-user"}]')
    assert error.value.detail[0]['loc'][-1] == 'owner_id'


def test_import_confirmation_creates_projects_directly_and_preserves_status(client):
    content = json.dumps([{'nombre': 'Imported fixture', 'estado': 'Archivado'},
                          {'nombre': 'Active fixture', 'estado': 'Activo'}]).encode()
    preview = client.post('/v1/imports/preview', files={'file': ('projects.json', content)})
    assert preview.status_code == 201
    assert client.get('/v1/projects').json() == []
    result = client.post('/v1/imports/' + preview.json()['id'] + '/confirm')
    assert result.json()['imported'] == 2
    projects = client.get('/v1/projects').json()
    assert {p['name']: p['status'] for p in projects} == {
        'Imported fixture': 'archived', 'Active fixture': 'active'}
    assert client.post('/v1/imports/' + preview.json()['id'] + '/confirm').json()['imported'] == 0


@pytest.mark.parametrize('format', ['csv', 'xlsx', 'json'])
def test_downloaded_templates_round_trip_through_preview_confirm_and_fresh_read(client, format):
    template = client.get('/v1/imports/template?format='+format)
    assert template.status_code == 200
    preview = client.post('/v1/imports/preview', files={'file': ('template.'+format, template.content)})
    assert preview.status_code == 201, preview.text
    assert len(preview.json()['rows']) == 1
    confirmed = client.post('/v1/imports/'+preview.json()['id']+'/confirm')
    assert confirmed.json()['imported'] == 1
    assert len(client.get('/v1/projects').json()) == 1


def test_same_name_conflicts_require_explicit_keep_or_skip_and_exact_duplicates_are_detected(client):
    client.post('/v1/projects', json={'name':'Synthetic repeated name', 'description':'Existing context'})
    rows=[{'name':'Synthetic repeated name','description':'New context'}, {'name':'Unique synthetic project'}, {'name':'Unique synthetic project'}]
    preview=client.post('/v1/imports/preview',files={'file':('conflicts.json',json.dumps(rows).encode())}).json()
    assert [(c['row'],c['kind']) for c in preview['conflicts']]==[(1,'same_name'),(3,'exact_duplicate')]
    assert client.post('/v1/imports/'+preview['id']+'/confirm').status_code == 409
    assert len(client.get('/v1/projects').json()) == 1
    result=client.post('/v1/imports/'+preview['id']+'/confirm',json={'selected_rows':[1,2],'allow_name_conflicts':[1]})
    assert result.json()['imported'] == 2
    assert result.json()['duplicates'] == 1
    assert len(client.get('/v1/projects').json()) == 3


@pytest.mark.parametrize('row,column', [
    ({'name':'Test','start_date':'12/01/2026'},'start_date'),
    ({'name':'Test','operational_constraints':{'budget':{'nested':'unsupported'}}},'operational_constraints'),
    ({'name':'Test','phase':'x'*81},'phase'),
    ({'name':'Test','project_type':'x'*81},'project_type'),
])
def test_invalid_fields_include_project_row_and_column(row,column):
    with pytest.raises(HTTPException) as error:
        parse_projects('invalid.json', json.dumps([row]).encode())
    assert error.value.status_code == 422
    assert error.value.detail[0]['loc'][:4] == ['body','rows',1,column]


def test_xlsx_formula_error_uses_real_sheet_row_and_column():
    with pytest.raises(HTTPException) as error:
        parse_projects('invalid.xlsx',workbook(['name','description'],[['Fine','Context'],['Bad','=1+1']]))
    assert 'Row 3, column B' in error.value.detail


def test_malformed_csv_quotes_report_csv_row():
    with pytest.raises(HTTPException) as error:
        parse_projects('invalid.csv', b'name,description\nTest,"unfinished')
    assert error.value.status_code == 422
    assert 'CSV row' in error.value.detail
