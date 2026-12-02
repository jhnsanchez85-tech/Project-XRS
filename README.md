# ProjectXRS

**A Knowledge-Grounded and Context-Aware Explainable Recommender System for Project Management Decisions**

Jhon Wilder Sanchez Obando Â· Nestor Dario Duque Mendez Â· Luis Ariosto Serna Cardona

## Release status

This is an implemented application candidate, **not a scientifically validated or production-approved release**. The supplied [scientific repository](https://github.com/jhnsanchez85-tech/Project-XRS) returned GitHub's `This repository is empty` response during inspection on December 1, 2026. The original frozen v2.1 engine, Gold Standard, ranking configuration, canonical outputs, approved consent and localized evaluation instruments are absent. No algorithm, recommendations, benchmark measurements, participant responses, or results have been fabricated.

Recommendation endpoints return HTTP 503 until a reviewed adapter and trusted artifacts pass canonical checks. Study enrollment is closed by default. No public deployment has been performed or verified.

## Included

- Next.js, React, TypeScript workspace with an English-only UI, responsive navigation, accessible forms, error/loading/empty states, project CRUD, file import, scenario entry and conditional recommendation rendering.
- Supabase registration, verification email redirects, password sign-in, recovery and password update. FastAPI verifies asymmetric JWTs and checks email confirmation with Supabase. Roles are assigned in PostgreSQL, never by the client.
- PostgreSQL schema migration; ownership enforcement; bounded CSV/XLSX/JSON imports; strict risk/schema validation; research records separate from project and frozen benchmark storage.
- Six balanced A/B/C sequences, 30-person enrollment cap, consent/withdrawal, immutable recommendation snapshots shared across conditions, server-side condition filtering, ratings, SUS storage/scoring, elapsed task time and interaction counts.
- Research summary, an identity-free aggregate export with groups smaller than five participants suppressed, and a separate restricted longitudinal JSON export. The latter omits account IDs, project/scenario text and exact timestamps, but retains a pseudonym; it must be treated as restricted pseudonymized data, not claimed to be irreversibly anonymous. Aggregate export contains only condition-level counts, mean ratings and task completion rates.
- Fail-closed scientific integration contract; RDFLib public graph helper; Docker Compose, GitHub Actions, Vercel and Render configuration; backend and browser tests.

## Local development

Requirements: Docker Compose, Node 22+, pnpm 11.25.0, Python 3.12. Supabase is an external auth service; this compose stack does not provision it.

1. Copy `.env.example` to `.env`. Supply Supabase project URL and publishable/anon key for backend and frontend. The public key is deliberately browser-visible; **never use a service-role key**. Enable email confirmation, strong password policy, and provider rate limits in Supabase.
2. Add `http://localhost:3000` to Supabase's allowed auth redirect URLs and set the site URL. Use asymmetric signing keys (ES256 or RS256); legacy shared-secret JWTs are intentionally unsupported.
3. Run `docker compose up --build`. The migration service runs `python migrate.py`, applying migrations 001–004 under an advisory lock with an immutable checksum journal. Use a separate operator connection; never edit an applied migration. Set approved English terms/privacy versions and text before enabling registration. The backend never automatically creates production tables.
4. Open `http://localhost:3000`; API docs: `http://localhost:8000/docs`; liveness: `/health`. `engine_ready` is false until scientific validation passes.

To run without Docker:

```sh
python -m venv .venv
# Activate the environment using your shell's activation command.
pip install -r backend/requirements.lock.txt
# Set DATABASE_URL and the other variables from .env.example in the environment.
cd backend
python migrate.py
uvicorn app.main:app --reload --port 8000
```

In another terminal, copy `frontend/.env.example` to `frontend/.env.local`, then:

```sh
cd frontend
pnpm install --frozen-lockfile --config.strictDepBuilds=false
pnpm dev
```

Project imports accept an array in JSON or columns named `name` and optional `description` in CSV/XLSX. Maximum 100 rows and 2 MiB; all rows must validate. Preview is mandatory before confirmation; confirmation is atomic and repeated files/content are deduplicated. Example JSON: `[{"name":"My project","description":"Project context"}]`. This is user data, never a benchmark case.

Scenario context and constraints currently use JSON text editors with schema validation. Their scientific vocabulary and mapping must be finalized against the original engine input schema. They are deliberately not presented as an established ProjectXRS ontology.

## Roles

The interface is fixed to English with no language selector or Spanish UI resources. Login visibly distinguishes **Platform user** and **Researcher** workspaces. Choosing a workspace never grants a role: the backend reads the authoritative database profile. A platform account attempting researcher login is signed out with an access explanation.

New verified accounts receive `platform_user`. They can manage their own projects/scenarios and request the authentic engine's full public explanations, but cannot read research summaries, exports or participant records. Researcher/admin accounts additionally access research administration and exports. A database operator assigns `researcher`, `administrator`, or the separate `participant` study role using parameterized SQL against `profiles`, after verifying the account UUID. Administrators can manage other roles through the audited administrator workspace. Role changes revoke existing sessions and cannot grant administrators to themselves or convert prior platform exposure into study participation. Bootstrap the first administrator with an operator connection. Existing participant assignments are preserved by migration 002. Participants only access recommendations inside their assigned study period, preventing a bypass of condition A/B through the ordinary recommendation endpoint. Platform accounts are not automatically research participants and cannot enroll themselves in the controlled study.

## Scientific integration and research launch

Follow [reproducibility](docs/reproducibility.md) and [research protocol](docs/research-protocol.md). Do not enable a study merely to preview the UI. The fixed engine contract is a boundary awaiting adaptation to the real API, not a claim that the original engine is integrated. The canonical benchmark must be supplied and independently reviewed; the application cannot establish authenticity by hashing files it generated itself.

## Verification

```sh
cd backend
python -m pytest -q
# Set TEST_POSTGRES_URL to a dedicated disposable PostgreSQL database to run concurrency coverage.
cd ../frontend
pnpm typecheck
pnpm build
pnpm exec playwright install chromium
pnpm test:e2e
pnpm audit --prod
```

See [verification results](docs/verification.md) for executed checks and remaining release gates. Browser tests for missing dependencies use transport fixtures; they are not scientific or participant data. Tests under `backend/tests` use serialization fixtures solely to verify access controls and projections, never to claim recommendation fidelity.

See [account access](docs/accounts.md), [architecture](docs/architecture.md), [API guide](docs/api.md), [security](docs/security.md) and [deployment](docs/deployment.md). The repository is not automatically pushed to the scientific repository.


## Completed protocol implementation

Canonical business API: `/v1`; `/docs` exposes its OpenAPI schema. Unversioned compatibility routes are hidden from OpenAPI. Projects support detailed fields, filters, archive/restore and JSON export. Scenarios have immutable versions. Decision runs preserve input version, idempotency key, engine fingerprint, ordered identity, results or explicit failure; decisions are persisted without editing engine scores. Imports provide CSV/XLSX/JSON templates, row/field errors, preview, confirmation and deduplication. Deep links restore project and run views.

Profiles support English preferences, compact layout, approved terms acceptance, session revocation and deletion requests. Administrators review roles, incidents, deletion queues and append-only audits. Deletion requests are queued for an authorized retention/Auth operation; submitting a request does not claim that personal data has already been erased.

Study drafts require versioned approved English consent and SUS/evaluation instruments. Publishing requires the independently trusted, manifest-covered `study-packages.json`, original scientific fingerprint, package snapshots and all six condition plans. Operational projects cannot become study tasks. Identity links use a private database schema; consent is append-only. Enrollment is capped and counterbalanced under PostgreSQL locks. Integrity failures block a session. Pause/resume, abandonment, idempotent events, ratings, SUS and task metrics are supported. Exports exclude withdrawn/blocked enrollments; aggregate groups below five are suppressed. Multiple study protocols require explicit export selection.

See [current verification](docs/verification.md), [operations](docs/operations.md) and [scientific launch gates](docs/reproducibility.md). No external production service or scientific dependency is silently substituted.

## December 2 local testing update

Supabase public configuration is now connected in the local installation. Email signup is enabled with confirmation required; a complete live registration/email flow still requires the operator to create and verify an account. The local testing notice is not approved research consent or production legal policy. See [technical testing](docs/technical-testing.md) for fictional import files, persisted risk charts, authentic-output score charts and researcher aggregates/SUS. GitHub publication is pending Contents write permission (the integration returned HTTP 403).
