import streamlit as st
import os
from PIL import Image

def get_app_icon():
    """Returns the custom app icon if available, otherwise a default emoji."""
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(current_dir, 'assets', 'alphanatt.ico')
        if os.path.exists(icon_path):
            return Image.open(icon_path)
    except Exception:
        pass
    return "💰"  # Default fallback

def inject_custom_css():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        
        /* === GLOBAL & BACKGROUND === */
        .stApp {
            /* MINIMAL Diagonal Gradient */
            background: linear-gradient(135deg, #030712 0%, #050914 50%, #0b1021 100%);
            font-family: 'Inter', sans-serif;
            color: #e2e8f0;
        }

        /* Force Streamlit Header to be transparent */
        header[data-testid="stHeader"] {
            background-color: transparent !important;
        }

        /* === SIDEBAR STYLING === */
        section[data-testid="stSidebar"] {
            /* Match the main page background for seamless look */
            background: linear-gradient(135deg, #030712 0%, #050914 50%, #0b1021 100%);
            border-right: 1px solid rgba(255, 255, 255, 0.05); /* Subtle edge */
        }
        
        /* Sidebar Text Color */
        section[data-testid="stSidebar"] .css-17lntkn, 
        section[data-testid="stSidebar"] h1, 
        section[data-testid="stSidebar"] h2, 
        section[data-testid="stSidebar"] h3, 
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] div {
            color: #94a3b8 !important; /* Slate-400 text */
        }

        /* Atmospheric Glows (Fixed Background) */
        .glow-container {
            position: fixed;
            top: 0; left: 0; width: 100%; height: 100%;
            z-index: -1;
            pointer-events: none;
            overflow: hidden;
            opacity: 0.4; 
        }
        .glow-blob {
            position: absolute;
            border-radius: 50%;
            filter: blur(120px);
            opacity: 0.3; 
        }
        /* Cyan/Purple Blobs */
        .blob-1 { top: -20%; left: 10%; width: 600px; height: 600px; background: rgba(37, 99, 235, 0.15); animation: pulse 8s infinite alternate; }
        .blob-2 { bottom: -10%; right: 10%; width: 500px; height: 500px; background: rgba(147, 51, 234, 0.15); animation: pulse 12s infinite alternate; }
        .blob-3 { top: 40%; left: 40%; width: 300px; height: 300px; background: rgba(6, 182, 212, 0.05); }

        @keyframes pulse {
            0% { opacity: 0.3; transform: scale(1); }
            100% { opacity: 0.5; transform: scale(1.1); }
        }

        /* Hide specific Streamlit elements */
        .stDeployButton { display: none !important; }
        footer { display: none !important; }
        #MainMenu { visibility: hidden; }
        
        .block-container { padding-top: 1rem !important; max-width: 1400px !important; }

        /* === HEADER STYLES === */
        .header-container {
            display: flex;
            justify-content: space-between;
            align-items: center;
            width: 100%;
            padding-top: 1rem;
        }

        .main-title {
            font-size: 4rem;
            font-weight: 200;
            color: white;
            letter-spacing: -0.02em;
            line-height: 1;
            margin: 0;
            text-shadow: 0 0 20px rgba(255, 255, 255, 0.1);
        }
        
        /* Cyan -> Purple Gradient */
        .title-gradient {
            font-weight: 700;
            background: linear-gradient(to right, #67e8f9, #c084fc);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            filter: drop-shadow(0 0 25px rgba(34,211,238,0.6));
        }

        .lorem-text {
            text-align: left;
            color: #e2e8f0;
            font-size: 1rem;
            font-weight: 500;
            letter-spacing: 0.05em;
            margin-top: 0.5rem;
            width: 100%;
            opacity: 0.9;
            text-shadow: 0 0 10px rgba(226, 232, 240, 0.3);
        }

        /* Top Right Info Block */
        .top-right-info {
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            gap: 6px;
        }
        
        /* Live Indicator */
        .live-indicator {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.1em;
            color: #22d3ee; /* Cyan-400 */
            text-transform: uppercase;
            background: rgba(34, 211, 238, 0.15);
            padding: 8px 16px;
            border-radius: 99px;
            border: 1px solid rgba(34, 211, 238, 0.4);
            box-shadow: 0 0 20px rgba(34, 211, 238, 0.4);
            text-shadow: 0 0 8px rgba(34, 211, 238, 0.8);
        }
        .ping-dot {
            position: relative;
            width: 8px;
            height: 8px;
            background: #22d3ee;
            border-radius: 50%;
            box-shadow: 0 0 10px #22d3ee;
        }
        .ping-dot::after {
            content: ''; position: absolute; inset: -4px; border-radius: 50%;
            background: #22d3ee; opacity: 0.4; animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;
        }
        @keyframes ping { 75%, 100% { transform: scale(2); opacity: 0; } }

        .update-text {
            font-size: 11px;
            font-weight: 600;
            color: #94a3b8;
            font-family: monospace;
            text-shadow: 0 0 5px rgba(148, 163, 184, 0.5);
        }

        /* === PILL METRICS (Bottom Left) === */
        .pill-container {
            display: flex;
            gap: 16px;
        }
        .floating-pill {
            flex: 1;
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 24px;
            padding: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            position: relative;
            overflow: hidden;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
        }
        
        /* Custom Glow for Net Profit */
        .pill-glow-cyan {
            box-shadow: 0 0 40px -5px rgba(34, 211, 238, 0.2);
            border-color: rgba(34, 211, 238, 0.3);
        }

        .floating-pill::before {
            content: ''; position: absolute; inset: 0;
            background: linear-gradient(to right, rgba(6,182,212,0.15), rgba(168,85,247,0.15));
            opacity: 0; transition: opacity 0.5s; filter: blur(20px);
        }
        .floating-pill:hover::before { opacity: 1; }
        
        .pill-label { 
            font-size: 11px; font-weight: 800; color: #cbd5e1; 
            letter-spacing: 0.15em; text-transform: uppercase; margin-bottom: 6px; z-index: 1; 
            text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
        }
        .pill-value { 
            font-size: 2.2rem; font-weight: 600; color: white; z-index: 1; 
            text-shadow: 0 0 25px rgba(255, 255, 255, 0.6);
        }
        .pill-sub { 
            font-size: 11px; font-weight: 600; color: #94a3b8; z-index: 1; margin-top: 4px; 
            text-shadow: 0 0 8px rgba(148, 163, 184, 0.4);
        }

        /* === RATIOS === */
        .ratios-container {
            display: flex;
            justify-content: space-between;
            align-items: center;
            height: 100%;
            padding: 0 20px;
            border-left: 1px dashed rgba(255,255,255,0.2);
            border-right: 1px dashed rgba(255,255,255,0.2);
        }
        .ratio-item { text-align: center; }
        .ratio-val { 
            font-size: 1.6rem; font-weight: 600; color: white; display: block;
            text-shadow: 0 0 20px rgba(255, 255, 255, 0.5);
        }
        .ratio-lbl { 
            font-size: 11px; font-weight: 800; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.15em; 
            text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
        }

        /* === ALLOCATION === */
        .allocation-container {
            padding: 20px;
            border-radius: 24px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            background: rgba(255, 255, 255, 0.02);
            transition: all 0.3s ease;
        }
        
        .alloc-header { display: flex; justify-content: space-between; margin-bottom: 10px; }
        .alloc-title { 
            font-size: 11px; font-weight: 800; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.15em; 
            text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
        }
        .alloc-status { font-size: 11px; font-family: monospace; font-weight: 800; letter-spacing: 0.05em; }
        
        .alloc-bar-bg {
            height: 12px; width: 100%;
            background: rgba(15, 23, 42, 0.6);
            border-radius: 999px;
            position: relative;
            overflow: hidden;
            border: 1px solid rgba(255,255,255,0.1);
            box-shadow: inset 0 2px 4px rgba(0,0,0,0.3);
        }
        .alloc-legend { 
            display: flex; justify-content: space-between; margin-top: 8px; 
            font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
            text-shadow: 0 0 12px rgba(255, 255, 255, 0.3); 
        }
        
        /* Valuation Colors (for Fair Value Model) */
        .val-overvalued { color: #f43f5e; text-shadow: 0 0 20px rgba(244, 63, 94, 0.6); }
        .val-undervalued { color: #22d3ee; text-shadow: 0 0 20px rgba(34, 211, 238, 0.6); }
        .val-fair { color: #e2e8f0; text-shadow: 0 0 20px rgba(226, 232, 240, 0.6); }
    </style>

    <!-- Background Blobs -->
    <div class="glow-container">
        <div class="glow-blob blob-1"></div>
        <div class="glow-blob blob-2"></div>
        <div class="glow-blob blob-3"></div>
    </div>
    """, unsafe_allow_html=True)