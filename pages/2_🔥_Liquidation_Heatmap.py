import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
from scipy.signal import argrelextrema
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
    "12 Hours": {"interval": "5m",  "days": 0.5, "pivot_len": 5},
    "24 Hours": {"interval": "5m",  "days": 1,   "pivot_len": 10},
    "48 Hours": {"interval": "15m", "days": 2,   "pivot_len": 5},
    "3 Days":   {"interval": "15m", "days": 3,   "pivot_len": 8},
    "1 Week":   {"interval": "30m", "days": 7,   "pivot_len": 5},
    "2 Weeks":  {"interval": "60m", "days": 14,  "pivot_len": 5},
    "1 Month":  {"interval": "60m", "days": 30,  "pivot_len": 8},
    "3 Months": {"interval": "1d",  "days": 90,  "pivot_len": 3},
    "6 Months": {"interval": "1d",  "days": 180, "pivot_len": 5},
    "1 Year":   {"interval": "1d",  "days": 365, "pivot_len": 10},
}

# --- DATA ENGINE ---
@st.cache_data(ttl=300)
def get_market_data(ticker, mode_key):
    settings = TIME_MODES[mode_key]
    fetch_days = max(2, settings["days"] * 2.0) # Buffer for pivot finding
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        return df
    except: return pd.DataFrame()

def generate_pine_heatmap(df, mode_key, y_res=800):
    """
    Pine Script Port:
    1. Find Pivots
    2. Extend Zones Forward
    3. Stop Extension on Wick Contact (Liquidation)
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
    
    # Volume Normalization (Heat Intensity)
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else: vol_norm = np.zeros_like(volumes)
    vol_norm = 0.2 + (vol_norm * 0.8) # Base heat
    
    # 3. PIVOT DETECTION (Vectorized)
    pivot_len = TIME_MODES[mode_key]["pivot_len"]
    
    # Find Local Maxima (Swing Highs)
    high_idxs = argrelextrema(highs, np.greater, order=pivot_len)[0]
    # Find Local Minima (Swing Lows)
    low_idxs = argrelextrema(lows, np.less, order=pivot_len)[0]
    
    # 4. ZONE PROJECTION (The Loop)
    # We iterate through pivots and "draw" them until price hits them
    
    # --- RESISTANCE (Shorts Liquidation) ---
    for start_t in high_idxs:
        price_lvl = highs[start_t]
        intensity = vol_norm[start_t]
        
        # Find Y-Bin
        y_idx = np.searchsorted(y_bins, price_lvl)
        if not (0 <= y_idx < y_res): continue
        
        # Find End Time (When does price BREAK this level?)
        # We look for a future HIGH that is HIGHER than this level
        future_highs = highs[start_t+1:]
        hit_indices = np.where(future_highs >= price_lvl)[0]
        
        if len(hit_indices) > 0:
            duration = hit_indices[0] + 1 # Stop at the break candle
            end_t = start_t + duration
        else:
            end_t = n_cols # Never hit, goes to end
            
        # Draw the zone (3px thick block)
        y_s = max(0, y_idx - 1)
        y_e = min(y_res, y_idx + 2)
        
        # Fill Matrix
        matrix[y_s:y_e, start_t:end_t] += intensity

    # --- SUPPORT (Longs Liquidation) ---
    for start_t in low_idxs:
        price_lvl = lows[start_t]
        intensity = vol_norm[start_t]
        
        y_idx = np.searchsorted(y_bins, price_lvl)
        if not (0 <= y_idx < y_res): continue
        
        # Find End Time (When does price BREAK BELOW this level?)
        future_lows = lows[start_t+1:]
        hit_indices = np.where(future_lows <= price_lvl)[0]
        
        if len(hit_indices) > 0:
            duration = hit_indices[0] + 1
            end_t = start_t + duration
        else:
            end_t = n_cols
            
        y_s = max(0, y_idx - 1)
        y_e = min(y_res, y_idx + 2)
        
        matrix[y_s:y_e, start_t:end_t] += intensity

    # 5. SLICE TO VIEW
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    mask = df.index >= cutoff_date
    
    if not any(mask): return matrix, y_bins, df
    
    start_idx = np.argmax(mask)
    final_matrix = matrix[:, start_idx:]
    final_df = df.loc[mask]
    
    # Contrast Boost
    v_max = np.percentile(final_matrix, 99.5)
    if v_max > 0: final_matrix = np.clip(final_matrix / v_max, 0, 1)
    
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
    z, y, plot_df = generate_pine_heatmap(full_df, mode)
    
    fig = go.Figure()

    # 1. HEATMAP (Your Palette + Hard Pixels)
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth=False, # Hard Pixels (Coinglass Style)
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.1, '#1a0033'],        # Shadow Purple
            [0.3, '#3C096C'],        # Deep Purple
            [0.5, '#0070F3'],        # Electric Blue
            [0.7, '#00F0FF'],        # Cyan
            [0.9, '#FF0080'],        # Hot Pink
            [1.0, '#FFFFFF']         # White Hot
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
        <div>GRID: <span style="color:#fff">PINE LOGIC</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing...")