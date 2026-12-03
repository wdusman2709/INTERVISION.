import html
import streamlit as st
from config.constants import APP_NAME, APP_VERSION
from config.navigation import split_navigation, active_nav_key
from components.session import go, sign_out


def _sync_theme():
    st.session_state.iv_theme = "light" if st.session_state.get("iv_light_theme_toggle") else "dark"


def _nav_button(key, label, icon, active):
    if st.button(label, icon=icon, key=f"nav_{key}", use_container_width=True,
                 type="primary" if key == active else "secondary"):
        go(key)


def render_sidebar(current_page, user):
    active = active_nav_key(current_page)
    main, secondary = split_navigation()
    st.session_state.setdefault("iv_theme", "dark")
    st.session_state.setdefault("iv_light_theme_toggle", st.session_state.iv_theme == "light")
    display_name = html.escape(str(user.get("display_name", "User")))
    role = html.escape(str(user.get("role", "INTERVISION member")))
    initial = html.escape(display_name[:1].upper() or "U")

    with st.sidebar:
        st.markdown(
            '<div class="iv-side-brand"><div class="iv-side-logo">◈</div>'
            '<div class="iv-side-wordmark"><strong>INTERVISION</strong>'
            '<span>INTELLIGENCE PLATFORM</span></div></div>', unsafe_allow_html=True)
        st.markdown('<div class="iv-side-section-label">WORKSPACE</div>', unsafe_allow_html=True)
        for key, label, icon in main:
            _nav_button(key, label, icon, active)
        if secondary:
            st.markdown('<div class="iv-side-section-label iv-side-section-spaced">MANAGEMENT</div>', unsafe_allow_html=True)
            for key, label, icon in secondary:
                _nav_button(key, label, icon, active)
        st.markdown(
            '<div class="iv-gemini-card"><span class="iv-gemini-spark">✦</span>'
            '<div><b>Powered by Gemini AI</b><small>Smarter evaluation. Better growth.</small></div></div>',
            unsafe_allow_html=True)
        st.markdown('<div class="iv-side-section-label iv-side-section-spaced">PREFERENCES</div>', unsafe_allow_html=True)
        st.toggle("Light appearance", key="iv_light_theme_toggle", on_change=_sync_theme,
                  help="Switch independently between dark and light appearance.")
        st.markdown(
            f'<div class="iv-side-profile"><div class="iv-profile-avatar">{initial}</div>'
            f'<div class="iv-profile-copy"><b>{display_name}</b><small>{role}</small></div></div>',
            unsafe_allow_html=True)
        if st.button("Sign out", key="nav_signout", icon="🚪", use_container_width=True):
            sign_out()
        st.caption(f"{APP_NAME} · v{APP_VERSION}")
