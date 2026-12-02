# Files added and modified by the hardening pack

## New files to add

- `modules/hardening/__init__.py`
- `modules/hardening/security.py`
- `modules/hardening/ai_controls.py`
- `modules/hardening/org_access.py`
- `modules/hardening/database.py`
- `modules/hardening/observability.py`
- `scripts/apply_hardening.py`
- `scripts/backup_database.py`
- `scripts/restore_database.py`
- `scripts/health_check.py`
- `scripts/preflight_production.py`
- `tests/test_hardening.py`
- `docs/STREAMLIT_CLOUD_DATABASE.md`
- `docs/SECURITY_REVIEW.md`

## Existing files modified by `scripts/apply_hardening.py`

- `app.py`: login throttling, session revalidation/expiry, AI quota and input bounds, organization workspace authorization wrappers.
- `modules/evaluation_service.py`: applies AI quota and safe error handling to evaluation flows using the shared evaluation service.
- `api/auth.py`: rejects absent or weak service bearer tokens (minimum 32 characters).
- `.gitignore`: excludes timestamped pre-hardening backup files.

The integration script makes timestamped backups and refuses to proceed if any expected source fragment is missing or appears more than once. It supports `--dry-run` and should be run from the repository root.
