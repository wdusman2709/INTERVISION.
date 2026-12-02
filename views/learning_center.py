import streamlit as st
from config.settings import DATABASE_PATH
from modules.evaluation_repository import list_evaluations
from modules.learning_engine import learning_plan
from components.empty_states import render_empty
from components.session import go

def render(user):
    st.title("Learning Center")
    st.caption("A study plan built from your last evaluations — recurring gaps first.")
    rows = list_evaluations(DATABASE_PATH, owner_id=user["id"], limit=50)
    if not rows:
        render_empty("No learning plan yet", "Complete an evaluation to receive personalised recommendations.", "Open the Universal Evaluator", "universal", key="learn")
        return
    plan = learning_plan(rows)
    st.caption(f"Based on your {plan['evaluated']} most recent evaluations.")
    a, b = st.columns(2)
    with a.container(border=True, key="panel_learn_weak"):
        st.markdown("**Skills to strengthen** (average below 70)")
        for k, v in plan["weak_dimensions"] or []:
            st.progress(v / 100, text=f"{k.replace('_', ' ').title()} — {v:.0f}/100")
        if not plan["weak_dimensions"]: st.success("No dimension is below 70. Aim higher with a harder task.")
    with b.container(border=True, key="panel_learn_concepts"):
        st.markdown("**Concepts to review** (most frequent first)")
        for concept, n in plan["missing_concepts"]:
            st.markdown(f"- {concept}" + (f"  ·  flagged {n}×" if n > 1 else ""))
        if not plan["missing_concepts"]: st.caption("No missing concepts were flagged recently.")
    with st.container(border=True, key="panel_learn_steps"):
        st.markdown("**Suggested next steps**")
        for step, _n in plan["next_steps"]: st.markdown(f"- {step}")
        if not plan["next_steps"]: st.caption("No next steps recorded yet.")
        if st.button("Practise in Interview Studio", key="learn_practice", type="primary"): go("interview_studio")
