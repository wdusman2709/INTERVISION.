import streamlit as st

def notice(message, kind="info"):
    getattr(st, kind, st.info)(message)
