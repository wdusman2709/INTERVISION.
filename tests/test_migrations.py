import sqlite3
from pathlib import Path
from modules.evaluation_repository import initialize_evaluation_storage
from modules.accounts import initialize_accounts, create_user

def test_additive_evaluation_migration_and_legacy_local_claim(tmp_path):
    db=tmp_path/"legacy.db"
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE evaluations (id INTEGER PRIMARY KEY, owner_id TEXT, source_type TEXT NOT NULL, source_id TEXT, evaluation_type TEXT NOT NULL, rubric_version TEXT NOT NULL, prompt TEXT NOT NULL, response_text TEXT NOT NULL, overall_score REAL NOT NULL, result_json TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        c.execute("INSERT INTO evaluations(owner_id,source_type,evaluation_type,rubric_version,prompt,response_text,overall_score,result_json) VALUES('local','universal','general','1','q','a',50,'{}')")
    initialize_evaluation_storage(db)
    initialize_accounts(db)
    uid=create_user(db,"first@example.com","First User","a secure password 123")
    with sqlite3.connect(db) as c:
        row=c.execute("SELECT owner_id,org_id FROM evaluations WHERE id=1").fetchone()
        assert row[0]==str(uid) and row[1] is None
