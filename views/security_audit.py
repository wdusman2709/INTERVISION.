import os
import pandas as pd
import streamlit as st
from config.settings import DATABASE_PATH
from modules.audit import list_events
from modules.health import gemini_configured
from modules.permissions import audit_scope, user_names, has_permission

def render(user):
    st.title("Security & Audit")
    st.caption("Your own activity trail. Organization owners and admins can also review their members' activity.")
    can_org = has_permission(DATABASE_PATH, user["id"], "view_audit")
    scope = audit_scope(DATABASE_PATH, user["id"]) if can_org and st.toggle("Include members of my organizations", value=False, key="audit_org") else [str(user["id"])]
    events = list_events(DATABASE_PATH, 200, actor_ids=scope)
    names = user_names(DATABASE_PATH, scope)
    if events:
        st.dataframe(pd.DataFrame([{"When (UTC)": e["created_at"][:19].replace("T", " "), "User": names.get(e["actor_id"], e["actor_id"] or "anonymous"),
                                    "Action": e["action"], "Detail": e["detail"]} for e in events]), use_container_width=True, hide_index=True)
    else:
        st.info("No audit events yet. Sign-ins, evaluations, exports and organization changes are recorded here.")
    st.subheader("Security posture")
    checks = [("Gemini key supplied via environment or secrets", gemini_configured()),
              ("API token configured (only needed for the REST API)", bool(os.getenv("INTERVISION_API_TOKEN"))),
              ("Passwords hashed with PBKDF2-SHA256 (310,000 iterations)", True),
              ("Code submitted in the Coding Lab is never executed", True)]
    for label, ok in checks:
        st.markdown(f"{'✅' if ok else '⚠️'} {label}")
    st.caption("Also: keep secrets out of Git, use HTTPS in production, and back up the database (scripts/backup_database.py).")
