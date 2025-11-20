import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
from scipy.ndimage import uniform_filter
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
    # Fetch 3x Data for Pre-Roll Calculation
    fetch_days = max(2, settings["days"] * 3)
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        return df
    except: return pd.DataFrame()

def generate_block_cloud(df, mode_key, y_res=600):
    """
    Mk. X Engine: 'Block Cloud'
    Uses coarser bins and Box Filters to create square-edged clouds.
    """
    # 1. COARSE GRID (Bigger Squares)
    p_min = df['Low'].min() * 0.95
    p_max = df['High'].max() * 1.05
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. DATA ARRAYS
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Volume Weighting
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else: vol_norm = np.zeros_like(volumes)
    vol_norm = 0.3 + (vol_norm * 0.7)
    
    # 3. PIVOT LOGIC
    active_shorts = {} 
    active_longs = {} 
    
    leverages = [100, 50, 25]
    window = 3
    
    for t in range(window, n_cols):
        curr_h = highs[t]
        curr_l = lows[t]
        
        # A. DETECT PIVOTS
        if highs[t-1] == max(highs[t-window:t+1]):
            base = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 + 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    # Accumulate Heat
                    active_shorts[idx] = active_shorts.get(idx, 0) + (intensity * 0.8)

        if lows[t-1] == min(lows[t-window:t+1]):
            base = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 - 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    active_longs[idx] = active_longs.get(idx, 0) + (intensity * 0.8)
                    
        # B. WIPEOUT (Liquidity Taken)
        h_idx = np.searchsorted(y_bins, curr_h)
        l_idx = np.searchsorted(y_bins, curr_l)
        
        active_shorts = {k:v for k,v in active_shorts.items() if k > h_idx}
        active_longs = {k:v for k,v in active_longs.items() if k < l_idx}
        
        # C. FILL MATRIX (Raw Injection)
        for idx, val in active_shorts.items():
            matrix[idx, t] += val
            active_shorts[idx] *= 0.99 
            
        for idx, val in active_longs.items():
            matrix[idx, t] += val
            active_longs[idx] *= 0.99 

    # 4. THE BOX FILTER (Square Clouds)
    # uniform_filter creates "blocks" instead of "blobs"
    # size=(vertical_spread, horizontal_spread)
    # (8, 2) means merge 8 bins vertically (tall blocks) and blend 2 time steps
    block_matrix = uniform_filter(matrix, size=(8, 2))
    
    # 5. CONTRAST BOOST
    # Clip high values to make white hotspots appear faster
    v_max = np.percentile(block_matrix, 99)
    if v_max > 0: block_matrix = np.clip(block_matrix / v_max, 0, 1)

    # 6. CLEAN NOISE (Remove faint spaghetti)
    block_matrix[block_matrix < 0.15] = 0
    
    # 7. SLICE TO VIEW
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    mask = df.index >= cutoff_date
    
    if not any(mask): return matrix, y_bins, df
    
    start_idx = np.argmax(mask)
    final_matrix = block_matrix[:, start_idx:]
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
    z, y, plot_df = generate_block_cloud(full_df, mode)
    
    fig = go.Figure()

    # 1. HEATMAP (Square Blocks)
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth=False, # <--- CRITICAL: FALSE = PIXELS, TRUE = BLUR
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.1, '#240046'],        # Dark Purple
            [0.3, '#5A189A'],        # Purple
            [0.5, '#0070F3'],        # Blue
            [0.7, '#00F0FF'],        # Cyan
            [1.0, '#FFFFFF']         # White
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
        <div>GRID: <span style="color:#fff">BLOCK CLOUD</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing...")