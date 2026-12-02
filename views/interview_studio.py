import streamlit as st
from config.settings import DATABASE_PATH
from modules.interview_engine import build_session
from modules.evaluation_service import run_and_save
from components.result_view import render_result, render_failure
from components.session import go

def render(user):
    st.title("Interview Studio")
    st.caption("Practise written answers to role-based questions and get scored with the interview rubric.")
    topic = st.text_input("Role or topic", "Python development")
    count = st.slider("Questions", 1, 5, 3)
    if st.button("Generate practice session", type="primary", key="studio_gen"):
        st.session_state.practice_questions = build_session(topic, count)
        st.session_state.practice_topic = topic
    for i, q in enumerate(st.session_state.get("practice_questions", []), 1):
        with st.expander(f"Question {i}", expanded=(i == 1)):
            st.write(q)
            ans = st.text_area("Your response", key=f"practice_answer_{i}", height=140)
            if st.button("Evaluate answer", key=f"practice_eval_{i}"):
                if not ans.strip():
                    st.error("Write an answer first.")
                else:
                    with st.spinner("Evaluating…"):
                        result, eid = run_and_save(DATABASE_PATH, user, prompt=q, response_text=ans, evaluation_type="interview",
                                                   source_type="interview_studio", source_id=f"{st.session_state.get('practice_topic', topic)}#{i}")
                    render_result(result, eid) if eid else render_failure(result)
    st.divider()
    if st.button("Start a full mock interview", key="studio_full", icon="🎤"):
        go("profile")
    st.caption("Voice and video interviews are planned extensions; this studio is text based today.")
