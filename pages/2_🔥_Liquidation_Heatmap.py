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

# --- CSS ---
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
    fetch_days = max(2, settings["days"] * 3) # 3x buffer to find pivots before view starts
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        return df
    except: return pd.DataFrame()

def generate_hard_block_heatmap(df, mode_key, y_res=600):
    """
    Mk. XI Engine: 'Hard Block Persistence'
    1. Levels do NOT fade.
    2. Levels expand to neighbors (Thick Blocks).
    3. Levels vanish INSTANTLY on price contact.
    """
    # 1. COARSE GRID (Defined Blocks)
    p_min = df['Low'].min() * 0.95
    p_max = df['High'].max() * 1.05
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. ARRAYS
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Volume Weighting
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else: vol_norm = np.zeros_like(volumes)
    vol_norm = 0.4 + (vol_norm * 0.6) # Minimum brightness 40%
    
    # 3. PIVOT LOGIC (No Decay)
    active_shorts = {} # {y_index: intensity}
    active_longs = {} 
    
    leverages = [100, 50, 25, 10]
    window = 3
    
    for t in range(window, n_cols):
        curr_h = highs[t]
        curr_l = lows[t]
        
        # --- A. DETECT PIVOTS ---
        # Swing High -> Shorts Entering
        if highs[t-1] == max(highs[t-window:t+1]):
            base = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 + 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    # Accumulate: Add to existing stack, cap at 1.0 (White Hot)
                    current = active_shorts.get(idx, 0)
                    active_shorts[idx] = min(1.0, current + (intensity * 0.4))

        # Swing Low -> Longs Entering
        if lows[t-1] == min(lows[t-window:t+1]):
            base = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 - 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    current = active_longs.get(idx, 0)
                    active_longs[idx] = min(1.0, current + (intensity * 0.4))
                    
        # --- B. HARD WIPEOUT (Liquidity Taken) ---
        h_idx = np.searchsorted(y_bins, curr_h)
        l_idx = np.searchsorted(y_bins, curr_l)
        
        # Delete any level touched by price
        active_shorts = {k:v for k,v in active_shorts.items() if k > h_idx}
        active_longs = {k:v for k,v in active_longs.items() if k < l_idx}
        
        # --- C. RENDER BLOCKS (No Fade) ---
        # We expand the single index to a block of 3 pixels height for visibility
        for idx, val in active_shorts.items():
            matrix[max(0, idx-1):min(y_res, idx+2), t] = val # Set value directly
            
        for idx, val in active_longs.items():
            matrix[max(0, idx-1):min(y_res, idx+2), t] = val # Set value directly

    # 4. NO BLUR (Raw Pixels)
    
    # 5. SLICE
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    mask = df.index >= cutoff_date
    
    if not any(mask): return matrix, y_bins, df
    
    start_idx = np.argmax(mask)
    final_matrix = matrix[:, start_idx:]
    final_df = df.loc[mask]
    
    return final_matrix, y_bins, final_df

# --- UI ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

with st.container():
    c1, c2 = st.columns([1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "DOGE-USD"], index=0)
    with c2: mode = st.selectbox("HEATMAP VIEW", list(TIME_MODES.keys()), index=1)

# --- PLOT ---
full_df = get_market_data(ticker, mode)

if not full_df.empty and len(full_df) > 20:
    z, y, plot_df = generate_hard_block_heatmap(full_df, mode)
    
    fig = go.Figure()

    # 1. HARD BLOCK MAP
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth=False, # HARD PIXELS
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.2, '#240046'],        # Dark Purple (Low Interest)
            [0.4, '#7B2CBF'],        # Violet
            [0.6, '#0070F3'],        # Blue (Medium Interest)
            [0.8, '#00F0FF'],        # Cyan (High Interest)
            [1.0, '#FFFFFF']         # White (Massive Cluster)
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. NEON CANDLES
    fig.add_trace(go.Candlestick(
        x=plot_df.index,
        open=plot_df['Open'], high=plot_df['High'],
        low=plot_df['Low'], close=plot_df['Close'],
        increasing_line_color='#00F0FF', increasing_fillcolor='rgba(0,240,255,0.2)',
        decreasing_line_color='#FF0080', decreasing_fillcolor='rgba(255,0,128,0.2)',
        name='Price'
    ))

    # 3. LAYOUT
    fig.update_layout(
        height=800, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=10, b=20),
        hovermode="x unified", showlegend=False, xaxis_rangeslider_visible=False,
        
        xaxis=dict(showgrid=False, zeroline=False, color='#444', tickfont=dict(family='Space Grotesk', size=10)),
        yaxis=dict(showgrid=True, gridcolor='#1a1a1a', gridwidth=1, zeroline=False, color='#444', side='right', tickfont=dict(family='Space Grotesk', size=10))
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    curr = plot_df['Close'].iloc[-1]
    st.markdown(f"""
    <div style="margin-top:20px; font-family:'Space Grotesk'; color:#666; font-size:12px; display:flex; gap:30px;">
        <div>PRICE: <span style="color:#fff; font-size:16px;">${curr:,.2f}</span></div>
        <div>MODE: <span style="color:#00F0FF">{mode}</span></div>
        <div>GRID: <span style="color:#fff">HARD BLOCK</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing...")