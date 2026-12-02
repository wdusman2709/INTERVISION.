import json, sqlite3
from pathlib import Path


def initialize_evaluation_storage(database_path):
    path = Path(database_path); path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS evaluations (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          owner_id TEXT, org_id INTEGER,
          source_type TEXT NOT NULL DEFAULT 'universal', source_id TEXT,
          evaluation_type TEXT NOT NULL, rubric_version TEXT NOT NULL,
          prompt TEXT NOT NULL, response_text TEXT NOT NULL,
          overall_score REAL NOT NULL CHECK(overall_score >= 0 AND overall_score <= 100),
          result_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
        cols={r[1] for r in conn.execute('PRAGMA table_info(evaluations)')}
        if 'org_id' not in cols: conn.execute('ALTER TABLE evaluations ADD COLUMN org_id INTEGER')
        if 'owner_id' not in cols: conn.execute('ALTER TABLE evaluations ADD COLUMN owner_id TEXT')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_eval_owner_created ON evaluations(owner_id,created_at)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_eval_org_created ON evaluations(org_id,created_at)')


def save_evaluation(database_path, *, owner_id, source_type='universal', source_id=None,
                    prompt, response_text, result, org_id=None):
    if result.get('status') != 'completed': raise ValueError('Only completed evaluations can be saved.')
    with sqlite3.connect(database_path) as conn:
        cur=conn.execute('''INSERT INTO evaluations(owner_id,org_id,source_type,source_id,evaluation_type,
          rubric_version,prompt,response_text,overall_score,result_json)
          VALUES(?,?,?,?,?,?,?,?,?,?)''',(str(owner_id),org_id,source_type,source_id,result['evaluation_type'],
          result['rubric_version'],prompt,response_text,result['overall_score'],json.dumps(result,ensure_ascii=False)))
        return int(cur.lastrowid)


def list_evaluations(database_path, *, owner_id=None, org_id=None, limit=100):
    where=[]; params=[]
    if org_id is not None: where.append('org_id=?'); params.append(org_id)
    elif owner_id is not None: where.append('owner_id=?'); params.append(str(owner_id))
    else: return []
    sql='SELECT id,owner_id,org_id,source_type,source_id,evaluation_type,overall_score,rubric_version,created_at,prompt,response_text,result_json FROM evaluations WHERE '+' AND '.join(where)+' ORDER BY created_at DESC,id DESC LIMIT ?'
    params.append(max(1,min(int(limit),500)))
    with sqlite3.connect(database_path) as conn:
        conn.row_factory=sqlite3.Row
        return [dict(r) for r in conn.execute(sql,params).fetchall()]
