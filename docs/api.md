# API reference

Operational CSV/XLSX/JSON schemas, validation, preview and conflict-resolution contracts are documented in [project-imports.md](project-imports.md). Local documentation must not be treated as proof that its revision is deployed.

Canonical business routes use `/v1`. Interactive documentation is at `/docs`; schema is at `/openapi.json`. Bearer Supabase access tokens are required for protected operations. Database roles determine authorization. Public policy/consent/readiness endpoints never authorize enrollment or scientific execution by themselves.

| Method | Route | Operation |
| --- | --- | --- |
| GET | /v1/health | Health |
| GET | /v1/me | Me |
| PATCH | /v1/me | Update Profile |
| GET | /v1/projects | Projects |
| POST | /v1/projects | Create Project |
| PUT | /v1/projects/{identifier} | Edit Project |
| DELETE | /v1/projects/{identifier} | Remove Project |
| GET | /v1/projects/{identifier} | Project Detail |
| GET | /v1/projects/{identifier}/scenarios | Scenarios |
| POST | /v1/projects/{identifier}/scenarios | Create Scenario |
| POST | /v1/scenarios/{identifier}/recommendations | Recommendations |
| GET | /v1/study/consent | Consent Document |
| POST | /v1/study/consent | Enroll |
| DELETE | /v1/study/consent | Withdraw |
| GET | /v1/study/status | Study Status |
| POST | /v1/study/trials | Start Trial |
| GET | /v1/study/trials/{identifier} | Trial View |
| POST | /v1/study/trials/{identifier}/events | Event |
| POST | /v1/study/trials/{identifier}/evaluation | Evaluate |
| GET | /v1/research/summary | Summary |
| GET | /v1/research/export | Export |
| GET | /v1/research/export/aggregate | Aggregate Export |
| POST | /v1/study/trials/{identifier}/pause | Pause Trial |
| POST | /v1/study/trials/{identifier}/resume | Resume Trial |
| POST | /v1/study/trials/{identifier}/abandon | Abandon Trial |
| POST | /v1/me/deletion-requests | Request Deletion |
| PATCH | /v1/projects/{identifier}/status | Project Status |
| PUT | /v1/scenarios/{identifier} | Edit Scenario |
| GET | /v1/scenarios/{identifier}/versions | Versions |
| POST | /v1/runs | Create Run |
| GET | /v1/runs/{identifier} | Run Detail |
| GET | /v1/projects/{identifier}/runs | History |
| POST | /v1/runs/{identifier}/decision | Record Decision |
| GET | /v1/projects/{identifier}/export | Export Project |
| GET | /v1/imports/template | Import Template |
| POST | /v1/imports/preview | Preview Import |
| POST | /v1/imports/{identifier}/confirm | Confirm Import |
| GET | /v1/policies | Policies |
| POST | /v1/me/terms | Accept Terms |
| POST | /v1/me/revoke-sessions | Revoke Sessions |
| POST | /v1/me/incidents | Report Incident |
| GET | /v1/admin/users | Users |
| PATCH | /v1/admin/users/{identifier}/role | Change Role |
| GET | /v1/admin/requests | Account Requests |
| PATCH | /v1/admin/requests/{identifier} | Review Request |
| GET | /v1/admin/incidents | Incidents |
| PATCH | /v1/admin/incidents/{identifier} | Resolve Incident |
| GET | /v1/admin/audit | Audit Events |
| GET | /v1/ready | Ready |
| GET | /v1/research/studies | Studies |
| POST | /v1/research/studies | Draft Study |
| POST | /v1/research/studies/{identifier}/publish | Publish Study |
| POST | /v1/research/studies/{identifier}/close | Close Study |
| GET | /v1/research/variable-dictionary | Variable Dictionary |

Imports require preview then confirmation. Project/scenario DTO fields and validation bounds are defined in the generated schema. Start a study trial with `{}`: operational scenario IDs are rejected. The server selects the frozen package, period and condition. Evaluation stores the approved instrument version; ten SUS responses are required only in the final period. Research exports accept `study_id`; different protocols cannot be silently pooled. CSV and JSON longitudinal exports remain restricted pseudonymized research data.

Recommendation services accept zero to five authentic results. Missing or failed scientific validation returns an unavailable response or an explicitly failed persisted run. Run idempotency keys cannot be reused for a different input. Failed runs never carry fabricated scores. HTTP 428 requires current approved terms; 401 invalid/expired/revoked session; 403 forbidden role/consent; 409 conflict/integrity gate; 422 invalid schema; 429 quota; 503 unavailable dependency.

Project import accepts English field names and explicit Spanish aliases: `nombre` → `name`, `descripcion` → `description`, `tipo` → `project_type`, `fase` → `phase`, `objetivos` → `objectives`, `responsable` → `responsible`, `inicio` → `start_date`, `fin` → `end_date`, `estado` → `status`, and `restricciones` → `operational_constraints`. Accents and surrounding header whitespace are normalized. Unknown fields and alias collisions are rejected. `Activo`/`active` and `Archivado`/`archived` map to the corresponding project status; this does not change scientific context or rankings. UTF-8 CSV supports comma, semicolon and tab separators. XLSX dates and blank optional text cells are normalized; formulas, macros and external links remain rejected. JSON must be an array. Header-only templates contain no projects and return a specific HTTP 422 message. Confirmation creates the projects directly and preserves import status. Duplicate project content is skipped without changing an existing project's status. User files and operational records never enter the research benchmark or source repository.
