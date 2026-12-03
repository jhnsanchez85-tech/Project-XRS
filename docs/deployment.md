# Vercel + Render deployment

Source publication is complete. The public frontend is https://project-xrs.vercel.app and the Render API is https://projectxrs-api.onrender.com. Both returned HTTPS 200 on December 3, 2026; the API reported `engine_ready=true`, version `2.1`, after canonical startup validation. The frontend uses the real API and Supabase public configuration. Exact production CORS and Supabase redirect configuration are being verified; live registration, email confirmation and authenticated project workflows remain separate acceptance checks. The temporary Render PostgreSQL 16 instance has four migrations and a restricted runtime role; it expires January 1, 2027. See [original-engine integration](deposited-integration.md). Research collection remains closed.

## Database and backend

Provision a private PostgreSQL database with TLS and a dedicated application role. Run `python backend/migrate.py` with a separate MIGRATION_DATABASE_URL to apply migrations 001–004 using the checksum journal and advisory lock. Do not manually rerun numbered files. See operations.md for runtime grants and backup/restore commands. Use a distinct disposable database for tests; never set `TEST_POSTGRES_URL` to production. Convert the provider's DSN to `postgresql+psycopg://...` for SQLAlchemy, preserving SSL query parameters.

Connect the application source repository to Render using `render.yaml`. Set `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and exact `FRONTEND_ORIGIN` through Render's secret management. Set the original frozen artifacts up through a restricted build pipeline or read-only mounted disk, preserving original licensing/privacy. `render.yaml` does not upload artifacts or apply migrations. Ensure UID 10001 can read them. Keep `STUDY_ENABLED=false` until scientific and protocol validation is signed off.

Supply frozen engine dependencies using their authentic lock; do not assume the web application's Python dependencies reproduce the scientific environment. Set `ARTIFACT_DIRECTORY` and independently verified `ARTIFACT_MANIFEST_SHA256`. Set approved consent/instrument configuration and durable pseudonym secret only for an authorized study. Restart all workers after an approved release/configuration change.

## Frontend

Create a Vercel project with root directory `frontend`, framework Next.js and Node 22+. `frontend/vercel.json` contains install/build commands. Set `NEXT_PUBLIC_API_URL` to the verified Render HTTPS origin and set Supabase public project URL/key. Public env values are baked into the frontend build; redeploy after a change. Never place API service credentials in these variables.

Set the exact production Vercel origin as Supabase site URL and allowlisted redirect URL. Enable email confirmation and test delivery with a controlled account. Set the same origin in backend CORS. Confirm password reset emails return to the application, `PASSWORD_RECOVERY` opens the password update form, and an expired or unverified session is denied.

## Release verification

1. Run CI with PostgreSQL concurrency test enabled and dependency audits passing.
2. Reproduce the canonical engine benchmark and verify ordered identities/scores and all three projections against original artifacts.
3. Test two separate verified accounts: neither can list/edit/delete the other's projects or scenarios. Test researcher/export privilege and attempted metadata role escalation.
4. Verify consent rejection, withdrawal, study closure, cap/balancing and no writes before consent; complete a controlled three-period journey with approved English consent and instruments.
5. Review generated public explanation text for private annotations. Validate the RDF evidence source projection.
6. Review keyboard navigation, focus, zoom/reflow, screen readers, contrast and error announcements against WCAG 2.2 AA.
7. Load the actual public HTTPS frontend and backend, verify auth/recovery, imports and persistence across restarts, and record literal URLs and verification date. Only then report a successful deployment.

Back up PostgreSQL and test recovery before recruitment. Document how closed/withdrawn studies, participant deletion requests and key rotation are handled. Do not copy live data into CI or scientific fixtures.
