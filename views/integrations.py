import importlib.util, os
import streamlit as st
from config.settings import DATABASE_PATH, GEMINI_MODEL
from integrations.github_integration import status
from modules.health import capabilities, gemini_configured
from modules.notifications import system_status

def render(user):
    st.title("API & Integrations")
    st.subheader("AI provider")
    (st.success if gemini_configured() else st.warning)(
        f"Gemini key found. Model: {GEMINI_MODEL}. (A key being present does not prove the service is reachable; run an evaluation to confirm.)"
        if gemini_configured() else "No Gemini key found. Add GEMINI_API_KEY as an environment variable or in .streamlit/secrets.toml.")
    st.subheader("REST API")
    have_fastapi = importlib.util.find_spec("fastapi") is not None
    st.write(f"FastAPI installed: **{'yes' if have_fastapi else 'no'}** · API token set: **{'yes' if os.getenv('INTERVISION_API_TOKEN') else 'no'}**")
    st.code("pip install -r requirements-api.txt\nexport INTERVISION_API_TOKEN=<long-random-value>\nuvicorn api.main:app --host 0.0.0.0 --port 8000", language="bash")
    st.subheader("GitHub")
    st.info(status()["message"] + " (Not implemented yet — no remote actions are performed.)")
    st.subheader("Platform status")
    st.json({**system_status(DATABASE_PATH), "capabilities": {n: ("ready" if ok else "not ready") for n, ok, _ in capabilities(DATABASE_PATH)}})
