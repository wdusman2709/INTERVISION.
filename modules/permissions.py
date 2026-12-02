import sqlite3
from config.permissions import allowed, ROLES

def _rows(db_path, sql, params=()):
    with sqlite3.connect(db_path) as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute(sql, params)]

def org_roles(db_path, user_id):
    """{organization_id: role} for the user."""
    return {r["organization_id"]: r["role"] for r in _rows(
        db_path, "SELECT organization_id, role FROM organization_members WHERE user_id=?", (user_id,))}

def has_permission(db_path, user_id, permission, org_id=None):
    roles = org_roles(db_path, user_id)
    if org_id is not None:
        return allowed(roles.get(org_id, ""), permission)
    return any(allowed(r, permission) for r in roles.values())

def audit_scope(db_path, user_id):
    """User ids whose audit events this user may see: self, plus members of orgs where they hold view_audit."""
    ids = {str(user_id)}
    for org_id, role in org_roles(db_path, user_id).items():
        if allowed(role, "view_audit"):
            ids |= {str(r["user_id"]) for r in _rows(
                db_path, "SELECT user_id FROM organization_members WHERE organization_id=?", (org_id,))}
    return sorted(ids)

def user_names(db_path, ids):
    ids = [int(i) for i in ids if str(i).isdigit()]
    if not ids:
        return {}
    return {str(r["id"]): r["display_name"] for r in _rows(
        db_path, f"SELECT id, display_name FROM users WHERE id IN ({','.join('?'*len(ids))})", ids)}
