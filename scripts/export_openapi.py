"""Generate public API documentation without requiring a live provider or engine."""
import json
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app.main import app
schema=app.openapi()
(root/'docs/openapi.json').write_text(json.dumps(schema,indent=2)+'\n',encoding='utf-8')
rows=['# API reference','', 'Canonical business routes use `/v1`. Interactive documentation is at `/docs`; schema is at `/openapi.json`. Bearer Supabase access tokens are required for protected operations. Database roles determine authorization. Public policy/consent/readiness endpoints never authorize enrollment or scientific execution by themselves.','', '| Method | Route | Operation |','| --- | --- | --- |']
for path,operations in schema['paths'].items():
    for method,operation in operations.items():
        if method in ('get','post','put','patch','delete'):
            rows.append(f"| {method.upper()} | {path} | {operation.get('summary','')} |")
rows+=['','Imports require preview then confirmation. Project/scenario DTO fields and validation bounds are defined in the generated schema. Start a study trial with `{}`: operational scenario IDs are rejected. The server selects the frozen package, period and condition. Evaluation stores the approved instrument version; ten SUS responses are required only in the final period. Research exports accept `study_id`; different protocols cannot be silently pooled. CSV and JSON longitudinal exports remain restricted pseudonymized research data.','', 'Recommendation services accept zero to five authentic results. Missing or failed scientific validation returns an unavailable response or an explicitly failed persisted run. Run idempotency keys cannot be reused for a different input. Failed runs never carry fabricated scores. HTTP 428 requires current approved terms; 401 invalid/expired/revoked session; 403 forbidden role/consent; 409 conflict/integrity gate; 422 invalid schema; 429 quota; 503 unavailable dependency.']
(root/'docs/api.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
print('OpenAPI and route reference generated')
