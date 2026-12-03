import sqlite3

from modules.hardening.database import integrity_check
from modules.hardening.backup_access import (
    BACKUP_AUTH_TTL_SECONDS,
    backup_authorization_expired,
    backup_session_is_complete,
)


def test_integrity_check_supports_special_characters_in_path(tmp_path):
    database = tmp_path / "folder with spaces # percent % question ?.sqlite3"
    database.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(database) as conn:
        conn.execute(
            "CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT)"
        )
        conn.execute(
            "INSERT INTO sample(value) VALUES (?)",
            ("integrity test",),
        )

    result = integrity_check(database)

    assert result["ok"] is True
    assert result["message"] == "Database integrity OK."


def test_backup_authorization_expires_after_ten_minutes():
    authorized_at = 1000.0

    assert BACKUP_AUTH_TTL_SECONDS == 600
    assert backup_authorization_expired(
        authorized_at, now=authorized_at
    ) is False
    assert backup_authorization_expired(
        authorized_at, now=authorized_at + 599
    ) is False
    assert backup_authorization_expired(
        authorized_at, now=authorized_at + 600
    ) is True
    assert backup_authorization_expired(
        authorized_at, now=authorized_at + 601
    ) is True


def test_backup_authorization_rejects_missing_or_invalid_timestamp():
    assert backup_authorization_expired(None, now=1000) is True
    assert backup_authorization_expired("1000", now=1000) is True
    assert backup_authorization_expired(True, now=1000) is True


def test_backup_authorization_expires_if_clock_moves_backwards():
    assert backup_authorization_expired(1000, now=999) is True


def test_legacy_backup_script_uses_verified_backup_helper(
    tmp_path, monkeypatch
):
    from scripts import backup_database

    source = tmp_path / "intervision.db"
    source.write_bytes(b"placeholder database file")

    expected_backup = tmp_path / "verified.sqlite3"
    calls = []

    def fake_create_backup(database_path):
        calls.append(database_path)
        return expected_backup

    monkeypatch.setattr(backup_database, "DATABASE_PATH", source)
    monkeypatch.setattr(
        backup_database, "create_backup", fake_create_backup
    )

    result = backup_database.backup()

    assert result == expected_backup
    assert calls == [source]



def test_backup_session_requires_nonempty_bytes_and_filename():
    assert backup_session_is_complete(b"verified backup", "backup.sqlite3")
    assert not backup_session_is_complete(b"", "backup.sqlite3")
    assert not backup_session_is_complete(None, "backup.sqlite3")
    assert not backup_session_is_complete("not bytes", "backup.sqlite3")
    assert not backup_session_is_complete(b"backup", "")
    assert not backup_session_is_complete(b"backup", "   ")
    assert not backup_session_is_complete(b"backup", None)
