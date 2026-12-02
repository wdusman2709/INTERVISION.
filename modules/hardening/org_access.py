"""Authorization wrappers for organization-scoped reads and writes."""
import sqlite3
from config.permissions import allowed

class OrganizationAccessError(PermissionError):
    pass


def require_org_permission(db_path, user_id, org_id, permission="read"):
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT role FROM organization_members WHERE organization_id=? AND user_id=?",
            (int(org_id), int(user_id)),
        ).fetchone()
    if not row or not allowed(row[0], permission):
        raise OrganizationAccessError("You do not have permission to access this workspace action.")
    return row[0]


def list_org_members(db_path, org_id, user_id, organization_members):
    require_org_permission(db_path, user_id, org_id, "read")
    return organization_members(db_path, org_id)


def list_org_rubrics(db_path, org_id, user_id, list_custom_rubrics):
    require_org_permission(db_path, user_id, org_id, "read")
    return list_custom_rubrics(db_path, org_id)


def list_org_assessments(db_path, org_id, user_id, list_organization_assessments):
    require_org_permission(db_path, user_id, org_id, "read")
    return list_organization_assessments(db_path, org_id)


def list_org_evaluations(db_path, org_id, user_id, list_evaluations, *, limit=300):
    require_org_permission(db_path, user_id, org_id, "read")
    return list_evaluations(db_path, org_id=org_id, limit=limit)


def save_org_rubric(db_path, org_id, user_id, save_custom_rubric, *args, **kwargs):
    require_org_permission(db_path, user_id, org_id, "manage_rubrics")
    return save_custom_rubric(db_path, org_id, user_id, *args, **kwargs)


def save_org_assessment(db_path, org_id, user_id, save_organization_assessment, *args, **kwargs):
    require_org_permission(db_path, user_id, org_id, "write")
    return save_organization_assessment(db_path, org_id, user_id, *args, **kwargs)
