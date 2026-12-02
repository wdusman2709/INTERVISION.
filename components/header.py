import html
import streamlit as st
from config.navigation import get_navigation, active_nav_key
from modules.notifications import list_notifications
from modules.permissions import org_roles
from modules.search import search_workspace
from modules.analytics import time_ago
from components.session import go, sign_out

def _mobile_nav_changed():
    labels = {label: key for key, label, _ in get_navigation()}
    st.session_state.page = labels[st.session_state.mobile_nav_select]

def render_header(user, db_path, page):
    """Top bar: search, notifications, user menu. Also a compact page selector for small screens."""
    notes = list_notifications(db_path, user["id"])
    unread = sum(1 for n in notes if n["recent"])
    with st.container(key="topbar"):
        c_search, c_bell, c_user = st.columns([6, 1.1, 2.2], vertical_alignment="center")
        query = c_search.text_input("Search", key="global_search", label_visibility="collapsed",
                                    placeholder="Search your assessments and evaluations…")
        with c_bell.popover(f"🔔 {unread}" if unread else "🔔", use_container_width=True):
            st.markdown("**Notifications**")
            if not notes:
                st.caption("Nothing new. Activity from your account appears here.")
            for n in notes:
                st.markdown(f"**{html.escape(n['title'])}** · <span class='iv-muted'>{time_ago(n['time'])}</span>", unsafe_allow_html=True)
        roles = sorted(set(org_roles(db_path, user["id"]).values()))
        with c_user.popover(user["display_name"], use_container_width=True):
            st.caption(user.get("email", ""))
            st.caption("Role: " + (", ".join(roles) if roles else "Personal workspace"))
            if st.button("Settings", key="hdr_settings", icon="⚙️", use_container_width=True):
                go("account")
            if st.button("Sign out", key="hdr_signout", icon="🚪", use_container_width=True):
                sign_out()
    with st.container(key="mobile_nav"):
        nav = get_navigation(); labels = [l for _, l, _ in nav]; keys = [k for k, _, _ in nav]
        active = active_nav_key(page)
        if active in keys:
            st.session_state["mobile_nav_select"] = labels[keys.index(active)]  # keep in sync with sidebar clicks
        st.selectbox("Go to", labels, key="mobile_nav_select", on_change=_mobile_nav_changed)
    if query and query.strip():
        results = search_workspace(db_path, user["id"], query)
        with st.container(border=True, key="panel_search"):
            if not results:
                st.caption("No matches. Try a different word from the question or title.")
            for i, r in enumerate(results):
                a, b = st.columns([5, 1], vertical_alignment="center")
                a.markdown(f"**{html.escape(r['title'])}**  \n<span class='iv-muted'>{html.escape(r['kind'])} · {html.escape(r['detail'])}</span>", unsafe_allow_html=True)
                if b.button("Open", key=f"search_open_{i}"):
                    go(r["page"])
