import streamlit as st
from config.constants import APP_NAME, APP_VERSION
from config.navigation import split_navigation, active_nav_key
from components.session import go, sign_out
from modules.hardening.backup_access import backup_feature_enabled

def render_sidebar(current_page, user):
    active = active_nav_key(current_page)
    main, secondary = split_navigation()
    if not backup_feature_enabled():
        secondary = [item for item in secondary if item[0] != 'database_backup']
    with st.sidebar:
        st.markdown('<div class="iv-brand"><span class="iv-brand-mark">🧠</span><div><b>INTERVISION</b><br><small>Intelligence</small></div></div>', unsafe_allow_html=True)
        for group, tag in ((main, "main"), (secondary, "secondary")):
            if tag == "secondary":
                st.divider()
            for key, label, icon in group:
                if st.button(label, icon=icon, key=f"nav_{key}", use_container_width=True,
                             type="primary" if key == active else "secondary"):
                    go(key)
        st.divider()
        st.caption(f"Signed in as {user['display_name']}")
        if st.button("Sign out", key="nav_signout", icon="🚪", use_container_width=True):
            sign_out()
        st.caption(f"{APP_NAME} v{APP_VERSION}")
