# INTERVISION security review notes

## Existing positive controls observed

- User passwords are stored as PBKDF2-HMAC-SHA256 hashes with per-user random salts and 310,000 iterations.
- Email uniqueness is case-insensitive at the database level.
- Most SQL values in the reviewed account and evaluation repository functions are passed as bound parameters.
- Evaluation records have owner IDs and personal history queries filter by owner ID.
- The AI evaluator uses a structured JSON response schema and validates returned dimensions and score ranges.

## Risks addressed by this pack's integration

- Repeated password guessing: local per-email throttling.
- Stale Streamlit session identity: idle/absolute expiry and database user revalidation.
- Excessive AI calls and oversized inputs: daily per-user quota and input bounds.
- Organization workspace UI data access: role-checked wrappers for the existing organization views.
- Raw AI exception leakage: generic user-facing failure message.
- Unsafe SQLite file copying: SQLite online backup API, integrity check, verified restore, pre-restore backup.
- Health check side effects: replacement health check is read-only and does not seed/migrate.

## Remaining risks / required future work

- SQLite local filesystem persistence on Community Cloud is not guaranteed. Persistent PostgreSQL migration is required for durable production data.
- SQLite-backed throttles and quotas are not shared across replicas and reset if the database file is lost.
- The service-wide API bearer token is operator-level access; API owner IDs are caller-supplied. Keep the API disabled unless needed and do not expose this token to end users.
- Add per-user API authentication before exposing REST endpoints to clients.
- Add email verification, password reset, MFA, and account recovery workflows before broad public launch.
- Add a managed database, centralized rate limiter, remote backups, backup retention, and tested disaster recovery.
- Conduct a separate dependency vulnerability scan and review all deployment secrets and GitHub repository settings.

This is a source-based review of the uploaded archive, not a penetration test or verification of live Cloud settings.
