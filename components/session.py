import streamlit as st
from modules.audit import record_event
from config.settings import DATABASE_PATH

def go(page):
    st.session_state.page = page
    st.rerun()

def sign_out():
    user = st.session_state.get("user")
    if user:
        record_event(DATABASE_PATH, user["id"], "logout", "Signed out")
    st.session_state.clear()
    st.session_state.user = None
    st.rerun()
