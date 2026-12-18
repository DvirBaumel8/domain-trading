-- Read-only export of the old GHL App 1 Postgres database (0b36de36 schema, migrations 1-3) as JSON lines.
-- Used by tools/pg_to_sqlite.py. Run with: psql -X -q -At -v ON_ERROR_STOP=1 (see deploy/oracle/MIGRATE-PG-TO-SQLITE.md).
-- One read-only snapshot: every line comes from the same moment. Never writes to Postgres.
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT json_build_object('table', 'schema_migrations', 'row', row_to_json(t)) FROM schema_migrations t;
SELECT json_build_object('table', 'installs', 'row', row_to_json(t)) FROM installs t;
SELECT json_build_object('table', 'company_tokens', 'row', row_to_json(t)) FROM company_tokens t;
SELECT json_build_object('table', 'prompts', 'row', row_to_json(t)) FROM prompts t;
SELECT json_build_object('table', 'runs', 'row', row_to_json(t)) FROM runs t;
SELECT json_build_object('table', 'answers', 'row', row_to_json(t)) FROM answers t;
SELECT json_build_object('table', 'spend', 'row', row_to_json(t)) FROM spend t;
SELECT json_build_object('table', 'run_claims', 'row', row_to_json(t)) FROM run_claims t;
SELECT json_build_object('table', '_sequence', 'row', json_build_object('name', 'prompts', 'value',
       (SELECT CASE WHEN is_called THEN last_value ELSE 0 END FROM prompts_id_seq)));
SELECT json_build_object('table', '_sequence', 'row', json_build_object('name', 'runs', 'value',
       (SELECT CASE WHEN is_called THEN last_value ELSE 0 END FROM runs_id_seq)));
SELECT json_build_object('table', '_end', 'row', json_build_object('ok', true));
COMMIT;
