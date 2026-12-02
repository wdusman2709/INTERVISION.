# INTERVISION Universal Evaluation Engine — additive implementation

This is a non-destructive feature package for the existing INTERVISION Streamlit
project. It adds reusable evaluation profiles, a Gemini evaluation service, and
separate SQLite persistence. It does not overwrite the existing interview evaluator,
app.py, question bank, or candidate database.

See `docs/ARCHITECTURE.md` for requirements, security, migration and integration.

Dependencies: `google-genai`, `pytest`.
Run tests from project root: `python3 -m pytest -q tests/`.
