# Required persistent database migration for Streamlit Community Cloud

## Current state found in the supplied project

`config/settings.py` resolves the database to `INTERVISION_DATA_DIR` or `<repo>/data/intervision.db`. The database layer and account, evaluation, assessment, audit, search, and permission modules open SQLite connections directly. The current project does not contain a PostgreSQL adapter.

## Why this is a release blocker for valuable data

Streamlit Community Cloud does not guarantee that files written to the app's local filesystem persist. A restart/redeploy may reset the local SQLite database. Local timestamped backups stored in the same container are subject to the same limitation.

## Safe migration sequence (not automated by this pack)

1. Choose a managed PostgreSQL provider and create a private database with TLS enabled.
2. Take a verified SQLite backup and download it outside Streamlit Community Cloud.
3. Design and test a schema migration for all tables, indexes, constraints, and existing rows. Preserve integer IDs, timestamps, foreign keys, owner IDs, and organization membership relationships.
4. Refactor every direct `sqlite3.connect`, SQLite PRAGMA, SQLite migration, and SQLite-specific SQL statement to a shared database repository/adapter. The code paths identified in this repository include:
   - `modules/accounts.py`
   - `modules/database.py`
   - `modules/evaluation_repository.py`
   - `modules/assessments.py`
   - `modules/audit.py`
   - `modules/search.py`
   - `modules/permissions.py`
   - `database/migrate.py`, `database/seed.py`
   - API routes and scripts that rely on those repositories
5. Test migration on a copy of the database. Compare row counts, foreign-key relationships, user login, personal evaluation history, organization workspaces, reports, and audit records.
6. Store `DATABASE_URL` in Streamlit Community Cloud Secrets. Never commit it.
7. Deploy to a separate test app first. Verify create/read/update flows and restart the app to confirm data survives.
8. Only then switch production traffic. Keep the original verified SQLite backup offline until the migration is accepted.
9. Configure managed database automated backups / point-in-time recovery and periodically test restores.

Do not simply add `DATABASE_URL` to secrets or replace `DATABASE_PATH`: the current code expects a filesystem path and executes SQLite-specific statements. Such a change will break the app and does not perform a migration.

Official reference: https://docs.streamlit.io/develop/concepts/connections/connecting-to-data
