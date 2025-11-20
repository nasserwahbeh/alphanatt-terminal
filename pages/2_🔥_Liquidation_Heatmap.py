import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
from scipy.ndimage import gaussian_filter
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
    fetch_days = max(2, settings["days"] * 2.5) # 2.5x Buffer for cloud generation
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        return df
    except: return pd.DataFrame()

def generate_confluence_heatmap(df, mode_key, y_res=1600):
    """
    The 'Anti-Spaghetti' Engine.
    Uses vertical Gaussian Beams to merge nearby lines into coherent clouds.
    """
    # 1. GRID
    p_min = df['Low'].min() * 0.97
    p_max = df['High'].max() * 1.03
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. DATA
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Volume Weighting
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else: vol_norm = np.zeros_like(volumes)
    vol_norm = 0.3 + (vol_norm * 0.7)
    
    # 3. BEAM PROFILE (The "Glow" Math)
    # Instead of a 1px line, we project a 9px tall Gaussian Beam.
    # Overlapping beams add up (Confluence).
    beam_height = 9
    beam_curve = np.exp(-np.linspace(-2, 2, beam_height)**2) # Soft edges, bright center
    
    active_shorts = {} 
    active_longs = {} 
    
    leverages = [100, 50, 25]
    window = 3
    
    for t in range(window, n_cols):
        curr_h = highs[t]
        curr_l = lows[t]
        
        # --- A. PIVOTS ---
        # Swing High
        if highs[t-1] == max(highs[t-window:t+1]):
            base = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 + 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    # Add intensity (Accumulate)
                    active_shorts[idx] = active_shorts.get(idx, 0) + (intensity * 0.6)

        # Swing Low
        if lows[t-1] == min(lows[t-window:t+1]):
            base = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                lvl = base * (1 - 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    active_longs[idx] = active_longs.get(idx, 0) + (intensity * 0.6)
                    
        # --- B. WIPEOUT (Stop Run) ---
        h_idx = np.searchsorted(y_bins, curr_h)
        l_idx = np.searchsorted(y_bins, curr_l)
        
        # Wipe zones touched by price
        active_shorts = {k:v for k,v in active_shorts.items() if k > h_idx}
        active_longs = {k:v for k,v in active_longs.items() if k < l_idx}
        
        # --- C. RENDER BEAMS (The Merge Logic) ---
        # Instead of drawing lines, we project the beam profile
        
        # Shorts
        for idx, val in active_shorts.items():
            start = max(0, idx - beam_height//2)
            end = min(y_res, idx + beam_height//2 + 1)
            
            # Calculate slice indices for the beam profile
            p_start = 0 if idx - beam_height//2 >= 0 else -(idx - beam_height//2)
            p_end = beam_height if idx + beam_height//2 < y_res else beam_height - ((idx + beam_height//2) - y_res) - 1
            
            if start < end:
                beam_slice = beam_curve[p_start:p_start+(end-start)]
                if len(beam_slice) == (end-start):
                    # Add the weighted beam to the matrix column
                    matrix[start:end, t] += val * beam_slice
            
            active_shorts[idx] *= 0.995 # Slow decay

        # Longs
        for idx, val in active_longs.items():
            start = max(0, idx - beam_height//2)
            end = min(y_res, idx + beam_height//2 + 1)
            
            p_start = 0 if idx - beam_height//2 >= 0 else -(idx - beam_height//2)
            p_end = beam_height if idx + beam_height//2 < y_res else beam_height - ((idx + beam_height//2) - y_res) - 1
            
            if start < end:
                beam_slice = beam_curve[p_start:p_start+(end-start)]
                if len(beam_slice) == (end-start):
                    matrix[start:end, t] += val * beam_slice

            active_longs[idx] *= 0.995

    # 4. SLICE & CONTRAST
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    mask = df.index >= cutoff_date
    
    if not any(mask): return matrix, y_bins, df
    
    start_idx = np.argmax(mask)
    final_matrix = matrix[:, start_idx:]
    final_df = df.loc[mask]
    
    # 5. DYNAMIC NORMALIZATION (Fixes Color)
    # We clip the top 1% outliers so the main clouds pop
    v_max = np.percentile(final_matrix, 99) 
    if v_max > 0:
        final_matrix = np.clip(final_matrix / v_max, 0, 1)
        
    # 6. NOISE GATE (Fixes Spaghetti)
    # If a pixel is < 15% intensity, make it 0 (Black)
    # This cleans up the weak, stray lines
    final_matrix[final_matrix < 0.15] = 0
    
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
    z, y, plot_df = generate_confluence_heatmap(full_df, mode)
    
    fig = go.Figure()

    # 1. CLOUD LAYER
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        # This ensures it looks organic, not blocky
        zsmooth='best', 
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void (Black)
            [0.1, '#1a0033'],        # Faint Purple
            [0.3, '#3C096C'],        # Deep Purple
            [0.5, '#0070F3'],        # Blue
            [0.7, '#00F0FF'],        # Cyan
            [0.9, '#FFFFFF'],        # White Hot (Confluence)
            [1.0, '#FFFFFF']
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. CANDLES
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
        height=800, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=10, b=20),
        hovermode="x unified", showlegend=False, xaxis_rangeslider_visible=False,
        
        xaxis=dict(showgrid=False, zeroline=False, color='#444', tickfont=dict(family='Space Grotesk', size=10)),
        yaxis=dict(showgrid=True, gridcolor='#1a1a1a', gridwidth=1, zeroline=False, color='#444', side='right', tickfont=dict(family='Space Grotesk', size=10))
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Stats
    curr = plot_df['Close'].iloc[-1]
    st.markdown(f"""
    <div style="margin-top:20px; font-family:'Space Grotesk'; color:#666; font-size:12px; display:flex; gap:30px;">
        <div>PRICE: <span style="color:#fff; font-size:16px;">${curr:,.2f}</span></div>
        <div>MODE: <span style="color:#00F0FF">{mode}</span></div>
        <div>DATA: <span style="color:#fff">{len(plot_df)} candles</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing... Data stream starting.")