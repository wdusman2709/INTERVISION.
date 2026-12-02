import html
import streamlit as st

def stat_card(icon, label, value, suffix="", delta=None, sub="", tone="blue"):
    """Reference-style KPI card. delta: str like '+12%' or None."""
    d = ""
    if delta:
        up = not str(delta).startswith("-")
        d = f'<div class="iv-delta {"up" if up else "down"}">{"↗" if up else "↘"} {html.escape(str(delta))}</div>'
    s = f'<div class="iv-stat-sub">{html.escape(sub)}</div>' if sub else ""
    return (f'<div class="iv-stat iv-tone-{tone}"><div class="iv-stat-icon">{icon}</div><div class="iv-stat-body">'
            f'<div class="iv-stat-label">{html.escape(label)}</div>'
            f'<div class="iv-stat-value">{html.escape(str(value))}<small>{html.escape(suffix)}</small></div>{d}{s}</div></div>')

def render_stat_cards(cards):
    cols = st.columns(len(cards))
    for col, c in zip(cols, cards):
        col.markdown(stat_card(**c), unsafe_allow_html=True)

def render_metrics(items):
    cols = st.columns(len(items))
    for col, (label, value, delta) in zip(cols, items):
        col.metric(label, value, delta)
