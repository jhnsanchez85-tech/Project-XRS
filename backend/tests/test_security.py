import io
import json
import pytest
from openpyxl import Workbook
from app.auth import current_user, User
from app.main import app
from app.science import FrozenEngine, ScienceUnavailable, present
from app.imports import parse_projects
from fastapi import HTTPException


def test_projects_are_isolated(client):
    p = client.post('/projects', json={'name': 'Private project'}).json()
    app.dependency_overrides[current_user] = lambda: User('bob', 'participant')
    assert client.get('/projects').json() == []
    assert client.put('/projects/'+p['id'], json={'name':'Stolen'}).status_code == 404
    assert client.delete('/projects/'+p['id']).status_code == 404
    assert client.get('/projects/'+p['id']+'/scenarios').status_code == 404
    assert client.post('/projects/'+p['id']+'/scenarios',json={'name':'Intrusion'}).status_code == 404


def test_role_escalation_and_participant_leak_are_blocked(client):
    assert client.post('/projects',json={'name':'X','role':'administrator'}).status_code == 422
    assert client.get('/research/export').status_code == 403
    assert client.get('/research/summary').status_code == 403
    assert client.post('/scenarios/any/recommendations').status_code == 403


def test_authentication_required(client):
    del app.dependency_overrides[current_user]
    assert client.get('/projects').status_code == 401
    assert client.get('/projects',headers={'Authorization':'Bearer invalid'}).status_code == 401


def test_body_limit(client):
    assert client.post('/projects',content=b'x'*140000,headers={'Content-Type':'application/json'}).status_code==413


def test_consent_and_missing_engine_fail_closed(client):
    assert client.get('/study/consent').json()['open'] is False
    assert client.post('/study/consent',json={'accepted':True,'version':'anything'}).status_code == 503
    assert client.post('/study/trials',json={}).status_code == 503
    assert client.post('/study/trials/no/events',json={'name':'evidence_opened'}).status_code == 503
    with pytest.raises(ScienceUnavailable):
        FrozenEngine().recommend({})


def test_condition_projection_does_not_leak_private_annotations():
    # Serialization fixture only; not a recommendation, score, or benchmark result.
    raw = [{'id':'serialization-fixture','title':'fixture','score':0,'decomposition':{},
            'explanation':'public','evidence':[],'contrastive':'public','counterfactual':'public',
            'private_expert_annotations':'NEVER EXPOSE'}]
    assert list(present(raw,'A')[0]) == ['id','title']
    assert list(present(raw,'B')[0]) == ['id','title','score','decomposition']
    assert 'counterfactual' in present(raw,'C')[0]
    for condition in 'ABC':
        assert 'NEVER EXPOSE' not in json.dumps(present(raw,condition))
        assert present(raw,condition)[0]['id'] == raw[0]['id']
    with pytest.raises(ValueError):
        present(raw,'D')


@pytest.mark.parametrize('name,content',[
    ('x.json',b'{"name":"not an array"}'),('x.json',b'[{"name":"x","owner_id":"bob"}]'),
    ('x.csv',b'name,description\n,empty'),('x.exe',b'x'),('x.json',b'[]'),
    ('x.json',json.dumps([{'name':'x'}]*101).encode()), ('x.xlsx',b'not a workbook')])
def test_bad_imports_rejected(name,content):
    with pytest.raises(HTTPException):
        parse_projects(name,content)


def test_import_atomic_and_xlsx_formulas_rejected(client):
    response = client.post('/imports',files={'file':('x.json',b'[{"name":"valid"},{"name":""}]','application/json')})
    assert response.status_code == 422
    assert client.get('/projects').json() == []
    workbook = Workbook()
    workbook.active.append(['name','description'])
    workbook.active.append(['=1+1','formula'])
    out = io.BytesIO();workbook.save(out)
    with pytest.raises(HTTPException):
        parse_projects('x.xlsx',out.getvalue())


def test_valid_imports_and_risk_validation(client):
    for name,data in [('x.csv',b'name,description\nProject,Context'),('x.json',b'[{"name":"Project"}]')]:
        assert len(parse_projects(name,data)) == 1
    p = client.post('/projects',json={'name':'P'}).json()
    assert client.post('/projects/'+p['id']+'/scenarios',json={'name':'S','risks':[{'name':'R','impact':2,'probability':.5}]}).status_code == 422
    assert client.post('/projects/'+p['id']+'/scenarios',json={'name':'S','context':{'sector':'construction'},'constraints':{'budget':'limited'}}).status_code == 201
