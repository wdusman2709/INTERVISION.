import pandas as pd
import streamlit as st
from config.settings import DATABASE_PATH
from modules.evaluation_repository import list_evaluations
from modules.analytics import summarize_scores, period_comparison, skill_axes, dimension_averages, trend_points
from components.charts import trend_figure, radar_figure, bar_by_type
from components.metric_cards import render_metrics
from components.empty_states import render_empty

def render(user):
    st.title("Performance Intelligence")
    st.caption("Evidence from your saved evaluations: trends, skills and where to focus next.")
    rows = list_evaluations(DATABASE_PATH, owner_id=user["id"], limit=500)
    if not rows:
        render_empty("No performance data yet", "Complete an evaluation and your trends and skill profile will appear here.", "Open the Universal Evaluator", "universal", key="perf")
        return
    s, c = summarize_scores(rows), period_comparison(rows, 30)
    render_metrics([("Evaluations", s["count"], None), ("Average score", f"{s['average']}/100", None if c["avg_delta"] is None else f"{c['avg_delta']:+.1f} vs prev 30d"),
                    ("Best score", f"{s['best']:.0f}/100", None), ("Improvement (first→latest)", "—" if s["improvement"] is None else f"{s['improvement']:+.1f}", None)])
    t1, t2, t3 = st.tabs(["Progress", "Skills", "By assessment type"])
    with t1:
        days = st.select_slider("Window (days)", [30, 90, 180, 365], value=180)
        pts = trend_points(rows, days)
        st.plotly_chart(trend_figure(pts), use_container_width=True) if pts else st.info("No evaluations in this window.")
    with t2:
        axes = skill_axes(rows)
        if len(axes) >= 3: st.plotly_chart(radar_figure(axes), use_container_width=True)
        dims = dimension_averages(rows)
        if dims:
            st.dataframe(pd.DataFrame([{"Dimension": k.replace("_", " ").title(), "Average": a, "Evaluations": n} for k, (a, n) in sorted(dims.items(), key=lambda x: x[1][0])]),
                         use_container_width=True, hide_index=True)
    with t3:
        df = pd.DataFrame(rows)
        st.plotly_chart(bar_by_type(df.groupby("evaluation_type", as_index=False)["overall_score"].mean()), use_container_width=True)
        st.download_button("Download analytics CSV", df[["id", "created_at", "evaluation_type", "overall_score"]].to_csv(index=False).encode(),
                           file_name="intervision-analytics.csv", mime="text/csv")
