import sqlite3

def _like(q):
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"

def search_workspace(db_path, user_id, query, limit=8):
    """Search the user's own evaluations and saved assessments (prompt/title text)."""
    query = (query or "").strip()
    if len(query) < 2:
        return []
    like, out = _like(query), []
    with sqlite3.connect(db_path) as c:
        c.row_factory = sqlite3.Row
        try:  # each source is optional: a missing table must not hide results from the other
            for r in c.execute("SELECT id,evaluation_type,overall_score,prompt,created_at FROM evaluations "
                               "WHERE owner_id=? AND (prompt LIKE ? ESCAPE '\\' OR response_text LIKE ? ESCAPE '\\') "
                               "ORDER BY created_at DESC LIMIT ?", (str(user_id), like, like, limit)):
                out.append({"kind": "Evaluation", "title": r["prompt"][:90], "detail": f"{r['evaluation_type']} · {r['overall_score']:.0f}/100", "page": "history"})
        except sqlite3.Error:
            pass
        try:
            for r in c.execute("SELECT id,title,category FROM assessments WHERE owner_id=? AND (title LIKE ? ESCAPE '\\' OR prompt LIKE ? ESCAPE '\\') "
                               "ORDER BY id DESC LIMIT ?", (str(user_id), like, like, limit)):
                out.append({"kind": "Assessment", "title": r["title"], "detail": r["category"], "page": "assessments"})
        except sqlite3.Error:
            pass
    return out[:limit]
