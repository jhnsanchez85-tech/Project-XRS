# Operational project import contract

This workflow creates user-owned operational projects. It does not import scientific benchmark rows or generate recommendations.

1. `GET /v1/imports/template?format=csv|xlsx|json`: authenticated download with a clearly fictional example row; replace it before uploading.
2. `POST /v1/imports/preview`: `multipart/form-data` with exactly the file field `file`. Send the Supabase bearer token; let the browser generate the multipart boundary. Do not set a JSON Content-Type for FormData.
3. Successful HTTP 201 returns `id`, `rows`, `status`, `expires_at`, `already_imported`, and `conflicts` (`row`, `kind`, `message`). Validation is atomic: errors return HTTP 422 and no project is created. Preview expires after 24 hours.
4. `POST /v1/imports/{id}/confirm`, optional JSON body `{"selected_rows":[1,2],"allow_name_conflicts":[2]}`. Row numbers in this selection are one-based preview positions. Omitted body retains the compatibility behavior of selecting all rows, but unresolved same-name conflicts return 409. The frontend defaults conflicts to unselected. Exact duplicates are skipped; different projects sharing a name require an explicit keep-separate choice. No existing project is overwritten. Response includes imported count, duplicates, skipped and project_ids. Reconfirmation creates nothing.
5. Fetch `GET /v1/projects` after confirmation and again after refresh/sign-in to verify persistence.

The required field is `name`: nonempty trimmed text, maximum 160 characters. Optional description/objectives: 4,000; responsible: 160; project_type/phase: 80. Type and phase support free-text **operational labels**, including user-defined labels; they do not select or validate scientific engine domain codes. Unsupported scientific context must be rejected by the separate scenario/engine boundary, never inferred during import.

Dates are optional ISO `YYYY-MM-DD`, with end_date on or after start_date. XLSX date cells are accepted. Status is active/archived (default active). Constraints are a JSON object of at most 30 string values; nonempty names up to 80 characters and values up to 2,000. In CSV/XLSX encode the object as JSON text in one cell; in JSON use an object. No owner_id or arbitrary unknown fields are accepted.

English fields: name, description, project_type, phase, objectives, responsible, start_date, end_date, status, operational_constraints.

Spanish aliases: nombre, descripcion, tipo, fase, objetivos, responsable, inicio, fin, estado, restricciones. Header accents/whitespace are normalized. Activo and Archivado map to active/archived; user text is preserved. Mapping two headers to one field is an error.

CSV must be UTF-8 (BOM optional), comma/semicolon/tab delimited. JSON must be an array of project objects. XLSX uses the active worksheet with row-1 headers; formula cells, macros, external links, excess expanded ZIP size and extreme worksheet dimensions are rejected. Maximum file size 2 MiB, maximum 100 nonempty projects. Headers-only files contain no projects and receive a descriptive error. JSON BOMs, Excel empty optional cells and Excel dates are normalized.

Validation errors contain `detail` items with `loc=["body","rows",record_row,column]` and `msg`. JSON record rows start at 1; CSV/XLSX start after the header (2); XLSX blank-row gaps are retained in error locations. Formula errors identify worksheet row and column letter. Syntax/file/container errors identify the file-level reason rather than inventing a project row. The frontend formats these as “Row N, column field: reason”.

401 means missing/invalid session; 428 means current platform terms must be accepted in the profile; 403 means forbidden role/access; 404 means another user's/nonexistent preview; 409 means conflict/expired preview; 413 means oversized input; 422 means validation; 429 means quota; 503 means database/API dependency unavailable. Terms must be accepted by the user, not automatically by import code.

Synthetic test fixtures are permitted in isolated tests. Real user files, credentials, expert annotations and private scientific artifacts must never be committed. Production verification must use a real authenticated session; local tests or a 401 response cannot establish import success.
