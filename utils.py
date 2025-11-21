import streamlit as st

def inject_custom_css():
    st.markdown("""
    <style>
        /* GLOBAL FONTS & THEME */
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;500;700&family=Inter:wght@300;400&display=swap');
        
        .stApp { background-color: #000000; font-family: 'Inter', sans-serif; }
        
        /* HIDE STREAMLIT BLOAT BUT KEEP NAV VISIBLE */
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        
        /* Make the top header transparent but keep buttons clickable */
        header[data-testid="stHeader"] {
            background-color: rgba(0,0,0,0); /* Transparent */
            z-index: 1;
        }
        
        /* Style the Sidebar Toggle Button (The Arrow) */
        button[kind="header"] {
            color: #444; /* Make the arrow grey */
            background-color: transparent;
        }
        button[kind="header"]:hover {
            color: #00F0FF; /* Neon Cyan on hover */
        }
        
        /* GRADIENTS */
        .grad-palette-text { background: linear-gradient(90deg, #FF0080 0%, #7928CA 33%, #0070F3 66%, #00F0FF 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .grad-cyan-text { background: linear-gradient(180deg, #00F0FF 0%, #0080FF 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .grad-pink-text { background: linear-gradient(180deg, #FF0080 0%, #FF4444 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .text-silver { color: #888; }

        /* HEADER STYLE */
        .header-container {
            border-bottom: 1px solid #1a1a1a; padding-bottom: 20px; margin-bottom: 40px;
            display: flex; justify-content: space-between; align-items: flex-end;
        }
        .sub-title { font-family: 'Space Grotesk', sans-serif; font-size: 12px; color: #666; letter-spacing: 4px; text-transform: uppercase; margin-bottom: 5px; }
        .main-title { font-family: 'Space Grotesk', sans-serif; font-size: 72px; font-weight: 300; letter-spacing: -2px; line-height: 1; margin: 0; }
        
        /* METRIC CARDS */
        .metric-container { display: grid; grid-template-columns: repeat(6, 1fr); gap: 20px; margin-bottom: 60px; }
        .metric-card { background: transparent; padding: 15px 0; border-bottom: 1px solid #222; position: relative; }
        .metric-card::after { content: ''; position: absolute; bottom: -1px; left: 0; width: 0%; height: 1px; background: linear-gradient(90deg, #FF0080, #00F0FF); transition: width 0.5s ease; }
        .metric-card:hover::after { width: 100%; }
        
        .metric-label { font-family: 'Space Grotesk', sans-serif; font-size: 11px; color: #555; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 5px; }
        .metric-value { font-family: 'Space Grotesk', sans-serif; font-size: 42px; font-weight: 500; letter-spacing: -1px; line-height: 1; }
        .metric-sub { font-family: 'Inter', sans-serif; font-size: 12px; color: #444; margin-top: 5px; }

        /* SIDEBAR CLEANUP */
        section[data-testid="stSidebar"] { background-color: #050505; border-right: 1px solid #1a1a1a; }
        .css-17lntkn { color: #888; }
    </style>
    """, unsafe_allow_html=True)