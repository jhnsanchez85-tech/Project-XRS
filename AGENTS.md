# ProjectXRS engineering rules

- Never implement a replacement recommender or alter the frozen v2.1 engine, Gold Standard, ranking configuration, or canonical cases.
- Missing or invalid research artifacts must fail closed, never produce example scores.
- Do not commit credentials, private expert annotations, participant data, or benchmark files.
- Every data access must enforce ownership or an explicit researcher/admin privilege.
- Research writes require active consent; condition selection is server-controlled.
- Explanations must use allowlisted public engine output. Never serialize raw engine objects.
- Run backend tests, frontend type checks/build, and E2E checks before release. Document unavailable checks honestly.
