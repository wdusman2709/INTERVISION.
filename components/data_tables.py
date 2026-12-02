import streamlit as st
import pandas as pd

def render_table(rows):
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info("Nothing to display yet.")
