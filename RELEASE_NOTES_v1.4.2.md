# INTERVISION v1.4.2 — Evaluation History navigation fix

- Restored **Evaluation History** as a dedicated item in the Workspace sidebar, immediately after Universal Evaluator.
- The existing `history` page remains available, including saved evaluation records, complete evaluation details, original raw JSON viewer/download, attempt comparison, PDF report, and CSV export.
- Updated the displayed application version to 1.4.2.

Validation: `python -m compileall -q .` passed; `python -m pytest -q` reported 47 passed, 1 skipped.
