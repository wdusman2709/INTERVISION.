import streamlit as st
from config.settings import DATABASE_PATH
from modules.assessments import create_assessment, list_assessments
from modules.audit import record_event
from modules.evaluation_service import run_and_save
from components.result_view import render_result, render_failure

CATEGORY_RUBRIC = {"Academic": "academic", "Technical": "coding_explanation", "Professional": "interview", "General": "general"}

def render(user):
    st.title("Assessment Center")
    st.caption("Create reusable assessments, then take them and get evaluated with the same engine as the Universal Evaluator.")
    create_tab, take_tab = st.tabs(["Create assessment", "Take an assessment"])
    with create_tab:
        with st.form("assessment_create"):
            title = st.text_input("Assessment title")
            category = st.selectbox("Category", list(CATEGORY_RUBRIC))
            prompt = st.text_area("Task or prompt")
            if st.form_submit_button("Save assessment", type="primary"):
                try:
                    aid = create_assessment(DATABASE_PATH, user["id"], title, category, prompt)
                    record_event(DATABASE_PATH, user["id"], "assessment_saved", f"{title.strip()} (#{aid})")
                    st.success("Assessment saved. Open the next tab to take it.")
                except ValueError as e:
                    st.error(str(e))
    rows = list_assessments(DATABASE_PATH, user["id"])
    with take_tab:
        if not rows:
            st.info("Create your first assessment in the previous tab.")
            return
        chosen = st.selectbox("Assessment", rows, format_func=lambda r: f"{r['title']} · {r['category']}")
        st.markdown(f"**Task:** {chosen['prompt']}")
        answer = st.text_area("Your answer", height=200, key=f"assess_answer_{chosen['id']}")
        if st.button("Evaluate my answer", type="primary", key=f"assess_eval_{chosen['id']}"):
            if not answer.strip():
                st.error("Write an answer first.")
            else:
                with st.spinner("Evaluating…"):
                    result, eid = run_and_save(DATABASE_PATH, user, prompt=chosen["prompt"], response_text=answer,
                                               evaluation_type=CATEGORY_RUBRIC.get(chosen["category"], "general"),
                                               source_type="assessment", source_id=chosen["id"])
                render_result(result, eid) if eid else render_failure(result)
    st.subheader("Your assessment library")
    st.dataframe([{"ID": r["id"], "Title": r["title"], "Category": r["category"], "Created": r["created_at"]} for r in rows] or [],
                 use_container_width=True, hide_index=True)
