import html
import streamlit as st

def render_result(result, eid=None):
    """Compact evaluation result: score, dimensions, strengths, improvements, feedback."""
    c1, c2 = st.columns([1, 3])
    c1.metric("Overall score", f"{result['overall_score']:.0f}/100")
    c2.caption(f"Rubric: {result.get('rubric_label', result.get('evaluation_type'))}" + (f" · Saved as evaluation #{eid}" if eid else ""))
    for name, score in (result.get("dimensions") or {}).items():
        label = name.replace("_", " ").title()
        if score is None:
            st.caption(f"{label}: not applicable")
        else:
            st.progress(max(0, min(100, int(score))) / 100, text=f"{label} — {score}/100")
    for title, key in (("Strengths", "strengths"), ("To improve", "improvements"), ("Missing concepts", "missing_concepts"), ("Next steps", "suggested_next_steps")):
        items = result.get(key) or []
        if items:
            st.markdown(f"**{title}**")
            for i in items[:6]:
                st.markdown(f"- {html.escape(str(i))}")
    if result.get("feedback"):
        st.markdown("**Feedback**"); st.write(result["feedback"])

def render_failure(result):
    st.error(result.get("error", "The evaluation could not be completed."))
    st.caption("Nothing was saved. Check the Gemini key under Settings → API & Integrations, then try again.")
