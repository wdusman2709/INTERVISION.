"""Theme-aware Plotly chart helpers shared across INTERVISION pages."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config.constants import TARGET_SCORE


def _palette():
    light = st.session_state.get("iv_theme") == "light"
    return {
        "ink": "#172033" if light else "#f1f5f9",
        "muted": "#58677d" if light else "#a8b5c7",
        "grid": "rgba(71,85,105,.16)" if light else "rgba(148,163,184,.16)",
        "primary": "#0d9488" if light else "#14b8a6",
        "secondary": "#0891b2" if light else "#a5f3fc",
        "panel": "rgba(255,255,255,0)" if light else "rgba(17,24,39,0)",
    }


def _theme(fig, height=300):
    p = _palette()
    fig.update_layout(
        paper_bgcolor=p["panel"], plot_bgcolor=p["panel"],
        font=dict(color=p["muted"], family="Inter, sans-serif"),
        margin=dict(l=10, r=10, t=30, b=10), height=height,
        legend=dict(orientation="h", y=-0.2),
        hoverlabel=dict(bgcolor="#ffffff" if st.session_state.get("iv_theme") == "light" else "#1f2937",
                        font_color=p["ink"], bordercolor=p["grid"]),
    )
    fig.update_xaxes(gridcolor=p["grid"], zeroline=False, tickfont=dict(color=p["muted"]))
    fig.update_yaxes(gridcolor=p["grid"], zeroline=False, tickfont=dict(color=p["muted"]))
    return fig


def trend_figure(points, target=TARGET_SCORE):
    """Build a score trend from a list of (datetime, score) points."""
    p = _palette()
    df = pd.DataFrame(points, columns=["when", "score"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["when"], y=df["score"], mode="lines+markers", name="Your score",
        fill="tozeroy", line=dict(color=p["primary"], width=3), marker=dict(size=8),
        fillcolor="rgba(20,184,166,.12)",
    ))
    fig.add_hline(y=target, line=dict(color=p["secondary"], dash="dash", width=1.5),
                  annotation_text=f"Target {target}", annotation_font_color=p["muted"])
    fig.update_yaxes(range=[0, 100])
    return _theme(fig)


def radar_figure(axes, target=TARGET_SCORE):
    p = _palette()
    names = list(axes)
    vals = [axes[n] for n in names]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals + vals[:1], theta=names + names[:1], fill="toself", name="You",
        line=dict(color=p["primary"]), fillcolor="rgba(20,184,166,.20)",
    ))
    fig.add_trace(go.Scatterpolar(
        r=[target] * (len(names) + 1), theta=names + names[:1], name="Target",
        line=dict(color=p["secondary"], dash="dash"),
    ))
    fig.update_layout(polar=dict(
        bgcolor="rgba(0,0,0,0)",
        radialaxis=dict(range=[0, 100], gridcolor=p["grid"], tickfont=dict(color=p["muted"])),
        angularaxis=dict(gridcolor=p["grid"], tickfont=dict(color=p["ink"])),
    ))
    return _theme(fig, 320)


def score_trend(rows, days=None):
    """Back-compat helper used by older pages: plots all rows."""
    if not rows:
        st.info("Complete evaluations to build your performance trend.")
        return
    df = pd.DataFrame(rows).sort_values("created_at")
    fig = px.line(df, x="created_at", y="overall_score", markers=True, range_y=[0, 100])
    st.plotly_chart(_theme(fig), use_container_width=True)


def bar_by_type(df):
    p = _palette()
    fig = px.bar(df, x="evaluation_type", y="overall_score", range_y=[0, 100],
                 color_discrete_sequence=[p["primary"]])
    return _theme(fig, 280)
