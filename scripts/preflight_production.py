"""Non-destructive production configuration checks."""
import os
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from config.settings import DATABASE_PATH
from modules.universal_evaluator import _api_key


def main():
    checks = []
    checks.append(("Gemini secret configured", bool(_api_key()), "Set GEMINI_API_KEY in Streamlit Cloud App settings > Secrets."))
    checks.append(("Database path", True, str(DATABASE_PATH)))
    checks.append(("API token", not bool(os.getenv("INTERVISION_API_TOKEN")) or len(os.getenv("INTERVISION_API_TOKEN", "")) >= 32,
                   "If REST API is enabled, use a randomly generated token of at least 32 characters."))
    checks.append(("SQLite durability", False, "Community Cloud does not guarantee persistence of local files. Move production data to a managed external database."))
    failed = 0
    for name, ok, detail in checks:
        print(f"[{ 'PASS' if ok else 'ACTION REQUIRED' }] {name}: {detail}")
        failed += not ok
    print(f"\nChecks requiring attention: {failed}")
    # This script reports warnings; SQLite durability is a deployment design issue, not a local failure.

if __name__ == "__main__":
    main()
