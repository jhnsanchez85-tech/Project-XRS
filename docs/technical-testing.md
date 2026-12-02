# Technical testing and observed metrics

The local installation is connected to the operator-created Supabase project. Email signup is enabled, email confirmation remains required, and the public JWKS advertises ES256. The site is `http://127.0.0.1:3000`; allowed redirects are the exact loopback roots for 127.0.0.1 and localhost. No wildcard, service-role key or database password is needed in the browser.

This setup uses a clearly labeled **local technical testing notice**, not approved institutional research consent or a production legal policy. Use fictional project inputs only. Authentication is processed by Supabase; project inputs and account identifiers are stored in the local PostgreSQL database. Research collection remains closed. Production still requires approved policies, deployment review and exact HTTPS redirects. Runtime `.env.local` and local launch configuration are excluded from the archive and Git.

## Register and import

1. Open `http://127.0.0.1:3000/`, choose Create account and enter your email/password yourself. Acknowledge the displayed testing notice. New accounts receive only the platform role.
2. Follow the verification email in the same browser, then sign in. Supabase built-in mail has provider restrictions/rate limits; approved SMTP and delivery testing are needed before recruitment. No email was sent automatically during this setup.
3. Acknowledge the current versioned notice in Profile if prompted. This does not enroll you in research.
4. Open Import projects, download the fictional JSON or CSV example, select that file, inspect the preview and confirm. Identical content is deduplicated; no benchmark changes.
5. Open a project and choose Load fictional test scenario. Three sample risks are saved, plotted and shown in an exact-value table. The values survive reload. Normal scenario forms also remain available.

## Metric definitions

- Risk plot: probability and impact exactly as entered, each on 0–1 scales. These inputs are not calibrated forecasts or recommendation scores.
- Project metrics: saved scenario/risk counts, completed/failed runs and nearest-rank p95 total runtime of completed runs, with sample size. Missing durations stay unavailable. These are operational observations, not scientific benchmarks.
- Recommendation charts: authentic ordered scores and public evidence counts, plus engine decomposition. Negative values retain their sign; bars show absolute magnitude. No substitute scores or evidence are generated.
- Research metrics: select one study to load eligible condition means for confidence, trust, understanding, usefulness, actionability and mental effort on 1–7 scales, plus task completion. Groups below five are suppressed. Withdrawn and integrity-blocked enrollments are excluded.
- SUS: overall mean on the 0–100 scale after all three periods, only with at least five eligible final questionnaires. It is not a percentage or a condition-specific result. No inferential effects or study findings are invented.

## Open gates

The supplied GitHub repository was still empty when checked during setup. Original frozen engine, canonical outputs, Gold Standard, ranking configuration and public RDF artifacts remain unavailable. No authentic recommendation or scientific fidelity result can yet be displayed.

GitHub rejected the documentation update with HTTP 403, Resource not accessible by integration. Source/documentation remain local until repository Contents write access is granted. No public Vercel/Render deployment has been verified.
