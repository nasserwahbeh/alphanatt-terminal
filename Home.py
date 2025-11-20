import streamlit as st
from utils import inject_custom_css

st.set_page_config(page_title="AlphaNatt Terminal", layout="wide")
inject_custom_css()

st.markdown("""
<div style="height: 80vh; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center;">
    <div style="font-family: 'Space Grotesk'; font-size: 14px; color: #666; letter-spacing: 4px; margin-bottom: 20px;">ALPHANATT QUANTITATIVE</div>
    <div class="grad-palette-text" style="font-family: 'Space Grotesk'; font-size: 90px; font-weight: 700; letter-spacing: -4px; line-height: 1;">COMMAND<br>CENTER</div>
    <div style="margin-top: 40px; font-family: 'Inter'; color: #444;">SELECT A MODULE FROM THE SIDEBAR</div>
</div>
""", unsafe_allow_html=True)