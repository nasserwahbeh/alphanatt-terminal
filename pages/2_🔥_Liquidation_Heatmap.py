import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- CONFIG ---
st.set_page_config(page_title="Liq Heatmap | AlphaNatt", page_icon="🔥", layout="wide", initial_sidebar_state="collapsed")
inject_custom_css()

# --- CSS OVERRIDES ---
st.markdown("""
<style>
    [data-testid="stSidebar"] { display: none; }
    .control-deck {
        background: rgba(5, 5, 5, 0.9); border-bottom: 1px solid #222;
        padding: 15px; margin-bottom: 0px;
    }
    div[data-baseweb="select"] > div {
        background-color: #111 !important; border-color: #333 !important; color: #fff !important;
    }
</style>
""", unsafe_allow_html=True)

# --- SETTINGS ---
TIME_MODES = {
    "12 Hours": {"interval": "5m",  "days": 0.5},
    "24 Hours": {"interval": "5m",  "days": 1},
    "48 Hours": {"interval": "15m", "days": 2},
    "3 Days":   {"interval": "15m", "days": 3},
    "1 Week":   {"interval": "30m", "days": 7},
    "2 Weeks":  {"interval": "60m", "days": 14},
    "1 Month":  {"interval": "60m", "days": 30},
    "3 Months": {"interval": "1d",  "days": 90},
    "6 Months": {"interval": "1d",  "days": 180},
    "1 Year":   {"interval": "1d",  "days": 365},
}

# --- DATA ENGINE ---
@st.cache_data(ttl=300)
def get_market_data(ticker, mode_key):
    settings = TIME_MODES[mode_key]
    # FETCH BUFFER: Get 3x data to allow clouds to form before the view starts
    fetch_days = max(2, settings["days"] * 3)
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        return df
    except: return pd.DataFrame()

