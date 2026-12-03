# ProjectXRS

**A Knowledge-Grounded and Context-Aware Explainable Recommender System for Project Management Decisions**

Jhon Wilder Sanchez Obando · Nestor Dario Duque Mendez · Luis Ariosto Serna Cardona

## Release status

Application source and engineering documentation are published here. This is an implemented application candidate, not a scientifically validated or production-approved release. No public Vercel or Render application URL has been verified. See [publication status](docs/PUBLICATION.md).

The original author-provided v2.1 package has now been located and reproduced locally. The original harness and application bridge reproduce all 600 ordered Top-5 identities, with maximum bridge score error 0.0 against the deposited reference. A private installation is required; missing or invalid scientific artifacts still return HTTP 503. See [original-engine integration and validation](docs/deposited-integration.md). Study enrollment remains closed pending approved consent, evaluation instruments and trusted study packages. No scoring substitute, participant responses or research results have been fabricated.

## Application

- English Next.js, React and TypeScript interface with accessible forms, responsive navigation, loading/error/empty states and distinct Platform user and Researcher workspaces.
- Supabase signup, email verification, login and password recovery. FastAPI verifies asymmetric JWTs and confirmed email; authoritative PostgreSQL profiles enforce roles and ownership.
- Project CRUD, archive/restore, filters, validated CSV/XLSX/JSON import with preview and deduplication, immutable scenario versions, persisted runs and decisions.
- Risk probability/impact visualization with a data table, operational metrics and score/evidence charts restricted to authentic engine outputs. Fictional import examples are explicitly technical test data.
- Consent-gated A/B/C workspace, six counterbalanced sequences, 30-person enrollment cap, shared recommendation snapshots, condition filtering, interaction/task metrics, SUS and evaluation instruments. Research publication requires approved materials and trusted scientific packages.
- Research administration, audited roles, restricted pseudonymized longitudinal export and aggregate export suppressing groups smaller than five. Operational projects, research identity links and frozen benchmarks remain separate.
- PostgreSQL migrations, RDFLib integration boundary, Docker, GitHub Actions, Vercel/Render configuration, unit/integration/browser tests and operational documentation.

## Local development

Requirements: Docker Compose, Node 22+, pnpm 11.25.0, Python 3.12 and an external Supabase project.

1. Copy `.env.example` to `.env` and supply database/Supabase configuration. Use only the publishable/anon key in frontend configuration; never expose a service-role key or commit runtime environment files.
2. Enable Supabase email confirmation and asymmetric ES256/RS256 signing keys. Configure exact local authentication redirect URLs for your installation.
3. Supply versioned English terms/privacy text before registration. A local technical-testing notice does not constitute approved research consent or production legal policy.
4. Run `docker compose up --build`. The migration service applies migrations under an advisory lock with an immutable checksum journal. Never edit an applied migration.
5. Open http://localhost:3000. API documentation: http://localhost:8000/docs. `/health` reports engine readiness.

For non-Docker operation, install `backend/requirements.lock.txt` in a virtual environment, set the environment variables, run `python migrate.py` inside `backend`, then `uvicorn app.main:app --reload --port 8000`. In `frontend`, configure `.env.local`, run `pnpm install --frozen-lockfile --config.strictDepBuilds=false`, then `pnpm dev`.

New verified accounts receive `platform_user`. Selecting Researcher at login does not grant researcher access. Bootstrap the first administrator through an operator database connection; subsequent role administration is audited. Platform users cannot enroll themselves as study participants.

## Verification and documentation

Backend: `python -m pytest -q` from `backend`; set `TEST_POSTGRES_URL` to a dedicated disposable database for PostgreSQL integration coverage. Frontend: `pnpm lint`, `pnpm test:unit`, `pnpm typecheck`, `pnpm build`, then install Playwright Chromium and run `pnpm test:e2e`. Hosted CI also runs dependency audits, secret checks and encrypted backup/restore coverage with matching PostgreSQL 16 client tools.

Tests using serialization or provider transport fixtures establish application behavior, not scientific fidelity or live Supabase account verification. Local Supabase configuration is connected; a real signup and verification-email round trip remains unverified.

See [architecture](docs/architecture.md), [API](docs/api.md), [accounts](docs/accounts.md), [technical testing and charts](docs/technical-testing.md), [verification evidence](docs/verification.md), [security](docs/security.md), [operations](docs/operations.md), [deployment](docs/deployment.md), [research protocol](docs/research-protocol.md) and [scientific reproducibility gates](docs/reproducibility.md).
