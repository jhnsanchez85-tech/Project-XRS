# Original ProjectXRS v2.1 integration

## Verified source and scope — December 2, 2026

The author-provided `ProjectXRS_Mendeley_Data_v2_1.zip` was located locally after the initial application publication. Its archive SHA-256 is `18a1be2c5a39fde737d285eb663a81013a7ebbe68d9300a8d447e0f6f8e06013`. All 59 deposited checksums passed before execution and still passed after reproduction. No original source, Gold, weights, comparator results or benchmark inputs were edited.

The deposited reproduction runner passed: 120 scenarios, 1,087 structurally applicable pairs and all 600 Top-5 positions. Ranking SHA-256: `43148d44e283523811ee2bd76892e133353f97b5c091a05114ee91c3e160798c`; scientific Gold SHA-256: `7e94a9b2278baea141bf424fb801dd9cac418235f0912ff186edc13c1bb9cae0`. The application bridge separately reproduced all 600 ordered identities with maximum score error **0.0** against the deposited reference table, with an explicit numerical tolerance of 1e-12. The original XAI harness produced 600 local explanations, 480 contrasts and 480 score counterfactuals; all 600 fidelity rows passed. See the adjacent machine-readable validation record.

This validates the deposited HCF computational path and bridge. It does not reproduce the frozen TF-IDF/BM25 comparison experiment, establish empirical project outcomes, validate usability or approve a participant study. The deposited documentation states that measured benchmark latency is unavailable. Operational elapsed timings are not paper benchmark measurements.

## Environment

The package documents Python 3.13.5. This installation reproduced it with Python 3.12 and the same documented direct numerical-library versions. `backend/scientific-requirements.lock.txt` records the complete installed environment. `matplotlib` was required by the original code but absent from its requirements; version 3.11.2 and `MPLBACKEND=Agg` resolve plotting without changing scientific source. The scientific interpreter is isolated from the API environment and does not inherit database or Supabase credentials.

## Installation

1. Install `backend/scientific-requirements.lock.txt` into a separate Python virtual environment.
2. Run `python scripts/install_science.py ORIGINAL_ZIP NEW_PRIVATE_DIRECTORY`. It verifies the known original archive and every deposited checksum before installing original bytes. It prints the generated manifest pin; for this verified package the pin is `fccaf3578ae3894d31aaae8fe04d414b8dad4de8c1f2a806b915597b68e938bd`.
3. Set `ARTIFACT_DIRECTORY`, `ARTIFACT_MANIFEST_SHA256` and `SCIENTIFIC_PYTHON` to that installation and interpreter. Mount scientific files read-only.
4. Startup verifies all manifest files, rejects unmanifested Python modules and runs the original harness plus bridge checks in a temporary copy. A failure leaves recommendations unavailable. Run `tests/test_canonical_release.py` with these variables to exercise the authentic integration.

No placeholder Gold/ranking files or synthetic expected outputs are required for the `projectxrs-mendeley-v2.1` profile. The older generic adapter contract remains supported for separately reviewed releases.

## Private Render installation

Run `python scripts/package_science.py PRIVATE_DIRECTORY MANIFEST_PIN NEW_PRIVATE_OUTPUT.b64`. Split the encoded bytes into two parts of at most 500 KiB each and upload them as private Render secret files `projectxrs-original-part1.b64` and `projectxrs-original-part2.b64`. Never commit either part. The observed BuildKit per-secret limit is 500 KiB, despite the dashboard's larger combined allowance. The Dockerfile mounts both secrets and joins them only in memory, validates the trusted manifest and every file hash, and installs root-owned read-only originals into `/research-private` before switching to UID 10001. Database credentials never enter Docker build arguments. Both parts are excluded from the build context. Missing secrets keep the engine unavailable; an incomplete pair fails the build. Render's image registry remains private; there is no route serving original files.

The source package includes a license recommendation rather than a license grant. No original package or benchmark is committed by this integration. Public redistribution requires the rights holders' decision.

## Operational schema and explanations

The adapter evaluates exactly one risk per scenario. Context must explicitly provide `project_type`, `phase`, `task_description`, `risk_type`, `risk_impact`, `risk_urgency`, `budget_flexibility`, `vendor_dependency`, `required_competence`, `decision_maker_role`, `historical_context`, `schedule_variance_days`, `cost_variance_pct`, `critical_path`, `resource_capacity` and `regulatory_constraint`. Categories are checked against the frozen source vocabulary; numeric values must be finite, capacity is in [0,1], and binary fields are 0 or 1. The categorical `risk_impact` is explicitly declared; the risk plot's numeric impact is not silently converted into a scientific category.

Constraints use `hard_constraints` and `soft_constraints`, with `|`-separated codes understood by the original engine. Unknown codes and arbitrary extra fields are rejected with HTTP 422 rather than ignored. The English fictional test scenario supplies a complete operational example; it is not a benchmark or an observed project outcome.

Each execution creates an isolated input directory with an `OP-` identifier, the original repaired catalog/KG and original semi-synthetic development history. User context adds declarative RDF triples only to that temporary graph. It never edits the frozen graph, scenarios, Gold or operational project database. The final applicability-first candidate policy follows the deposited v2.1 reproducer and calls the original `hcf_rerank`; it does not use the older wrapper's candidate union. Hard feasibility remains explanatory because the frozen configuration has `feasibility_priority=false`; violating actions must not be described as feasible.

English presentation uses an explicit numeric/code allowlist from the original XAI engine. It excludes raw summaries, individual historical records, Gold labels, expert identities, annotations and rationales. Historical evidence is marked semi-synthetic. Contrastive score deltas and counterfactual feature thresholds come from original methods, with the original non-causal interpretation guard. Recommendations are never padded, rescored or translated by an LLM.

## Hosting status

Render PostgreSQL `projectxrs-db` is available in Ohio with PostgreSQL 16, four applied migrations and a separate NOSUPERUSER/NOBYPASSRLS runtime account over TLS. The operator authorized the free temporary database. The dashboard reports expiration on **January 1, 2027**; export/migrate before that date. It is not permanent production persistence. The public frontend https://project-xrs.vercel.app and API https://projectxrs-api.onrender.com returned HTTPS 200 on December 3, 2026. The API reported `engine_ready=true` and version `2.1` after running canonical checks in its private Linux container. Protected project access returned HTTP 401 without authentication. Live registration/email confirmation and authenticated operational workflows remain separate acceptance checks. Study collection remains closed pending approved consent, instruments and frozen study packages.
