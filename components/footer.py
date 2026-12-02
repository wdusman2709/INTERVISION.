import html
import streamlit as st
from modules.health import overall_status

def render_footer(db_path):
    ok, msg, version = overall_status(db_path)
    dot = "iv-dot-ok" if ok else "iv-dot-bad"
    st.markdown(f'<div class="iv-footer"><span>🛡️ Secure &amp; reliable</span><span>Powered by Google Gemini</span>'
                f'<span>INTERVISION v{html.escape(version)} · Intelligent assessment platform</span>'
                f'<span><i class="iv-dot {dot}"></i>{html.escape(msg)}</span></div>', unsafe_allow_html=True)
