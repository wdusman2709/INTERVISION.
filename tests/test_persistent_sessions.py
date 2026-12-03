import sqlite3
from modules.accounts import initialize_accounts, create_user, get_user
from modules.persistent_sessions import initialize_sessions, issue_session, resolve_session, revoke_session

def test_persistent_session_resolves_and_revokes(tmp_path):
    db = tmp_path / "auth.sqlite"
    initialize_accounts(db)
    user_id = create_user(db, "test@example.com", "Test User", "long-password-123")
    initialize_sessions(db)
    token = issue_session(db, user_id)
    assert resolve_session(db, token, get_user)["id"] == user_id
    revoke_session(db, token)
    assert resolve_session(db, token, get_user) is None

def test_only_token_hash_is_stored(tmp_path):
    db = tmp_path / "auth.sqlite"
    initialize_accounts(db)
    user_id = create_user(db, "test2@example.com", "Test User", "long-password-123")
    token = issue_session(db, user_id)
    with sqlite3.connect(db) as conn:
        stored = conn.execute("SELECT token_hash FROM browser_sessions").fetchone()[0]
    assert token not in stored
    assert len(stored) == 64
