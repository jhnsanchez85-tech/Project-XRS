# Local verification — December 1, 2026

Actual checks on Windows with PostgreSQL 16.16, restricted application role and loopback services:

- Backend: 49 passed, 1 skipped. Included PostgreSQL concurrent allocation, real RLS with a non-owner role, immutable version guards, durable quotas, file validation, ownership, consent/integrity/condition isolation and encrypted backup/restore. The skipped check requires the missing canonical scientific release. FastAPI test client emitted a dependency deprecation warning.
- Connected Playwright: 12 passed across Chromium desktop and Pixel 7 emulation. Included project editing/archive/deletion, immutable scenarios, import preview/deduplication, deep links, role isolation, session invalidation and automated axe checks on authenticated forms/navigation. Provider transport was controlled; real external Supabase email and sign-in were not tested.
- Frontend unit checks: four passed. Production compilation and TypeScript checks passed. Public browser checks: eight passed across desktop/mobile, including English under a Spanish browser locale, keyboard navigation and deep-link reloads. Total browser checks: 20 passed. Real-provider tests were not run.
- Local operational CRUD load: 10 concurrent sessions, 200 requests, zero errors; p50 0.1799 s, p95 0.3609 s, maximum 0.5137 s. This is a local smoke test, not a hosting SLA, 30-user capacity certification or scientific benchmark.
- Encrypted backup round trip restored schema/data and migration records into a new disposable PostgreSQL database. Selected table counts and RLS flags matched. Production recovery permissions, off-site storage and key recovery still require operator rehearsal.

Machine-readable nonsecret reports are in validation/. No recommendations, expert annotations, participant answers or research outcomes were invented. Automated accessibility checks do not certify WCAG conformance; manual assistive-technology review is still required.

Release blockers: original frozen engine/source/license, Gold Standard/ranking/canonical/RDF artifacts, trusted frozen study packages, approved English policies/consent/instruments and ethics reference, real Supabase configuration and email tests, public Vercel/Render deployment verification. Scientific startup and study gates remain closed. Public deployment has not been claimed.

Production dependency audit: frontend reported zero known advisories; backend OSV snapshot contains no reported vulnerabilities. Source secret scan and Ruff checks passed. These checks do not establish absence of all security defects.


## December 2, 2026 follow-up

- Backend: 49 passed, one canonical-release test skipped; four frontend unit tests passed. TypeScript, source lint and both controlled/real-provider production builds passed. One attempt to reuse the Windows .next directory failed with EPERM; the final local build succeeded in a new ignored .next-live directory.
- Controlled browser suite: 14 passed, including persisted fictional scenario risk plots and reloads. Public suite: eight passed with the actual Supabase-configured frontend. Total browser tests: 22 passed. Provider transport remains controlled in authenticated browser tests; no live user password, signup or email confirmation has been fabricated.
- Public Supabase settings: HTTP 200, email signup enabled, email confirmation required, JWKS ES256. API readiness: HTTP 200, database/auth/policies configured, development environment, scientific_ready=false. Local-evaluation notices are explicitly not institutional research consent or production-approved legal policies.
- Added fictional JSON/CSV examples, input risk matrix with accessible exact-value table, saved-run metrics, authentic-output-only score chart and researcher condition means/overall SUS with small-group suppression. No scientific engine outputs or participant observations were generated.
- GitHub documentation publication attempt returned HTTP 403 (integration lacks repository Contents write access). No remote commit or public deployment is claimed.


## Original-engine integration revision � December 2, 2026

The original author-provided v2.1 package was subsequently located. Its 59 deposited checksums, both canonical hashes, 600 ordered Top-5 identities and original XAI fidelity checks passed. The application bridge has maximum canonical score error 0.0. The separate authentic-release test passed with the trusted private manifest installed (1 passed); the ordinary backend suite passed with disposable PostgreSQL coverage (55 passed, 1 canonical skip when not configured). Frontend lint, 4 unit tests, TypeScript and production builds passed. This revision also addresses an early connected-navigation race discovered by the browser suite; 16 connected browser tests and 8 public browser tests now pass on desktop/mobile. The connected suite uses controlled provider transport with real API/JWT/PostgreSQL; it does not prove live Supabase email registration. The local test server has a 20-connection budget, so browser workers are bounded to two and API pools to five per process. Hosted deployment remains in progress. See [deposited integration](deposited-integration.md) for provenance, exact environment, scope and private hosting. No participant responses were generated.