def generate_cloud_matrix(df, mode_key, y_res=1500):
    """
    Mk. VII Engine: Uses Gaussian Beam Projection instead of Lines.
    """
    # 1. GRID
    p_min = df['Low'].min() * 0.97
    p_max = df['High'].max() * 1.03
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. ARRAYS
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Volume Intensity (Weighted)
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else: vol_norm = np.zeros_like(volumes)
    vol_norm = 0.2 + (vol_norm * 0.8) # Minimum brightness
    
    # 3. BEAM GENERATOR (The Gaussian Spread)
    # Instead of 1 pixel, we paint a weighted band: [0.2, 0.5, 1.0, 0.5, 0.2]
    # This creates the "Soft Cloud" look immediately without blurring later
    beam_width = 7 # Vertical pixels
    beam_profile = np.exp(-np.linspace(-2, 2, beam_width)**2) # Gaussian curve
    
    # 4. LOGIC
    active_shorts = {} # {y_idx: {intensity, start_time}}
    active_longs = {} 
    
    leverages = [100, 50, 25]
    window = 3
    
    for t in range(window, n_cols):
        curr_h = highs[t]
        curr_l = lows[t]
        
        # --- A. DETECT PIVOTS ---
        # Swing High -> Shorts
        if highs[t-1] == max(highs[t-window:t+1]):
            base = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 + 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    # Accumulate intensity if level already exists
                    curr_val = active_shorts.get(idx, 0)
                    active_shorts[idx] = curr_val + (intensity * 0.5)

        # Swing Low -> Longs
        if lows[t-1] == min(lows[t-window:t+1]):
            base = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 - 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    curr_val = active_longs.get(idx, 0)
                    active_longs[idx] = curr_val + (intensity * 0.5)
                    
        # --- B. WIPEOUT (Stop Run) ---
        h_idx = np.searchsorted(y_bins, curr_h)
        l_idx = np.searchsorted(y_bins, curr_l)
        
        # Wipe logic
        active_shorts = {k:v for k,v in active_shorts.items() if k > h_idx}
        active_longs = {k:v for k,v in active_longs.items() if k < l_idx}
        
        # --- C. RENDER BEAMS ---
        # Paint Shorts
        for idx, val in active_shorts.items():
            # Apply Gaussian Beam vertically
            start = max(0, idx - beam_width//2)
            end = min(y_res, idx + beam_width//2 + 1)
            
            # How much of the beam fits?
            prof_start = 0 if idx - beam_width//2 >= 0 else -(idx - beam_width//2)
            prof_end = beam_width if idx + beam_width//2 < y_res else beam_width - ((idx + beam_width//2) - y_res) - 1
            
            if start < end:
                # Add heat using the profile (Soft edges)
                slice_profile = beam_profile[prof_start:prof_start + (end-start)]
                if len(slice_profile) == (end-start):
                     matrix[start:end, t] += val * slice_profile
            
            active_shorts[idx] *= 0.995 # Very slow decay

        # Paint Longs
        for idx, val in active_longs.items():
            start = max(0, idx - beam_width//2)
            end = min(y_res, idx + beam_width//2 + 1)
            
            prof_start = 0 if idx - beam_width//2 >= 0 else -(idx - beam_width//2)
            prof_end = beam_width if idx + beam_width//2 < y_res else beam_width - ((idx + beam_width//2) - y_res) - 1
            
            if start < end:
                slice_profile = beam_profile[prof_start:prof_start + (end-start)]
                if len(slice_profile) == (end-start):
                    matrix[start:end, t] += val * slice_profile

            active_longs[idx] *= 0.995

    # 5. SLICE & NORMALIZE
    # Cut to user view
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    mask = df.index >= cutoff_date
    
    if not any(mask): return matrix, y_bins, df
    
    start_idx = np.argmax(mask)
    final_matrix = matrix[:, start_idx:]
    final_df = df.loc[mask]
    
    # Dynamic Normalization (Crucial for Colors)
    # Find the 99th percentile heat in the visible area to set "White Hot"
    v_max = np.percentile(final_matrix, 99.5)
    if v_max > 0:
        final_matrix = np.clip(final_matrix / v_max, 0, 1)
    
    return final_matrix, y_bins, final_df

# --- UI HEADER ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

# --- CONTROLS ---
with st.container():
    c1, c2 = st.columns([1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "DOGE-USD"], index=0)
    with c2: mode = st.selectbox("HEATMAP VIEW", list(TIME_MODES.keys()), index=1)

# --- PLOTTING ---
full_df = get_market_data(ticker, mode)

if not full_df.empty and len(full_df) > 20:
    z, y, plot_df = generate_cloud_matrix(full_df, mode)
    
    fig = go.Figure()

    # 1. HEATMAP (Exact Palette: Black->Purple->Blue->Pink->Cyan->White)
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth='best', # Smooths the pixels horizontally
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Transparent Background
            [0.1, '#180029'],        # Deepest Purple
            [0.3, '#3C096C'],        # Deep Violet
            [0.5, '#0070F3'],        # Electric Blue
            [0.7, '#FF0080'],        # Hot Pink
            [0.85, '#00F0FF'],       # Cyan
            [1.0, '#FFFFFF']         # White Hot Liquidation
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. CANDLESTICKS (Neon)
    fig.add_trace(go.Candlestick(
        x=plot_df.index,
        open=plot_df['Open'], high=plot_df['High'],
        low=plot_df['Low'], close=plot_df['Close'],
        increasing_line_color='#00F0FF', increasing_fillcolor='rgba(0,240,255,0.1)',
        decreasing_line_color='#FF0080', decreasing_fillcolor='rgba(255,0,128,0.1)',
        name='Price'
    ))

    # 3. LAYOUT
    fig.update_layout(
        height=800,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=10, b=20),
        hovermode="x unified",
        showlegend=False,
        xaxis_rangeslider_visible=False,
        
        xaxis=dict(
            showgrid=False, zeroline=False, color='#444',
            tickfont=dict(family='Space Grotesk', size=10)
        ),
        yaxis=dict(
            showgrid=True, gridcolor='#1a1a1a', gridwidth=1,
            zeroline=False, color='#444',
            tickfont=dict(family='Space Grotesk', size=10),
            side='right',
            title=dict(text="PRICE LEVELS", font=dict(family='Space Grotesk', size=10))
        )
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Footer
    curr = plot_df['Close'].iloc[-1]
    st.markdown(f"""
    <div style="margin-top:20px; font-family:'Space Grotesk'; color:#666; font-size:12px; display:flex; gap:30px;">
        <div>PRICE: <span style="color:#fff; font-size:16px;">${curr:,.2f}</span></div>
        <div>MODE: <span style="color:#00F0FF">{mode}</span></div>
        <div>DATA: <span style="color:#fff">{len(plot_df)} candles</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing Data Stream... Please refresh in 5 seconds.")