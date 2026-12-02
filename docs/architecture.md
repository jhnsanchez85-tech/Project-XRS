# Architecture

```mermaid
flowchart LR
  U[Browser: Next.js / React] -->|email / PKCE| S[Supabase Auth]
  U -->|Bearer access token| A[FastAPI]
  A -->|JWKS + confirmed user check| S
  A -->|owner / role constrained queries| P[(PostgreSQL)]
  A -->|reviewed adapter, server only| E[Frozen ProjectXRS v2.1]
  E --> F[Read-only scientific artifacts]
  E --> G[RDFLib: reviewed public graph]
  A --> C[Condition A/B/C projection]
  C --> U
```

`frontend/components/workspace.tsx` implements the workspace, with deep-link routes in `app/[...path]/page.tsx`. Versioned FastAPI routers separate professional, research and administrative operations. The browser uses Supabase PKCE and sends access tokens in Authorization headers. FastAPI verifies issuer, audience, expiry, signature and authoritative email confirmation. Database roles are independent of browser-controlled Supabase user metadata.

`projects` and `scenarios` belong to one account. API access always checks project ownership, including nested scenario routes; researcher privilege does not grant access to other users' projects. Frozen research files live outside both the source tree and project database, mounted read-only. User project imports never mutate the benchmark.

`enrollments` stores pseudonymized study progression; `private_identity.participant_links` stores the separate account linkage under row policies. Append-only consent records preserve approved document versions/hashes. Published studies reference manifest-covered frozen task packages. `trials` stores package snapshots, identities and instrument versions. Counterbalanced package plans preserve recommendation identity across the three conditions without using operational project data. The only participant read route applies a server-selected condition projection; there is no public raw snapshot route. Historical completed periods cannot be reopened through the API.

Enrollment assignment is serialized with a PostgreSQL advisory transaction lock. Each of the six permutations gets five participants in the initial cohort of 30. An enrollment row lock serializes trial creation, completion, interaction writes and withdrawal. Unique constraints protect one trial per period. A withdrawal leaves records intact for protocol retention but excludes them from export and denies further collection. Deletion/retention rules must be established in approved consent before recruitment.

`knowledge.py` provides RDFLib parsing of a trusted local Turtle graph with a fixed subject lookup. It accepts no user SPARQL and fetches no remote URI. Wiring the original engine's RDF evidence to its public output requires the unavailable engine and a reviewed adapter. Never parse the private expert graph into a browser response.

Deploy frontend to Vercel, API to Render, and database to a private PostgreSQL service. Supabase Auth need not share the application database. Server startup runs integrity and canonical checks once per worker. Liveness is independent of scientific readiness so the UI can explain an unavailable engine. A production readiness decision must inspect `engine_ready` and the study's consent/instrument state.

ScenarioVersion, DecisionRun and Decision preserve operational input/output provenance separately from study packages. ImportBatch implements preview/confirmation and owner-scoped deduplication. AuditLog excludes response bodies. Request limits combine bounded ingress buffering, per-worker peer caps and atomic PostgreSQL account quotas. The runtime DB role has no ownership or RLS bypass. Migration checksums are immutable; backups are encrypted and restored only into fresh disposable databases by the operator tool.
