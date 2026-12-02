from modules.audit import record_event, list_events
from modules.accounts import initialize_accounts, create_user, create_organization, join_organization
from modules.permissions import audit_scope, has_permission, user_names

def test_list_events_scoped_to_actor(tmp_path):
    db = tmp_path / "a.db"
    record_event(db, 1, "login"); record_event(db, 2, "login"); record_event(db, None, "login_failed")
    assert {e["actor_id"] for e in list_events(db, actor_ids=[1])} == {"1"}
    assert list_events(db, actor_ids=[]) == []
    assert len(list_events(db)) == 3

def test_org_admin_sees_members_but_member_sees_self(tmp_path):
    db = tmp_path / "b.db"; initialize_accounts(db)
    owner = create_user(db, "o@example.com", "Owner", "a secure password 123")
    member = create_user(db, "m@example.com", "Member", "a secure password 123")
    org = create_organization(db, owner, "Acme")
    join_organization(db, member, org["invite_code"])
    assert set(audit_scope(db, owner)) == {str(owner), str(member)}
    assert audit_scope(db, member) == [str(member)]
    assert has_permission(db, owner, "view_audit") and not has_permission(db, member, "view_audit")
    assert user_names(db, [owner])[str(owner)] == "Owner"

def test_record_event_never_raises(tmp_path):
    assert record_event(tmp_path / "missing_dir" / "x.db", 1, "x") is False
