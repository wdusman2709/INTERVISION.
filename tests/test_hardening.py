from modules.hardening.security import (
    initialize_security_tables, login_allowed, record_login_failure,
    clear_login_failures, MAX_LOGIN_FAILURES,
)
from modules.hardening.ai_controls import evaluate_for_user, current_usage
from modules.hardening.database import create_backup, integrity_check, restore_backup
from modules.hardening.org_access import require_org_permission, OrganizationAccessError
import sqlite3


def test_login_throttle_and_reset(tmp_path):
    db = tmp_path / "hardening.db"
    initialize_security_tables(db)
    now = 1_700_000_000
    assert login_allowed(db, "a@example.com", now)[0]
    for _ in range(MAX_LOGIN_FAILURES):
        record_login_failure(db, "a@example.com", now)
    assert login_allowed(db, "a@example.com", now)[0] is False
    clear_login_failures(db, "a@example.com")
    assert login_allowed(db, "a@example.com", now)[0]


def test_ai_quota_and_input_validation(tmp_path):
    db = tmp_path / "ai.db"
    calls = []
    def evaluator(**kwargs):
        calls.append(kwargs)
        return {"status": "completed", "overall_score": 90}
    result = evaluate_for_user(db, 7, evaluator, daily_limit=1, prompt="Q", response_text="A")
    assert result["status"] == "completed"
    assert current_usage(db, 7) == 1
    blocked = evaluate_for_user(db, 7, evaluator, daily_limit=1, prompt="Q", response_text="A")
    assert blocked["status"] == "failed"
    assert len(calls) == 1
    too_long = evaluate_for_user(db, 8, evaluator, prompt="Q", response_text="x" * 30_001)
    assert too_long["status"] == "failed"


def test_backup_integrity_and_restore(tmp_path):
    db = tmp_path / "live.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE sample(value TEXT)")
        conn.execute("INSERT INTO sample VALUES('before')")
    backup = create_backup(db, tmp_path / "backups")
    assert integrity_check(backup)["ok"]
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE sample SET value='after'")
    result = restore_backup(db, backup, confirm=True)
    assert result["pre_restore_backup"]
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT value FROM sample").fetchone()[0] == "before"


def test_org_permission_denies_non_member(tmp_path):
    db = tmp_path / "org.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE organization_members(organization_id INTEGER,user_id INTEGER,role TEXT)")
        conn.execute("INSERT INTO organization_members VALUES(1,10,'member')")
    assert require_org_permission(db, 10, 1, "read") == "member"
    try:
        require_org_permission(db, 99, 1, "read")
    except OrganizationAccessError:
        pass
    else:
        raise AssertionError("Non-member must be denied")



def test_backup_token_validation_fails_closed():
    from modules.hardening.backup_access import token_is_valid

    strong_token = "a" * 48

    assert token_is_valid(strong_token, strong_token)
    assert not token_is_valid("wrong-token", strong_token)
    assert not token_is_valid("", strong_token)
    assert not token_is_valid(None, strong_token)
    assert not token_is_valid(strong_token, None)
    assert not token_is_valid(strong_token, "short")
    assert not token_is_valid(strong_token.upper(), strong_token)


def test_backup_token_requires_strong_configured_secret():
    from modules.hardening.backup_access import token_is_valid

    assert not token_is_valid("weak", "weak")
    assert not token_is_valid("x" * 31, "x" * 31)
    assert token_is_valid("x" * 32, "x" * 32)


def test_download_backup_is_a_verified_sqlite_snapshot(tmp_path):
    import sqlite3
    from modules.hardening.backup_access import create_backup_download

    db = tmp_path / "download-test.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE sample(value TEXT)")
        conn.execute("INSERT INTO sample VALUES ('backup-check')")

    payload, filename = create_backup_download(db)
    assert payload
    assert filename.endswith(".sqlite3")

    downloaded = tmp_path / filename
    downloaded.write_bytes(payload)

    from modules.hardening.database import integrity_check
    assert integrity_check(downloaded)["ok"]

    with sqlite3.connect(downloaded) as conn:
        assert conn.execute("SELECT value FROM sample").fetchone()[0] == "backup-check"
