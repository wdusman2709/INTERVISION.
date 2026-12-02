import streamlit as st
from contextlib import contextmanager

@contextmanager
def loading(message="Working…"):
    with st.spinner(message): yield
