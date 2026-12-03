"""Database-backed persistent browser sessions for Streamlit authentication."""
from __future__ import annotations
import hashlib, secrets, sqlite3, time
from pathlib import Path

COOKIE_NAME = "intervision_session"
SESSION_TTL = 14 * 24 * 60 * 60

def _connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(db_path), timeout=10)
    c.execute("PRAGMA busy_timeout=10000")
    return c

def initialize_sessions(db_path):
    with _connect(db_path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS browser_sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            revoked_at REAL
        )""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_browser_sessions_user ON browser_sessions(user_id)")

def issue_session(db_path, user_id):
    initialize_sessions(db_path)
    token = secrets.token_urlsafe(48)
    now = time.time()
    with _connect(db_path) as c:
        c.execute("INSERT INTO browser_sessions(token_hash,user_id,created_at,expires_at) VALUES(?,?,?,?)",
                  (hashlib.sha256(token.encode()).hexdigest(), int(user_id), now, now + SESSION_TTL))
    return token

def resolve_session(db_path, token, get_user):
    if not token or not isinstance(token, str) or len(token) < 40:
        return None
    initialize_sessions(db_path)
    digest = hashlib.sha256(token.encode()).hexdigest()
    now = time.time()
    with _connect(db_path) as c:
        row = c.execute("SELECT user_id,expires_at,revoked_at FROM browser_sessions WHERE token_hash=?", (digest,)).fetchone()
        if not row or row[2] is not None or row[1] <= now:
            if row and row[1] <= now:
                c.execute("DELETE FROM browser_sessions WHERE token_hash=?", (digest,))
            return None
        c.execute("UPDATE browser_sessions SET expires_at=? WHERE token_hash=?", (now + SESSION_TTL, digest))
    return get_user(db_path, row[0])

def revoke_session(db_path, token):
    if not token:
        return
    digest = hashlib.sha256(token.encode()).hexdigest()
    with _connect(db_path) as c:
        c.execute("UPDATE browser_sessions SET revoked_at=? WHERE token_hash=?", (time.time(), digest))
