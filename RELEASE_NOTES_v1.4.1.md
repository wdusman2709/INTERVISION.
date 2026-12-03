# INTERVISION v1.4.1 — UX and authentication repair

## Included
- Persistent browser login backed by SQLite session records. Browser cookies contain random opaque tokens; only SHA-256 token hashes are stored.
- 14-day sliding session expiry and server-side revocation on sign-out.
- Registration form clears after submission; sign-in and registration widgets have separate keys.
- Evaluation History presents human-readable dimensions, feedback, strengths, improvement areas and next steps instead of dumping raw JSON.
- Streamlit's minimal toolbar mode hides the default page toolbar controls.
- Modern Card sidebar labels are explicitly left-aligned with stable full-width navigation buttons.
- Monochrome typography: white in dark mode and black in light mode, retaining Titanium & Aurora accents for controls and surfaces.
- Dashboard quick actions now route to retained features (including Mock Interview) rather than removed Assessment Center / Interview Studio.
- Existing Gemini, organization, coding, learning, reports and security modules are retained.

## Verification
- Python compilation passed.
- Automated tests: 47 passed, 1 skipped.

## Deployment note
Install dependencies from requirements.txt. The new persistent login feature requires
extra-streamlit-components. Keep the existing database and .streamlit/secrets.toml.
Sessions are stored in the configured application SQLite database.
