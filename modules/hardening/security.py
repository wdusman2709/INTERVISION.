"""SQLite-backed login throttling and secure session checks.

On Streamlit Community Cloud this is best-effort only while SQLite is local/ephemeral.
Use a shared persistent store (Redis/Postgres) for cross-replica enforcement.
"""
from __future__ import annotations

import hashlib
import sqlite3
import time
from pathlib import Path
from typing import Callable

MAX_LOGIN_FAILURES = 5
LOGIN_WINDOW_SECONDS = 15 * 60
LOGIN_LOCK_SECONDS = 15 * 60


def _connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def initialize_security_tables(db_path):
    with _connect(db_path) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS security_login_attempts (
            identifier_hash TEXT PRIMARY KEY,
            window_started REAL NOT NULL,
            failures INTEGER NOT NULL DEFAULT 0,
            locked_until REAL NOT NULL DEFAULT 0,
            updated_at REAL NOT NULL
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_login_attempts_locked ON security_login_attempts(locked_until)")


def _identifier_hash(email: str) -> str:
    # Hash the normalized email so the rate-limit table does not store raw addresses.
    normalized = str(email or "").strip().casefold()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def login_allowed(db_path, email: str, now: float | None = None) -> tuple[bool, int]:
    initialize_security_tables(db_path)
    now = time.time() if now is None else float(now)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT window_started, failures, locked_until FROM security_login_attempts WHERE identifier_hash=?",
            (_identifier_hash(email),),
        ).fetchone()
    if not row:
        return True, 0
    window_started, failures, locked_until = row
    if locked_until > now:
        return False, max(1, int(locked_until - now))
    if now - window_started >= LOGIN_WINDOW_SECONDS:
        return True, 0
    return failures < MAX_LOGIN_FAILURES, 0


def record_login_failure(db_path, email: str, now: float | None = None) -> tuple[int, int]:
    initialize_security_tables(db_path)
    now = time.time() if now is None else float(now)
    key = _identifier_hash(email)
    with _connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT window_started, failures FROM security_login_attempts WHERE identifier_hash=?", (key,)
        ).fetchone()
        if not row or now - row[0] >= LOGIN_WINDOW_SECONDS:
            failures = 1
            window_started = now
        else:
            window_started = row[0]
            failures = int(row[1]) + 1
        locked_until = now + LOGIN_LOCK_SECONDS if failures >= MAX_LOGIN_FAILURES else 0
        conn.execute(
            """INSERT INTO security_login_attempts(identifier_hash,window_started,failures,locked_until,updated_at)
               VALUES(?,?,?,?,?) ON CONFLICT(identifier_hash) DO UPDATE SET
               window_started=excluded.window_started, failures=excluded.failures,
               locked_until=excluded.locked_until, updated_at=excluded.updated_at""",
            (key, window_started, failures, locked_until, now),
        )
    return failures, int(max(0, locked_until - now))


def clear_login_failures(db_path, email: str):
    initialize_security_tables(db_path)
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM security_login_attempts WHERE identifier_hash=?", (_identifier_hash(email),))


def authenticate_with_throttle(db_path, email: str, password: str, authenticate: Callable):
    allowed, retry_after = login_allowed(db_path, email)
    if not allowed:
        return None, f"Too many unsuccessful attempts. Try again in about {max(1, retry_after // 60)} minute(s)."
    user = authenticate(db_path, email, password)
    if user:
        clear_login_failures(db_path, email)
        return user, None
    record_login_failure(db_path, email)
    return None, "Email or password is incorrect."


def enforce_session(st, db_path, get_user, *, idle_seconds: int = 30 * 60, absolute_seconds: int = 12 * 60 * 60) -> bool:
    """Revalidate the user on each rerun and expire idle/old sessions."""
    user = st.session_state.get("user")
    if not user:
        return False
    now = time.time()
    started = float(st.session_state.setdefault("_auth_started_at", now))
    last_seen = float(st.session_state.setdefault("_auth_last_seen_at", now))
    expired = (now - last_seen > idle_seconds) or (now - started > absolute_seconds)
    fresh_user = None if expired else get_user(db_path, user.get("id"))
    if not fresh_user:
        st.session_state.clear()
        st.session_state["_auth_notice"] = "Your session expired. Please sign in again."
        return False
    st.session_state.user = fresh_user
    st.session_state["_auth_last_seen_at"] = now
    return True
