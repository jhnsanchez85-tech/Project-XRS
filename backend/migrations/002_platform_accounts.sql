BEGIN;
-- Preserve existing participant accounts and all study assignments unchanged.
ALTER TABLE profiles DROP CONSTRAINT profiles_role_check;
ALTER TABLE profiles ADD CONSTRAINT profiles_role_check
  CHECK (role IN ('platform_user','participant','researcher','administrator'));
ALTER TABLE profiles ALTER COLUMN role SET DEFAULT 'platform_user';
COMMIT;
