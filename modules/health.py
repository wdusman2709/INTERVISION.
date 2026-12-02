"""Real platform status checks. 'configured' means a key exists; it does not prove the provider is reachable."""
import importlib.util, os, sqlite3
from config.constants import APP_VERSION

def database_ok(db_path):
    try:
        with sqlite3.connect(db_path, timeout=3) as c:
            c.execute("SELECT 1").fetchone()
        return True
    except sqlite3.Error:
        return False

def gemini_configured():
    from .universal_evaluator import _api_key
    return bool(_api_key())

def capabilities(db_path):
    """List of (name, ready, note) shown on the dashboard and Integrations page."""
    api_ready = importlib.util.find_spec("fastapi") is not None
    return [
        ("Universal Evaluation Engine", True, "5 rubrics + organization rubrics"),
        ("Gemini AI provider", gemini_configured(), "API key found" if gemini_configured() else "Set GEMINI_API_KEY"),
        ("Interview practice & Studio", True, "Text based; voice/video deferred"),
        ("Coding Lab", True, "Static syntax checks; code is never executed"),
        ("Reports & exports", True, "CSV and PDF"),
        ("Organizations & roles", True, "owner / admin / member"),
        ("Audit logging", database_ok(db_path), "Account and organization scoped"),
        ("REST API", api_ready and bool(os.getenv("INTERVISION_API_TOKEN")),
         "Running requires fastapi + INTERVISION_API_TOKEN"),
    ]

def overall_status(db_path):
    """(is_operational, message, version)"""
    if not database_ok(db_path):
        return False, "Database unavailable", APP_VERSION
    if not gemini_configured():
        return True, "Running · AI provider key not configured", APP_VERSION
    return True, "All systems operational", APP_VERSION
