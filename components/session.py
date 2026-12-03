import streamlit as st
from modules.audit import record_event
from config.settings import DATABASE_PATH
from modules.persistent_sessions import COOKIE_NAME, revoke_session

def go(page):
    st.session_state.page = page
    st.rerun()

def sign_out():
    user = st.session_state.get("user")
    token = None
    try:
        import extra_streamlit_components as stx
        manager = stx.CookieManager(key="intervision_logout_cookie_manager")
        token = manager.get(COOKIE_NAME)
        revoke_session(DATABASE_PATH, token)
        manager.delete(COOKIE_NAME)
    except Exception:
        # Even if browser-cookie cleanup fails, clear this server-side session.
        revoke_session(DATABASE_PATH, token)
    if user:
        record_event(DATABASE_PATH, user["id"], "logout", "Signed out")
    st.session_state.clear()
    st.rerun()
