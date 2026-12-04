import csv
import io
import json
import zipfile
import unicodedata
from datetime import datetime
from xml.etree.ElementTree import ParseError
from openpyxl.utils.exceptions import InvalidFileException
from defusedxml.common import DefusedXmlException
from openpyxl import load_workbook
from pydantic import ValidationError
from fastapi import HTTPException
from .schemas import ProjectImportInput

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 100

ALIASES = {'nombre': 'name', 'descripcion': 'description', 'tipo': 'project_type',
           'fase': 'phase', 'objetivos': 'objectives', 'responsable': 'responsible',
           'inicio': 'start_date', 'fin': 'end_date', 'estado': 'status',
           'restricciones': 'operational_constraints'}


class ImportFormatError(ValueError):
    pass


def normalize_row(row):
    if not isinstance(row, dict):
        return row
    result = {}
    for key, value in row.items():
        if not isinstance(key, str) or not key.strip():
            raise ImportFormatError('Every column must have a header; check separators and column counts.')
        key = ''.join(c for c in unicodedata.normalize('NFKD', key.strip().lower()) if not unicodedata.combining(c))
        key = ALIASES.get(key, key)
        if key in result:
            raise ImportFormatError('Duplicate columns map to the same project field: ' + key)
        if key in ('start_date', 'end_date'):
            if value == '': value = None
            if isinstance(value, datetime): value = value.date()
        elif key == 'status':
            value = {'activo': 'active', 'archivado': 'archived'}.get(str(value).strip().lower(), str(value).strip().lower()) if value else 'active'
        elif key == 'operational_constraints' and isinstance(value, str):
            try: value = json.loads(value) if value.strip() else {}
            except json.JSONDecodeError: raise ImportFormatError('operational_constraints must contain a JSON object.') from None
        elif value is None and key in ('description', 'project_type', 'phase', 'objectives', 'responsible'):
            value = ''
        result[key] = value
    return result


def parse_projects(filename: str, content: bytes) -> list[ProjectImportInput]:
    if len(content) > MAX_BYTES:
        raise HTTPException(413, 'Maximum import size is 2 MiB')
    ext = filename.rsplit('.', 1)[-1].lower()
    try:
        if ext == 'json':
            rows = json.loads(content.decode('utf-8-sig'))
        elif ext == 'csv':
            text = content.decode('utf-8-sig')
            try: dialect = csv.Sniffer().sniff(text[:8192], delimiters=',;\t')
            except csv.Error: dialect = csv.excel
            reader = csv.DictReader(io.StringIO(text), dialect=dialect, strict=True)
            if reader.fieldnames and len(set(reader.fieldnames)) != len(reader.fieldnames):
                raise ImportFormatError('Duplicate column headers are not allowed.')
            try: rows = list(reader)
            except csv.Error as exc:
                raise ImportFormatError(f'CSV row {reader.line_num}: {exc}') from None
        elif ext == 'xlsx':
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                infos = archive.infolist()
                if len(infos) > 1000 or sum(x.file_size for x in infos) > 20 * 1024 * 1024:
                    raise ImportFormatError('Expanded workbook exceeds the 20 MiB safety limit.')
                if any('vbaProject' in x.filename or 'externalLink' in x.filename for x in infos):
                    raise ImportFormatError('Macros and external links are unsupported.')
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=False, keep_links=False)
            try:
                sheet = workbook.active
                if sheet is None:
                    raise ImportFormatError('Workbook requires a worksheet.')
                if sheet.max_row and sheet.max_row>10000 or sheet.max_column and sheet.max_column>100:
                    raise ImportFormatError('Worksheet dimensions exceed the safety limit (10,000 rows / 100 columns). Remove unused formatting.')
                iterator = sheet.iter_rows(values_only=False)
                header_cells = next(iterator)
                if any(cell.data_type == 'f' for cell in header_cells):
                    raise ImportFormatError('Formula cells are not allowed, including column headers.')
                headers = [cell.value for cell in header_cells]
                while headers and headers[-1] is None: headers.pop()
                if len(set(headers)) != len(headers):
                    raise ImportFormatError('Duplicate column headers are not allowed.')
                rows = []
                row_numbers = []
                for index, cells in enumerate(iterator):
                    if any(cell.data_type == 'f' for cell in cells):
                        column = next(cell.column_letter for cell in cells if cell.data_type == 'f')
                        raise ImportFormatError(f'Row {index+2}, column {column}: formula cells are not allowed. Replace formulas with values.')
                    if any(cell.value is not None for cell in cells[len(headers):]):
                        raise ImportFormatError('Every populated column must have a header.')
                    if any(cell.value is not None for cell in cells):
                        if len(rows)>=MAX_ROWS:
                            raise ImportFormatError('Import is limited to 100 projects.')
                        rows.append(dict(zip(headers, [cell.value for cell in cells[:len(headers)]])))
                        row_numbers.append(index+2)
            finally:
                workbook.close()
        else:
            raise ImportFormatError('Choose a CSV, XLSX or JSON file.')
        if not isinstance(rows, list):
            raise ImportFormatError('JSON must contain an array of project objects.')
        if not rows:
            raise ImportFormatError('No projects found. This file contains only headers or an empty list. Include at least one project row.')
        if len(rows) > MAX_ROWS:
            raise ImportFormatError('Import is limited to 100 projects.')
        validated=[];errors=[]
        for position,row in enumerate(rows):
            index = row_numbers[position] if ext == 'xlsx' else position + (2 if ext == 'csv' else 1)
            try:
                validated.append(ProjectImportInput.model_validate(normalize_row(row)))
            except ValidationError as exc:
                errors.extend({'loc':['body','rows',index,*(error['loc'] or ('end_date',))],'msg':error['msg'],'type':error['type']} for error in exc.errors())
            except ImportFormatError as exc:
                field=['operational_constraints'] if str(exc).startswith('operational_constraints') else []
                errors.append({'loc':['body','rows',index,*field],'msg':str(exc),'type':'value_error'})
        if errors: raise HTTPException(422,errors)
        return validated
    except ImportFormatError as exc:
        raise HTTPException(422, str(exc)) from None
    except json.JSONDecodeError as exc:
        raise HTTPException(422, f'Invalid JSON at line {exc.lineno}, column {exc.colno}.') from None
    except StopIteration:
        raise HTTPException(422, 'No projects found. The workbook is empty.') from None
    except (ValueError, TypeError, KeyError, StopIteration, UnicodeError, zipfile.BadZipFile, ValidationError, InvalidFileException, DefusedXmlException, ParseError, NotImplementedError):
        raise HTTPException(422, 'Could not read this file. Use a UTF-8 CSV, a valid XLSX workbook or a JSON array of projects; maximum 100 rows and no formulas.') from None
