-- Core extension schema. Existing legacy tables are preserved by modules/database.py.
CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, actor_id TEXT, action TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY, owner_id TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, prompt TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
