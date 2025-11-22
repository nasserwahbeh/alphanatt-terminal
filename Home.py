import streamlit as st
import sys
import os
import textwrap

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="AlphaNatt Terminal",
    page_icon="💠", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- INJECT THEME ---
inject_custom_css()

# --- LANDING PAGE CONTENT ---
# We use textwrap.dedent to prevent the indented HTML from being interpreted as a code block
st.markdown(textwrap.dedent("""
<style>
    /* Local overrides for the landing page specific typography */
    .landing-container {
        height: 85vh;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
    }
    
    .landing-sub {
        font-family: 'Inter', sans-serif;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.4em;
        color: #64748b;
        text-transform: uppercase;
        margin-bottom: 1.5rem;
        text-shadow: 0 0 10px rgba(100, 116, 139, 0.2);
    }
    
    .landing-title {
        font-family: 'Inter', sans-serif;
        font-size: clamp(3rem, 8vw, 7rem); /* Responsive massive font */
        font-weight: 800;
        line-height: 0.95;
        letter-spacing: -0.04em;
        color: white;
        margin-bottom: 2rem;
        text-shadow: 0 0 40px rgba(255, 255, 255, 0.1);
    }
    
    .landing-instruction {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        color: #475569;
        letter-spacing: 0.2em;
        margin-top: 2rem;
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 12px 24px;
        border-radius: 99px;
        background: rgba(255, 255, 255, 0.02);
        transition: all 0.3s ease;
    }
    
    .landing-instruction:hover {
        border-color: rgba(34, 211, 238, 0.4);
        color: #94a3b8;
        box-shadow: 0 0 20px rgba(34, 211, 238, 0.1);
    }
    
    /* Animation for the title entrance */
    .animate-enter {
        animation: fadeUp 1.2s cubic-bezier(0.2, 0.8, 0.2, 1) forwards;
        opacity: 0;
        transform: translateY(20px);
    }
    
    @keyframes fadeUp {
        to { opacity: 1; transform: translateY(0); }
    }
</style>

<div class="landing-container">
    <div class="landing-sub animate-enter" style="animation-delay: 0.1s;">AlphaNatt Quantitative</div>
    
    <div class="landing-title animate-enter" style="animation-delay: 0.3s;">
        COMMAND<br>
        <span class="title-gradient">CENTER</span>
    </div>
    
    <div class="landing-instruction animate-enter" style="animation-delay: 0.6s;">
        SELECT A MODULE FROM THE SIDEBAR
    </div>
</div>
"""), unsafe_allow_html=True)