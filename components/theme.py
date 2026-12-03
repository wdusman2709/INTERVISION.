"""Session-aware INTERVISION theme loader.

The selected appearance is intentionally independent of the operating-system theme.
The preference is stored in Streamlit session state and never written to user data.
"""
from functools import lru_cache
from pathlib import Path
import streamlit as st
from config.settings import STYLES_DIR

CSS_FILES = ("theme.css", "components.css", "dashboard.css", "responsive.css")

THEMES = {
    "dark": {
        "bg": "#111827", "bg2": "#151f30", "panel": "#1f2937", "panel2": "#263447",
        "border": "#3b4a5e", "ink": "#ffffff", "muted": "#ffffff",
        "primary": "#14b8a6", "secondary": "#a5f3fc", "link": "#ffffff",
        "green": "#34d399", "amber": "#fbbf24", "red": "#fb7185",
        "sidebar": "#101a29", "shadow": "rgba(0,0,0,.18)",
    },
    "light": {
        "bg": "#f8fafc", "bg2": "#f1f5f9", "panel": "#ffffff", "panel2": "#f1f5f9",
        "border": "#e2e8f0", "ink": "#000000", "muted": "#000000",
        "primary": "#0d9488", "secondary": "#0891b2", "link": "#000000",
        "green": "#047857", "amber": "#a16207", "red": "#be123c",
        "sidebar": "#ffffff", "shadow": "rgba(15,23,42,.07)",
    },
}

@lru_cache(maxsize=1)
def load_css():
    parts = []
    for name in CSS_FILES:
        path = Path(STYLES_DIR) / name
        if path.exists():
            parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


def current_theme():
    return "light" if st.session_state.get("iv_theme") == "light" else "dark"


def load_theme():
    """Inject the shared design system using the current session appearance."""
    st.session_state.setdefault("iv_theme", "dark")
    tokens = THEMES[current_theme()]
    css_vars = ";".join(f"--iv-{key}:{value}" for key, value in tokens.items())
    override = f"\n:root{{--iv-radius:16px;{css_vars}}}\n"
    st.markdown(f"<style>{load_css()}{override}</style>", unsafe_allow_html=True)
