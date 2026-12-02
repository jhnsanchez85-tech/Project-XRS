BEGIN;
CREATE TABLE rate_buckets(key varchar(120) PRIMARY KEY,count integer NOT NULL DEFAULT 0,"window" integer NOT NULL);
CREATE INDEX rate_buckets_window ON rate_buckets("window");
REVOKE ALL ON rate_buckets FROM PUBLIC;
COMMIT;
