"""Safe SQLite integrity checks, online backups, and guarded restore."""
from __future__ import annotations
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def integrity_check(db_path):
    path = Path(db_path)
    if not path.exists():
        return {"ok": False, "message": "Database file does not exist."}
    try:
        database_uri = path.resolve().as_uri() + "?mode=ro"
        with sqlite3.connect(database_uri, uri=True, timeout=5) as conn:
            result = conn.execute("PRAGMA integrity_check").fetchone()[0]
            foreign_key_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        ok = result == "ok" and not foreign_key_errors
        return {"ok": ok, "message": result if result != "ok" else ("Foreign key violations found." if foreign_key_errors else "Database integrity OK."), "foreign_key_errors": len(foreign_key_errors)}
    except sqlite3.Error as exc:
        return {"ok": False, "message": f"Database check failed: {type(exc).__name__}"}


def create_backup(db_path, backup_dir=None):
    source = Path(db_path)
    if not source.exists():
        raise FileNotFoundError(f"Database not found: {source}")
    target_dir = Path(backup_dir) if backup_dir else source.parent / "backups"
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    target = target_dir / f"{source.stem}_{stamp}.sqlite3"
    with sqlite3.connect(str(source), timeout=10) as src, sqlite3.connect(str(target)) as dst:
        src.backup(dst)
    check = integrity_check(target)
    if not check["ok"]:
        target.unlink(missing_ok=True)
        raise RuntimeError(f"Backup verification failed: {check['message']}")
    return target


def restore_backup(db_path, backup_path, *, confirm=False):
    if not confirm:
        raise ValueError("Restore is destructive. Re-run with confirm=True after reviewing the backup.")
    target = Path(db_path)
    backup = Path(backup_path)
    if not backup.is_file():
        raise FileNotFoundError(f"Backup not found: {backup}")
    check = integrity_check(backup)
    if not check["ok"]:
        raise RuntimeError(f"Backup is not healthy: {check['message']}")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Keep a verified pre-restore copy before replacing the live file.
    safety_copy = create_backup(target) if target.exists() else None
    temp = target.with_name(target.name + ".restore.tmp")
    try:
        with sqlite3.connect(str(backup)) as src, sqlite3.connect(str(temp)) as dst:
            src.backup(dst)
        temp_check = integrity_check(temp)
        if not temp_check["ok"]:
            raise RuntimeError(f"Restored copy failed verification: {temp_check['message']}")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return {"restored": str(target), "pre_restore_backup": str(safety_copy) if safety_copy else None}
