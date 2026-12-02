# Account access

The application interface is fixed to English. Login, registration, recovery, account labels, project forms, study controls and research administration have no language-switching path. The document language is `en`, regardless of browser locale.

The login form offers Platform user and Researcher workspaces. Both authenticate through the same Supabase project using verified email/password accounts. Workspace selection is a navigation preference, never a role assignment. The API reads `profiles.role` from PostgreSQL on every authenticated request. A platform user choosing researcher login is signed out and shown an access error.

| Capability | Platform user | Study participant | Researcher / administrator |
| --- | --- | --- | --- |
| Manage own projects and scenarios | Yes | Yes | Yes |
| Generate full public engine explanations for own scenarios | Yes, when engine verified | No; assigned condition only | Yes, when engine verified |
| Enroll in the controlled study | No | With approved consent and an open study | No |
| Research summary and exports | No | No | Yes |
| Read other users' project text | No | No | No |
| Self-assign a privileged role | No | No | No |

New verified accounts receive `platform_user`. Administrators can assign other roles through the audited administrator workspace; bootstrap the first administrator with an authorized database operator. Self-promotion, changing the last administrator, active enrollment role changes and converting prior operational exposure into participation are rejected. Changes invalidate older sessions. Supabase user metadata never grants privileges.

Run `python backend/migrate.py` with the operator connection to apply all checksummed migrations. Do not manually rerun individual SQL files. Keep participant accounts in their study role throughout the cohort.

Real authentication requires backend SUPABASE_URL/SUPABASE_PUBLISHABLE_KEY, frontend NEXT_PUBLIC_SUPABASE_URL/NEXT_PUBLIC_SUPABASE_ANON_KEY, exact redirect URLs and approved English terms/privacy configuration. Public keys may be browser-visible; service-role keys must never enter frontend variables. Registration stays closed without approved policies. PostgreSQL was tested locally; Supabase public configuration is now connected locally; live signup, email verification and recovery still need a real operator account test. See technical-testing.md.
