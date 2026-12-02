# Research workspace

The implementation enforces recommendation identity across three conditions:

| Condition | Returned fields |
| --- | --- |
| A | Ordered recommendation IDs and titles |
| B | A plus scores and decomposition |
| C | B plus public local explanation, grounded evidence, contrastive and model-level counterfactual text |

The server assigns ABC, ACB, BAC, BCA, CAB, CBA in balanced enrollment order, with an initial cap of 30. This implements the specified condition structure. The original frozen protocol was not provided, so equivalence to its tasks, randomization details, timing and exact instruments cannot yet be asserted. The current implementation uses one user-owned scenario and one immutable recommendation snapshot per participant across the three periods. If the frozen protocol specifies different task/scenario allocation, implement that allocation without changing the frozen scientific design before recruitment.

Before consent, account and user-requested project data may exist as operational data, but no enrollment, trial, research interaction or questionnaire response is created. Study pages do not install analytics. Accepting consent records its version and timestamp, a HMAC pseudonym and assigned sequence. `PSEUDONYM_SECRET` must contain at least 32 characters from a cryptographically random source. Retain it securely and never rotate it during a cohort without a migration plan. Participant identity linkage remains private in PostgreSQL.

Enrollment additionally requires `STUDY_ENABLED=true`, verified original engine artifacts, `CONSENT_VERSION`, approved English `CONSENT_TEXT`, and a valid `INSTRUMENT_FILE`. The instrument JSON requires `version`, `approved_by`, `source`, and a `sus.en` array containing exactly ten approved English items in their canonical order. Only English wording is projected to the application. No instrument wording is invented or automatically translated in this repository. Approval metadata is an operator assertion that must be verified through institutional governance; the application cannot grant ethics approval. Freeze and archive consent and instrument wording before opening enrollment. Original scientific artifacts and user-entered data remain unmodified.

Each period collects confidence, trust, understanding, usefulness, actionability and mental effort on a 1–7 scale, plus self-reported task completion. Elapsed duration is server wall-clock time from trial creation to submission minus explicit pauses; idle time remains included. It is not a measure of active attention. The approved protocol must define task instructions, item wording, scale anchors, exclusion rules and any completion verification before release.

SUS is collected after period three. Odd items contribute response minus one; even items contribute five minus response; the total is multiplied by 2.5. This calculation assumes the approved canonical alternating item order. Localized SUS wording and the six additional measures require scientific approval; the current measure labels alone are not a validated questionnaire.

Only three allowlisted interaction names are accepted, without arbitrary user text. Evidence and counterfactual events are accepted only in C; the UI records detail expansion. Recommendation-open events record a trial view, not detailed reading or attention. The restricted longitudinal export contains event counts and completion time and excludes withdrawn participants, account identifiers, project text and exact timestamps. Its stable pseudonym and sequence may permit linkage. A separate aggregate export removes all participant-level identifiers and includes condition-level counts, mean ratings and task completion rates only where at least five distinct consenting, non-withdrawn participants contributed. Small groups are suppressed; empty exports remain empty. These operational summaries are computed only from actual consented responses and are not scientific benchmark results or a substitute for the frozen analysis plan. Irreversible anonymization has not been independently certified.

Withdrawal is available even when enrollment closes or consent changes. It blocks further trial access and collection and removes the participant from subsequent exports. Existing records are retained pending the institution's approved retention/deletion policy; describe this explicitly in consent and implement a reviewed deletion process if required. No participant data or study results are included in the delivery.
