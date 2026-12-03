# INTERVISION Intelligence

AI-powered interview preparation, assessment and performance-intelligence platform
(Python · Streamlit · Google Gemini · SQLite · Pandas · Plotly). Version 1.2.0.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # or use .streamlit/secrets.toml (see below)
python database/seed.py                                # creates / upgrades the database (additive, safe on existing data)
python -m streamlit run app.py
```
**Gemini key** — never commit it. Use either an environment variable `GEMINI_API_KEY`, a Codespaces secret,
or `.streamlit/secrets.toml` (copy `secrets.toml.example`).

**Keeping your existing data** — copy your current `data/intervision.db` into this project's `data/` folder
before first run. Migrations only add tables/indexes; they never modify or delete existing rows
(verified against the previous repository database). Set `INTERVISION_DATA_DIR` to relocate the data folder;
the app, scripts and API all read the same path from `config/settings.py`.

## Tests
```bash
python -m pytest -q
```
`tests/test_app_smoke.py` renders every page with Streamlit's AppTest and is the most useful regression check
after UI changes.

## Layout
| Folder | Purpose |
|---|---|
| `app.py` | Entry point: auth gate, routing, original interview / evaluator / history / organization flows |
| `views/` | Page modules for the new platform (dashboard, assessments, coding lab, studio, reports…). **Do not rename to `pages/`** — Streamlit would auto-create duplicate navigation |
| `components/` | Reusable UI: sidebar, top bar, stat cards, charts, footer, result view, theme loader |
| `assets/styles/` | `theme.css`, `components.css`, `dashboard.css`, `responsive.css` (the only styling) |
| `config/` | Settings, navigation (single source for sidebar and mobile menu), constants, role permissions |
| `modules/` | Business logic. `universal_evaluator.py` is the single scoring engine; `evaluation_service.py` is the one evaluate→save→audit path |
| `database/` | `migrate.py` + `migrations/NNN_*.sql`, `seed.py` |
| `api/`, `integrations/` | Optional FastAPI service and provider abstraction |

## Appearance and accessibility
The Titanium & Aurora interface includes dark and light appearances. Use the **Light appearance** switch in the sidebar;
the selection is session-local and independent of the operating-system theme. Both modes share the same page structure,
with coordinated chart colours, responsive layouts, visible keyboard focus, and reduced-motion support. The original
application flows, Gemini evaluation path, and SQLite schema/migration strategy are retained.

## Navigation and responsiveness
Sidebar (expanded by default) is generated from `config/constants.py::NAVIGATION`. Below 768 px a "Go to" selector
appears under the top bar so navigation never depends on the collapsible sidebar.

## REST API (optional)
```bash
pip install -r requirements-api.txt
export INTERVISION_API_TOKEN=<long random value>
uvicorn api.main:app --port 8000      # docs at /docs; every /v1 route needs  Authorization: Bearer <token>
```
The token is an operator-level service credential; callers pass `owner_id` explicitly.

## Known limits (be aware when testing)
* Gemini model names and the `client.interactions.create` call are inherited from the earlier build and were **not** verified against the live API in this session. Run one evaluation to confirm; change models via `INTERVISION_GEMINI_MODEL`.
* GitHub integration is a stub and reports itself as not configured. Voice/video interviews are deferred.
* Coding Lab parses code but never runs it, so it cannot verify test-case correctness.
* "Skills mastered" = a rubric dimension averaging ≥ 80 across ≥ 2 evaluations. The dashboard target line is 85 (`config/constants.py`).
* There is no billing, so the reference design's "Upgrade plan" card is intentionally omitted.
* Notification badge counts your own events from the last 24 h (no read/unread state yet).
