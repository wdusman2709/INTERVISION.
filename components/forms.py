import streamlit as st

def text_field(label, key, **kwargs): return st.text_input(label,key=key,**kwargs)
