import json
import pandas as pd
import streamlit as st
from config.settings import DATABASE_PATH
from modules.evaluation_repository import list_evaluations
from modules.export_service import rows_to_csv
from modules.reports import evaluation_pdf
from modules.audit import record_event
from components.empty_states import render_empty

def render(user):
    st.title("Reports")
    st.caption("Filter your evaluations, export them, or download a full PDF report.")
    rows = list_evaluations(DATABASE_PATH, owner_id=user["id"], limit=500)
    if not rows:
        render_empty("No reports yet", "Reports appear after your first completed evaluation.", "Open the Universal Evaluator", "universal", key="rep")
        return
    types = sorted({r["evaluation_type"] for r in rows})
    chosen = st.multiselect("Evaluation type", types, default=types)
    view = [r for r in rows if r["evaluation_type"] in chosen]
    table = [{"ID": r["id"], "Date": r["created_at"], "Type": r["evaluation_type"], "Source": r["source_type"], "Score": r["overall_score"], "Prompt": r["prompt"][:100]} for r in view]
    st.dataframe(pd.DataFrame(table), use_container_width=True, hide_index=True)
    csv = rows_to_csv([{k: v for k, v in t.items()} for t in table])
    if csv and st.download_button("Export CSV", csv, "intervision-report.csv", "text/csv", key="rep_csv"):
        record_event(DATABASE_PATH, user["id"], "export", "CSV report")
    if view:
        pick = st.selectbox("PDF report for evaluation", view, format_func=lambda r: f"#{r['id']} · {r['evaluation_type']} · {r['overall_score']:.0f}/100", key="rep_pick")
        row = dict(pick); row["result"] = json.loads(pick["result_json"] or "{}")
        if st.download_button("Download PDF report", evaluation_pdf(row), file_name=f"intervision-{pick['id']}.pdf", mime="application/pdf", key="rep_pdf"):
            record_event(DATABASE_PATH, user["id"], "export", f"PDF report #{pick['id']}")
