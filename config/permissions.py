"""Role -> permission map. Roles match organization_members.role (owner/admin/member); 'viewer' is reserved."""
ROLES = {
    "owner": {"*"},
    "admin": {"read", "write", "manage_members", "manage_rubrics", "view_audit"},
    "member": {"read", "write"},
    "viewer": {"read"},
}

def allowed(role: str, permission: str) -> bool:
    perms = ROLES.get(role, set())
    return "*" in perms or permission in perms
