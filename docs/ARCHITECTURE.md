# Architecture
UI (`app.py`, `views/`, `components/`, `assets/styles/`) → business logic (`modules/`) → repositories / SQLite.

* **One scoring engine.** Every module that needs a score calls `modules/evaluation_service.run_and_save`, which uses the
  provider from `integrations/provider_manager.py` (Gemini → `modules/universal_evaluator.py`), persists via
  `evaluation_repository`, and writes an audit event. No module implements its own scoring.
* **Analytics** (`modules/analytics.py`) derive everything from saved evaluations: period comparison, skill axes,
  mastery, insights, activity feed. Nothing is invented; skill axes without data are omitted.
* **Security**: PBKDF2 passwords, per-user data scoping, audit log scoped to self (+ members for org owners/admins
  via `modules/permissions.audit_scope`), Coding Lab never executes code, secrets only via env/secrets files.
* **Migrations**: `database/migrate.py` applies `migrations/*.sql` once, recorded in `schema_migrations`.
  Table creation in `modules/*.py` is idempotent and remains for backward compatibility.
* **Extensibility**: add a page = create `views/x.py::render(user)`, add a tuple to `NAVIGATION`, add a route branch in `app.py`
  (a test fails if a nav item has no route).
