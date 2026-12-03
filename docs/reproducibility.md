# Frozen v2.1 integration and validation

## Located and computationally verified original package

On December 2, 2026 the original author-provided v2.1 archive was located locally. All 59 deposited checksums, both canonical hashes, the 600-position ranking and the original XAI fidelity checks passed. The application bridge independently matches all 600 identities with maximum score error 0.0. Follow [the deposited integration instructions](deposited-integration.md) for actual installation, the locked environment, schema mapping, private Render delivery and measured scope. No original artifacts are committed here. The following generic contract remains relevant only to other separately reviewed adapter releases. Approved research consent/instruments and frozen study packages are still required before opening research.

## Required delivery from the scientific maintainers

- An immutable commit/release identifying ProjectXRS v2.1 and its license.
- Original Python engine and exact dependency/environment lock.
- Frozen Gold Standard, ranking configuration, public RDF knowledge graph and private annotation handling rules.
- Canonical inputs, ordered top-5 identities, scores, decomposition and permitted explanation outputs with expected numerical tolerances.
- Frozen study protocol, approved English consent and validated English instruments for the English-only application. Preserve any other original language artifacts unchanged in the scientific release.

The application's Python environment is not a substitute for the original scientific environment. If the engine cannot run in Python 3.12, preserve its environment in an isolated service/process and review an adapter rather than upgrading or changing the algorithm.

## Integration boundary

`app/science.py` expects an operator-trusted directory with `manifest.json`, `adapter.py`, `canonical.json`, `ranking.json`, `gold-standard.json` and all transitive engine assets listed under manifest `files`. Names `ranking.json` and `gold-standard.json` are delivery contract placeholders; preserve original artifacts byte-for-byte and adjust the reviewed loader to the authentic format when it arrives. Do not convert a scientific artifact merely to satisfy a placeholder filename.

The manifest schema is `{ "version": "2.1", "files": { "relative/path": "sha256..." } }`. `ARTIFACT_MANIFEST_SHA256` must come from a separately reviewed scientific release. Paths escaping the artifact root and hash mismatches reject the integration. Every executable/module imported by the adapter must be covered by the manifest or the original frozen dependency lock. The directory must be read-only during execution; hashing is not protection against a writable-directory race.

The reviewed `adapter.py` exports `load(root: pathlib.Path)` returning an object with `recommend(input: dict) -> list[dict]`. It must call the original deterministic recommendation method with the original ranking parameters. It must not rescore, rerank, invent evidence, translate scientific semantics or change constraints. Application scenario fields must be mapped against the real input schema and verified with canonical cases.

Between zero and five distinct output IDs are accepted. Never pad or synthesize results. Each public output has `id`, `title`, `score`, `decomposition`, `explanation`, `evidence`, `contrastive`, `counterfactual`. Evidence entries have `kind` (historical/contextual/constraint/knowledge_graph), `text` and optional `source_uri`. These are a public DTO contract, not a declaration that the frozen engine produces all of them. If the original engine lacks an explanation type, report it unavailable and revise the DTO/UI; never manufacture an explanation to satisfy this contract. A scientific reviewer must verify that no private annotation content appears in public text. Field allowlisting alone cannot detect leaked prose.

`canonical.json` is a nonempty array of `{ "input": ..., "expected_public_output": [...] }`. Startup compares each ordered validated public output with the canonical expected output using exact equality, without modifying scientific scores. If the canonical release specifies tolerances, implement and review that comparison against its reference harness before integration; do not arbitrarily round values. Failed checks leave all recommendation routes unavailable. No canonical artifacts or fabricated expected outputs are included.

After real integration: run the original benchmark command, preserve the unmodified output and environment, verify its scientific metrics against the frozen reproducibility artifacts, and record commit/release hash, manifest hash, command, environment and outcome in a restricted validation report. Startup comparisons do not replace the complete scientific benchmark. The full reproduction remains an explicit release gate.
