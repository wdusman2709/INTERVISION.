import sqlite3

def initialize_assessments(db_path):
    with sqlite3.connect(db_path) as c:
        c.execute("CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY, owner_id TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, prompt TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")

def create_assessment(db_path, owner_id, title, category, prompt):
    if not all(str(x).strip() for x in (title,category,prompt)): raise ValueError("Title, category and prompt are required.")
    initialize_assessments(db_path)
    with sqlite3.connect(db_path) as c:
        cur=c.execute("INSERT INTO assessments(owner_id,title,category,prompt) VALUES(?,?,?,?)",(str(owner_id),title.strip(),category,prompt.strip()))
        return cur.lastrowid

def list_assessments(db_path, owner_id):
    initialize_assessments(db_path)
    with sqlite3.connect(db_path) as c:
        c.row_factory=sqlite3.Row
        return [dict(r) for r in c.execute("SELECT * FROM assessments WHERE owner_id=? ORDER BY id DESC",(str(owner_id),))]
