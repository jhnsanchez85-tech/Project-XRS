import csv
import io
import json
import zipfile
from xml.etree.ElementTree import ParseError
from openpyxl.utils.exceptions import InvalidFileException
from defusedxml.common import DefusedXmlException
from openpyxl import load_workbook
from pydantic import ValidationError
from fastapi import HTTPException
from .schemas import ProjectInput

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 100


def parse_projects(filename: str, content: bytes) -> list[ProjectInput]:
    if len(content) > MAX_BYTES:
        raise HTTPException(413, 'Maximum import size is 2 MiB')
    ext = filename.rsplit('.', 1)[-1].lower()
    try:
        if ext == 'json':
            rows = json.loads(content)
        elif ext == 'csv':
            rows = list(csv.DictReader(io.StringIO(content.decode('utf-8-sig'))))
        elif ext == 'xlsx':
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                infos = archive.infolist()
                if len(infos) > 1000 or sum(x.file_size for x in infos) > 20 * 1024 * 1024:
                    raise ValueError('Expanded workbook exceeds limit')
                if any('vbaProject' in x.filename or 'externalLink' in x.filename for x in infos):
                    raise ValueError('Macros and external links are unsupported')
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=False, keep_links=False)
            try:
                sheet = workbook.active
                if sheet is None:
                    raise ValueError('Workbook requires a worksheet')
                iterator = sheet.iter_rows(values_only=False)
                headers = [cell.value for cell in next(iterator)]
                if len(set(headers)) != len(headers):
                    raise ValueError('Duplicate headers')
                rows = []
                for index, cells in enumerate(iterator):
                    if index >= MAX_ROWS:
                        raise ValueError('Maximum 100 projects')
                    if any(cell.data_type == 'f' for cell in cells):
                        raise ValueError('Formulas are unsupported')
                    if any(cell.value is not None for cell in cells):
                        rows.append(dict(zip(headers, [cell.value for cell in cells])))
            finally:
                workbook.close()
        else:
            raise ValueError('Use CSV, XLSX or JSON')
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
            raise ValueError('Import must contain 1–100 projects')
        validated=[];errors=[]
        for index,row in enumerate(rows,start=2 if ext in ('csv','xlsx') else 1):
            try:
                if isinstance(row,dict):
                    row=dict(row)
                    for field in ('start_date','end_date'):
                        if row.get(field)=='': row[field]=None
                validated.append(ProjectInput.model_validate(row))
            except ValidationError as exc:
                errors.extend({'loc':['body','rows',index,*error['loc']],'msg':error['msg'],'type':error['type']} for error in exc.errors())
        if errors: raise HTTPException(422,errors)
        return validated
    except (ValueError, TypeError, KeyError, StopIteration, UnicodeError, zipfile.BadZipFile, ValidationError, InvalidFileException, DefusedXmlException, ParseError, NotImplementedError):
        raise HTTPException(422, 'Invalid import. Use name and description only; 1–100 rows; no formulas.') from None
