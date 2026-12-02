from __future__ import annotations
import hashlib, hmac, secrets, sqlite3, json, re
from pathlib import Path


def _connect(db_path):
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=10000')
    return conn


def initialize_accounts(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with _connect(db_path) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          email TEXT NOT NULL UNIQUE COLLATE NOCASE,
          display_name TEXT NOT NULL,
          password_hash TEXT NOT NULL,
          password_salt TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS organizations (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL,
          invite_code TEXT NOT NULL UNIQUE,
          created_by INTEGER NOT NULL REFERENCES users(id),
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS organization_members (
          organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
          user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('owner','admin','member')),
          joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (organization_id,user_id)
        );
        CREATE TABLE IF NOT EXISTS organization_assessments (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
          title TEXT NOT NULL,
          evaluation_type TEXT NOT NULL,
          prompt TEXT NOT NULL,
          reference_answer TEXT NOT NULL DEFAULT '',
          created_by INTEGER NOT NULL REFERENCES users(id),
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS organization_rubrics (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
          name TEXT NOT NULL,
          dimensions_json TEXT NOT NULL,
          guidance TEXT NOT NULL DEFAULT '',
          created_by INTEGER NOT NULL REFERENCES users(id),
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          UNIQUE(organization_id,name)
        );
        ''')


def _password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 310_000).hex()


def create_user(db_path, email, display_name, password):
    email = email.strip().lower()
    display_name = display_name.strip()
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        raise ValueError('Enter a valid email address.')
    if len(display_name) < 2:
        raise ValueError('Name must contain at least 2 characters.')
    if len(password) < 10:
        raise ValueError('Use a password with at least 10 characters.')
    salt = secrets.token_bytes(16)
    with _connect(db_path) as c:
        try:
            cur = c.execute('INSERT INTO users(email,display_name,password_hash,password_salt) VALUES(?,?,?,?)',
                            (email, display_name, _password(password, salt), salt.hex()))
        except sqlite3.IntegrityError:
            raise ValueError('An account with this email already exists.')
        user_id = int(cur.lastrowid)
        # Claim evaluations created by the earlier single-user build for the first account.
        user_count = c.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if user_count == 1 and 'evaluations' in tables:
            cols = {r[1] for r in c.execute('PRAGMA table_info(evaluations)')}
            if 'owner_id' in cols:
                c.execute("UPDATE evaluations SET owner_id=? WHERE owner_id='local' OR owner_id IS NULL", (str(user_id),))
        return user_id


def authenticate(db_path, email, password):
    with _connect(db_path) as c:
        row = c.execute('SELECT * FROM users WHERE email=? COLLATE NOCASE', (email.strip(),)).fetchone()
    if not row:
        return None
    expected = _password(password, bytes.fromhex(row['password_salt']))
    if not hmac.compare_digest(expected, row['password_hash']):
        return None
    return {'id': row['id'], 'email': row['email'], 'display_name': row['display_name']}


def get_user(db_path, user_id):
    with _connect(db_path) as c:
        r = c.execute('SELECT id,email,display_name,created_at FROM users WHERE id=?',(user_id,)).fetchone()
    return dict(r) if r else None


def create_organization(db_path, user_id, name):
    name = name.strip()
    if len(name) < 2:
        raise ValueError('Organization name must contain at least 2 characters.')
    code = secrets.token_urlsafe(8).replace('-', '').replace('_', '')[:10].upper()
    with _connect(db_path) as c:
        cur = c.execute('INSERT INTO organizations(name,invite_code,created_by) VALUES(?,?,?)',(name,code,user_id))
        oid = int(cur.lastrowid)
        c.execute('INSERT INTO organization_members(organization_id,user_id,role) VALUES(?,?,?)',(oid,user_id,'owner'))
    return {'id': oid, 'name': name, 'invite_code': code, 'role': 'owner'}


def join_organization(db_path, user_id, invite_code):
    with _connect(db_path) as c:
        org = c.execute('SELECT id,name,invite_code FROM organizations WHERE invite_code=?',(invite_code.strip().upper(),)).fetchone()
        if not org:
            raise ValueError('That invite code was not found.')
        c.execute('INSERT OR IGNORE INTO organization_members(organization_id,user_id,role) VALUES(?,?,\'member\')',(org['id'],user_id))
        return dict(org)


def list_user_organizations(db_path, user_id):
    with _connect(db_path) as c:
        rows = c.execute('''SELECT o.id,o.name,o.invite_code,m.role FROM organizations o
                            JOIN organization_members m ON m.organization_id=o.id
                            WHERE m.user_id=? ORDER BY o.name''',(user_id,)).fetchall()
    return [dict(r) for r in rows]


def organization_members(db_path, org_id):
    with _connect(db_path) as c:
        rows = c.execute('''SELECT u.display_name,u.email,m.role,m.joined_at FROM organization_members m
                            JOIN users u ON u.id=m.user_id WHERE m.organization_id=? ORDER BY m.joined_at''',(org_id,)).fetchall()
    return [dict(r) for r in rows]


def save_custom_rubric(db_path, org_id, user_id, name, dimensions, guidance):
    clean = {}
    for key, weight in dimensions.items():
        label = re.sub(r'[^a-z0-9_]+','_',key.strip().lower()).strip('_')
        if label:
            clean[label] = int(weight)
    if not 2 <= len(clean) <= 8:
        raise ValueError('A custom rubric needs 2 to 8 dimensions.')
    if any(v <= 0 for v in clean.values()):
        raise ValueError('All dimension weights must be positive.')
    if sum(clean.values()) != 100:
        raise ValueError('Dimension weights must add up to 100.')
    with _connect(db_path) as c:
        c.execute('''INSERT INTO organization_rubrics(organization_id,name,dimensions_json,guidance,created_by)
                     VALUES(?,?,?,?,?) ON CONFLICT(organization_id,name) DO UPDATE SET
                     dimensions_json=excluded.dimensions_json,guidance=excluded.guidance''',
                  (org_id,name.strip(),json.dumps(clean),guidance.strip(),user_id))


def list_custom_rubrics(db_path, org_id):
    with _connect(db_path) as c:
        rows = c.execute('SELECT id,name,dimensions_json,guidance FROM organization_rubrics WHERE organization_id=? ORDER BY name',(org_id,)).fetchall()
    return [{'id':r['id'],'name':r['name'],'dimensions':json.loads(r['dimensions_json']),'guidance':r['guidance']} for r in rows]


def save_organization_assessment(db_path, org_id, user_id, title, evaluation_type, prompt, reference_answer=''):
    title=title.strip(); prompt=prompt.strip()
    if len(title)<3: raise ValueError('Assessment title must contain at least 3 characters.')
    if not prompt: raise ValueError('Assessment prompt is required.')
    with _connect(db_path) as c:
        cur=c.execute("""INSERT INTO organization_assessments(organization_id,title,evaluation_type,prompt,reference_answer,created_by)
                         VALUES(?,?,?,?,?,?)""",(org_id,title,evaluation_type,prompt,reference_answer.strip(),user_id))
        return int(cur.lastrowid)


def list_organization_assessments(db_path, org_id):
    with _connect(db_path) as c:
        rows=c.execute('SELECT id,title,evaluation_type,prompt,reference_answer,created_at FROM organization_assessments WHERE organization_id=? ORDER BY created_at DESC,id DESC',(org_id,)).fetchall()
    return [dict(r) for r in rows]
