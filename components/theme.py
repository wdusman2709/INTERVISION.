"""Loads the single INTERVISION dark theme (assets/styles/*.css) once per run."""
import streamlit as st
from config.settings import STYLES_DIR

CSS_FILES = ("theme.css", "components.css", "dashboard.css", "responsive.css")  # order matters

def load_css():
    parts = []
    for name in CSS_FILES:
        f = STYLES_DIR / name
        if f.exists():
            parts.append(f.read_text(encoding="utf-8"))
    return "\n".join(parts)

def load_theme():
    st.markdown(f"<style>{load_css()}</style>", unsafe_allow_html=True)
