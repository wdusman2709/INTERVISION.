from datetime import datetime, timedelta, timezone
from .audit import list_events
from .health import overall_status

FRIENDLY = {"login": "Signed in", "logout": "Signed out", "evaluation_saved": "Evaluation saved",
            "export": "Report exported", "organization_created": "Organization created",
            "organization_joined": "Joined an organization", "assessment_saved": "Assessment saved",
            "rubric_saved": "Rubric saved", "register": "Account created"}

def system_status(db_path=None):
    from config.settings import DATABASE_PATH
    ok, msg, _ = overall_status(db_path or DATABASE_PATH)
    return {"status": "operational" if ok else "degraded", "message": msg}

def _parse(ts):
    try:
        d = datetime.fromisoformat(ts)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None

def list_notifications(db_path, user_id, limit=6):
    """Own recent activity as notifications; 'recent' counts events in the last 24 hours."""
    events = list_events(db_path, limit=50, actor_ids=[user_id])
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    items = []
    for e in events[:limit]:
        t = _parse(e["created_at"])
        items.append({"title": FRIENDLY.get(e["action"], e["action"].replace("_", " ").title()),
                      "detail": e.get("detail") or "", "time": e["created_at"],
                      "recent": bool(t and t >= cutoff)})
    return items
