import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config.constants import TARGET_SCORE

INK, MUTED, GRID = "#edf4ff", "#93a8c6", "rgba(120,160,220,.15)"
BLUE, VIOLET = "#268cff", "#8b5cf6"

def _dark(fig, height=300):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=MUTED, family="Inter, sans-serif"),
                      margin=dict(l=10, r=10, t=30, b=10), height=height, legend=dict(orientation="h", y=-0.2))
    fig.update_xaxes(gridcolor=GRID, zeroline=False); fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig

def trend_figure(points, target=TARGET_SCORE):
    """points: list of (datetime, score)."""
    df = pd.DataFrame(points, columns=["when", "score"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["when"], y=df["score"], mode="lines+markers", name="Your score", fill="tozeroy",
                             line=dict(color=BLUE, width=3), marker=dict(size=8), fillcolor="rgba(38,140,255,.12)"))
    fig.add_hline(y=target, line=dict(color="#a78bfa", dash="dash", width=1.5), annotation_text=f"Target {target}", annotation_font_color=MUTED)
    fig.update_yaxes(range=[0, 100])
    return _dark(fig)

def radar_figure(axes, target=TARGET_SCORE):
    names = list(axes); vals = [axes[n] for n in names]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=names + names[:1], fill="toself", name="You", line=dict(color=BLUE), fillcolor="rgba(38,140,255,.25)"))
    fig.add_trace(go.Scatterpolar(r=[target] * (len(names) + 1), theta=names + names[:1], name="Target", line=dict(color=VIOLET, dash="dash")))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(range=[0, 100], gridcolor=GRID, tickfont=dict(color=MUTED)), angularaxis=dict(gridcolor=GRID, tickfont=dict(color=INK))))
    return _dark(fig, 320)

def score_trend(rows, days=None):
    """Back-compat helper used by older pages: plots all rows."""
    if not rows:
        st.info("Complete evaluations to build your performance trend."); return
    df = pd.DataFrame(rows).sort_values("created_at")
    fig = px.line(df, x="created_at", y="overall_score", markers=True, range_y=[0, 100])
    st.plotly_chart(_dark(fig), use_container_width=True)

def bar_by_type(df):
    fig = px.bar(df, x="evaluation_type", y="overall_score", range_y=[0, 100], color_discrete_sequence=[BLUE])
    return _dark(fig, 280)
