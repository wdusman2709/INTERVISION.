import sqlite3
from datetime import datetime, timezone

def initialize_audit(db_path):
    with sqlite3.connect(db_path) as c:
        c.execute("CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, actor_id TEXT, action TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL)")

def record_event(db_path, actor_id, action, detail=""):
    """Append an audit event. Never raises into the UI: auditing must not break a user workflow."""
    try:
        initialize_audit(db_path)
        with sqlite3.connect(db_path) as c:
            c.execute("INSERT INTO audit_logs(actor_id,action,detail,created_at) VALUES(?,?,?,?)",
                      (None if actor_id is None else str(actor_id), str(action)[:100], str(detail)[:2000],
                       datetime.now(timezone.utc).isoformat()))
        return True
    except sqlite3.Error:
        return False

def list_events(db_path, limit=100, actor_ids=None):
    """List newest events. actor_ids=None returns ALL events (operator use only); otherwise only those actors'."""
    initialize_audit(db_path)
    limit = max(1, min(int(limit), 500))
    with sqlite3.connect(db_path) as c:
        c.row_factory = sqlite3.Row
        if actor_ids is None:
            q, p = "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", [limit]
        else:
            ids = [str(i) for i in actor_ids]
            if not ids:
                return []
            q = f"SELECT * FROM audit_logs WHERE actor_id IN ({','.join('?'*len(ids))}) ORDER BY id DESC LIMIT ?"
            p = ids + [limit]
        return [dict(x) for x in c.execute(q, p)]
