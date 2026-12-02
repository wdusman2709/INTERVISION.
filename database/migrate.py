"""Forward-only SQL migration runner. Files in database/migrations/NNN_name.sql are applied once, in order."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"

def apply_migrations(db_path, migrations_dir=MIGRATIONS_DIR):
    """Apply pending migrations; returns the list of versions applied now."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    applied_now = []
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
        done = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
        for f in sorted(Path(migrations_dir).glob("*.sql")):
            if f.stem in done:
                continue
            conn.executescript(f.read_text(encoding="utf-8"))
            conn.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(?,?)",
                         (f.stem, datetime.now(timezone.utc).isoformat()))
            conn.commit()
            applied_now.append(f.stem)
    return applied_now
