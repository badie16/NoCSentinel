from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="NoCSentinel", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>header{display:none!important}.block-container{padding:0!important;max-width:none!important}</style>", unsafe_allow_html=True)
components.html(Path(__file__).with_name("index.html").read_text(), height=1120, scrolling=True)
