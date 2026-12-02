import streamlit as st
from config.settings import DATABASE_PATH
from modules.coding_engine import inspect_python
from modules.evaluation_service import run_and_save
from components.result_view import render_result, render_failure

def render(user):
    st.title("Coding Lab")
    st.caption("Check your Python statically, then get your explanation of it evaluated. Code is parsed, never executed.")
    problem = st.text_area("Problem statement", height=90, placeholder="e.g. Return the two indices whose values sum to a target.")
    code = st.text_area("Python code", height=240, placeholder="def solve():\n    return 42")
    explanation = st.text_area("Explain your approach, complexity and edge cases", height=140)
    c1, c2 = st.columns(2)
    if c1.button("Check syntax", key="code_check", use_container_width=True):
        r = inspect_python(code)
        (st.success if r["valid"] else st.error)(r["message"])
        if r["valid"]:
            st.caption(f"{r['lines']} lines · {r['functions']} functions · {r['classes']} classes · imports: {', '.join(r['imports']) or 'none'}")
            for w in r["warnings"]: st.warning(w)
    if c2.button("Evaluate my explanation", key="code_eval", type="primary", use_container_width=True):
        if not (problem.strip() and code.strip() and explanation.strip()):
            st.error("Fill in the problem, your code and your explanation.")
        else:
            if not inspect_python(code)["valid"]:
                st.warning("Your code has a syntax error; it will be evaluated as written.")
            with st.spinner("Evaluating…"):
                result, eid = run_and_save(DATABASE_PATH, user, prompt=problem,
                                           response_text=f"CODE (not executed):\n{code}\n\nEXPLANATION:\n{explanation}",
                                           evaluation_type="coding_explanation", source_type="coding_lab")
            render_result(result, eid) if eid else render_failure(result)
    st.info("The AI evaluates your reasoning and code reading. It does not run your code, so correctness on test cases is not verified.")
