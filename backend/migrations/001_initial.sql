BEGIN;
CREATE TABLE profiles (id varchar(36) PRIMARY KEY, role varchar(20) NOT NULL DEFAULT 'participant' CHECK (role IN ('participant','researcher','administrator')));
CREATE TABLE projects (id varchar(36) PRIMARY KEY, owner_id varchar(36) NOT NULL REFERENCES profiles(id), name varchar(160) NOT NULL, description varchar(4000) NOT NULL DEFAULT '', created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX projects_owner ON projects(owner_id);
CREATE TABLE scenarios (id varchar(36) PRIMARY KEY, project_id varchar(36) NOT NULL REFERENCES projects(id) ON DELETE CASCADE, name varchar(160) NOT NULL, context jsonb NOT NULL, risks jsonb NOT NULL, constraints jsonb NOT NULL);
CREATE INDEX scenarios_project ON scenarios(project_id);
CREATE TABLE enrollments (id varchar(36) PRIMARY KEY, user_id varchar(36) NOT NULL UNIQUE REFERENCES profiles(id), pseudonym varchar(64) NOT NULL UNIQUE, consent_version varchar(100) NOT NULL, consent_at timestamptz NOT NULL DEFAULT now(), withdrawn_at timestamptz, sequence varchar(3) NOT NULL CHECK(sequence IN ('ABC','ACB','BAC','BCA','CAB','CBA')), period integer NOT NULL DEFAULT 0 CHECK(period BETWEEN 0 AND 3));
CREATE TABLE trials (id varchar(36) PRIMARY KEY, enrollment_id varchar(36) NOT NULL REFERENCES enrollments(id), period integer NOT NULL CHECK(period BETWEEN 0 AND 2), scenario_id varchar(36) NOT NULL REFERENCES scenarios(id), snapshot jsonb NOT NULL, identity varchar(64) NOT NULL, started_at timestamptz NOT NULL DEFAULT now(), completed_at timestamptz, evaluation jsonb, UNIQUE(enrollment_id,period));
CREATE TABLE events (id varchar(36) PRIMARY KEY, trial_id varchar(36) NOT NULL REFERENCES trials(id), name varchar(40) NOT NULL CHECK(name IN ('recommendation_opened','evidence_opened','counterfactual_opened')), at timestamptz NOT NULL DEFAULT now());
CREATE INDEX events_trial ON events(trial_id);
-- Defense in depth for a dedicated backend DB role. No browser database grants.
REVOKE ALL ON profiles, projects, scenarios, enrollments, trials, events FROM PUBLIC;
COMMIT;
