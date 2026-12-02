import streamlit as st

def render_empty(title, detail, action_label=None, action_page=None, key=None):
    """Empty state that invites an action instead of just reporting nothing."""
    with st.container(border=True, key=f"panel_empty_{key or title[:12]}"):
        st.markdown(f"**{title}**")
        st.caption(detail)
        if action_label and action_page:
            from components.session import go
            if st.button(action_label, key=f"empty_btn_{key or action_page}", type="primary"):
                go(action_page)
