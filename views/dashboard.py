import html
import streamlit as st
from config.constants import TARGET_SCORE, TAGLINE
from config.settings import DATABASE_PATH
from modules.evaluation_repository import list_evaluations
from modules.audit import list_events
from modules.analytics import (summarize_scores, period_comparison, skill_axes, mastered_delta, trend_points,
                               build_insights, recent_activity)
from modules.health import capabilities
from components.metric_cards import render_stat_cards
from components.charts import trend_figure, radar_figure
from components.empty_states import render_empty
from components.session import go

RANGES = {"1M": 30, "3M": 90, "6M": 180, "1Y": 365}

def _pct(v):
    return None if v is None else f"{v:+d}%"

def render(user):
    rows = list_evaluations(DATABASE_PATH, owner_id=user["id"], limit=500)
    summary, cmp_ = summarize_scores(rows), period_comparison(rows, 30)
    mastered, new_mastered = mastered_delta(rows)

    left, right = st.columns([3, 2], vertical_alignment="center")
    left.markdown(f'<div class="iv-welcome"><h1>Welcome back, {html.escape(user["display_name"])}!</h1>'
                  f'<p>Your AI-powered assessment and learning companion</p></div>', unsafe_allow_html=True)
    right.markdown(f'<div class="iv-tagline">{html.escape(TAGLINE)}</div>', unsafe_allow_html=True)

    render_stat_cards([
        dict(icon="👥", label="Total evaluations", value=summary["count"], delta=_pct(cmp_["count_delta_pct"]), sub="vs previous 30 days" if cmp_["count_delta_pct"] is not None else "", tone="blue"),
        dict(icon="🏆", label="Average score", value=f"{summary['average']:.1f}" if summary["average"] is not None else "—", suffix="/100",
             delta=None if cmp_["avg_delta"] is None else f"{cmp_['avg_delta']:+.1f}", tone="green"),
        dict(icon="📈", label="Improvement", value=_pct(cmp_["improvement_pct"]) or "—", sub="vs previous 30 days", tone="cyan"),
        dict(icon="⭐", label="Skills mastered", value=mastered, delta=f"+{new_mastered}" if new_mastered else None,
             sub=f"avg ≥ 80 over 2+ evaluations", tone="violet"),
    ])

    c_perf, c_skill, c_ins = st.columns([5, 4, 3])
    with c_perf.container(border=True, key="panel_perf"):
        h1, h2 = st.columns([3, 2], vertical_alignment="center")
        h1.markdown('<div class="iv-panel-title">Your performance overview</div>', unsafe_allow_html=True)
        span = h2.radio("Range", list(RANGES), index=2, horizontal=True, key="dash_range", label_visibility="collapsed")
        pts = trend_points(rows, RANGES[span])
        if pts:
            st.plotly_chart(trend_figure(pts), use_container_width=True)
        else:
            st.caption(f"No evaluations in the last {span}. Run one to see your trend.")
    with c_skill.container(border=True, key="panel_skill"):
        st.markdown('<div class="iv-panel-title">Skill intelligence profile</div>', unsafe_allow_html=True)
        axes = skill_axes(rows)
        if len(axes) >= 3:
            st.plotly_chart(radar_figure(axes), use_container_width=True)
        elif axes:
            for k, v in axes.items():
                st.progress(v / 100, text=f"{k} — {v:.0f}/100")
            st.caption("The radar appears once three skill areas have been assessed.")
        else:
            st.caption("Skill areas are built from your evaluation dimensions. Run an evaluation to begin.")
    with c_ins.container(border=True, key="panel_insights"):
        st.markdown('<div class="iv-panel-title">✦ AI insights</div>', unsafe_allow_html=True)
        for ins in build_insights(rows):
            st.markdown(f'<div class="iv-insight {ins["kind"]}"><b>{html.escape(ins["title"])}</b><span>{html.escape(ins["text"])}</span></div>', unsafe_allow_html=True)
        if st.button("View details", key="dash_ins_details"):
            go("analytics")
        st.caption(f"Insights are computed from your saved evaluations. Target: {TARGET_SCORE}/100.")

    c_qa, c_act, c_cap = st.columns([5, 4, 3])
    with c_qa.container(border=True, key="panel_qa"):
        st.markdown('<div class="iv-panel-title">⚡ Quick actions</div>', unsafe_allow_html=True)
        actions = [("qa_universal", "🧩", "Universal Evaluator", "Evaluate any submission", "universal"),
                   ("qa_mock", "🎙️", "Mock Interview", "Practice interview responses", "profile"),
                   ("qa_code", "💻", "Coding Lab", "Practice coding skills", "coding_lab"),
                   ("qa_progress", "📊", "View Progress", "Track your improvement", "analytics"),
                   ("qa_learning", "🎓", "Learning Plan", "Get a personalised plan", "learning_center"),
                   ("qa_reports", "📄", "View Reports", "Review your performance reports", "reports")]
        for i in range(0, len(actions), 3):
            for col, (key, icon, title, sub, page) in zip(st.columns(3), actions[i:i + 3]):
                with col.container(key=key):
                    if st.button(f"**{title}**  \n{sub}", icon=icon, key=f"btn_{key}", use_container_width=True):
                        go(page)
    with c_act.container(border=True, key="panel_activity"):
        a, b = st.columns([3, 1], vertical_alignment="center")
        a.markdown('<div class="iv-panel-title">🕘 Recent activity</div>', unsafe_allow_html=True)
        if b.button("View all", key="dash_viewall"):
            go("history")
        feed = recent_activity(rows, list_events(DATABASE_PATH, 50, actor_ids=[user["id"]]), 4)
        if not feed:
            st.caption("Your evaluations and exports will appear here.")
        for it in feed:
            st.markdown(f'<div class="iv-act"><div class="iv-act-ico">✓</div><div><b>{html.escape(it["title"])}</b>'
                        f'<span>{html.escape(it["detail"])} · {html.escape(it["ago"])}</span></div></div>', unsafe_allow_html=True)
    with c_cap.container(border=True, key="panel_caps"):
        st.markdown('<div class="iv-panel-title">⭐ Platform capabilities</div>', unsafe_allow_html=True)
        for name, ready, note in capabilities(DATABASE_PATH):
            st.markdown(f'<div class="iv-cap {"on" if ready else "off"}"><i>{"✔" if ready else "○"}</i>{html.escape(name)}<small>{html.escape(note)}</small></div>', unsafe_allow_html=True)

    if not rows:
        render_empty("No evaluations yet", "Evaluate your first answer to fill this dashboard with real scores, skills and insights.",
                     "Open the Universal Evaluator", "universal", key="dash_first")
