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

# --- HARDCODED SETTINGS (STRICT) ---
TIME_MODES = {
    "12 Hours": {"interval": "5m",  "days": 0.5, "window": 5},
    "24 Hours": {"interval": "5m",  "days": 1,   "window": 10},
    "48 Hours": {"interval": "15m", "days": 2,   "window": 5},
    "3 Days":   {"interval": "15m", "days": 3,   "window": 8},
    "1 Week":   {"interval": "30m", "days": 7,   "window": 5},
    "2 Weeks":  {"interval": "60m", "days": 14,  "window": 5},
    "1 Month":  {"interval": "60m", "days": 30,  "window": 8},
    "3 Months": {"interval": "1d",  "days": 90,  "window": 3},
    "6 Months": {"interval": "1d",  "days": 180, "window": 5},
    "1 Year":   {"interval": "1d",  "days": 365, "window": 10},
}

# --- DATA ENGINE ---
@st.cache_data(ttl=300)
def get_market_data(ticker, mode_key):
    settings = TIME_MODES[mode_key]
    # Fetch slightly more data to ensure the first pivot isn't cut off
    fetch_days = settings["days"] * 1.1
    if fetch_days < 1: fetch_days = 1
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        # Remove timezone for clean slicing
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        
        # Exact slice
        cutoff = datetime.now() - timedelta(days=settings["days"])
        return df[df.index >= cutoff]
    except: return pd.DataFrame()

def generate_crisp_heatmap(df, mode_key, y_res=3000):
    """
    Generates 'Hard Lines' that persist until hit. 
    No blur. No fading. High contrast accumulation.
    """
    # 1. HIGH RES GRID
    p_min = df['Low'].min() * 0.95
    p_max = df['High'].max() * 1.05
    y_bins = np.linspace(p_min, p_max, y_res)
    
    # Matrix: Rows=Price, Cols=Time
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. DETECT PIVOTS
    highs = df['High'].values
    lows = df['Low'].values
    
    # Window for pivot detection (Dynamic based on TF)
    order = TIME_MODES[mode_key]["window"]
    
    # Find indices of local maxima/minima
    # This is mathematically cleaner than a loop
    high_idxs = argrelextrema(highs, np.greater, order=order)[0]
    low_idxs = argrelextrema(lows, np.less, order=order)[0]
    
    # Leverage bands to project
    leverages = [100, 50, 25, 10]
    
    # 3. DRAW LINES (ACCUMULATION)
    # We iterate through pivots and "draw" a line to the right until price hits it
    
    # --- SHORTS (Resistance) ---
    for t_start in high_idxs:
        entry_price = highs[t_start]
        # Calculate strength based on Volume if available, else 1.0
        strength = 1.0 
        
        for lev in leverages:
            # Liq Price
            liq_price = entry_price * (1 + (1/lev))
            
            if liq_price > p_max: continue
            
            # Find Grid Index
            y_idx = np.searchsorted(y_bins, liq_price)
            
            # Find End Time (When price hits this level)
            # Look at future Highs
            future_highs = highs[t_start+1:]
            hit_indices = np.where(future_highs >= liq_price)[0]
            
            if len(hit_indices) > 0:
                # It gets hit: Line stops at that index
                duration = hit_indices[0] + 1 # relative to t_start
                t_end = t_start + duration
            else:
                # Never hit: Line goes to end
                t_end = n_cols
                
            # Draw the line (Add heat)
            # We make the line 3 pixels thick for visibility
            y_s = max(0, y_idx - 1)
            y_e = min(y_res, y_idx + 2)
            
            # Add value (Accumulate)
            # Higher leverage = thinner, sharper risk
            intensity = strength * (0.5 if lev == 100 else 0.3)
            matrix[y_s:y_e, t_start:t_end] += intensity

    # --- LONGS (Support) ---
    for t_start in low_idxs:
        entry_price = lows[t_start]
        strength = 1.0 
        
        for lev in leverages:
            liq_price = entry_price * (1 - (1/lev))
            
            if liq_price < p_min: continue
            
            y_idx = np.searchsorted(y_bins, liq_price)
            
            # Find End Time (When price hits this level)
            # Look at future Lows
            future_lows = lows[t_start+1:]
            hit_indices = np.where(future_lows <= liq_price)[0]
            
            if len(hit_indices) > 0:
                duration = hit_indices[0] + 1
                t_end = t_start + duration
            else:
                t_end = n_cols
                
            y_s = max(0, y_idx - 1)
            y_e = min(y_res, y_idx + 2)
            
            intensity = strength * (0.5 if lev == 100 else 0.3)
            matrix[y_s:y_e, t_start:t_end] += intensity

    # 4. CLIP & NORMALIZE
    # Cap extreme brightness to prevent washout
    cap = np.percentile(matrix, 99.5)
    if cap > 0: matrix = np.clip(matrix, 0, cap) / cap
    
    return matrix, y_bins, df

# --- UI ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

# --- CONTROLS ---
with st.container():
    c1, c2 = st.columns([1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"], index=0)
    with c2: mode = st.selectbox("HEATMAP DURATION", list(TIME_MODES.keys()), index=1)

# --- PLOTTING ---
df = get_market_data(ticker, mode)

if not df.empty and len(df) > 10:
    z, y, plot_df = generate_crisp_heatmap(df, mode)
    
    fig = go.Figure()

    # 1. HEATMAP (Crisp)
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth=False, # FALSE = Sharp Pixels (No Blur)
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Transparent
            [0.1, '#1a0033'],        # Faint Background
            [0.2, '#240046'],        # Purple
            [0.4, '#0070F3'],        # Blue
            [0.6, '#FF0080'],        # Pink
            [0.8, '#00F0FF'],        # Cyan
            [1.0, '#FFFFFF']         # White (High Overlap)
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. CANDLES
    fig.add_trace(go.Candlestick(
        x=plot_df.index,
        open=plot_df['Open'], high=plot_df['High'],
        low=plot_df['Low'], close=plot_df['Close'],
        increasing_line_color='#00F0FF', 
        decreasing_line_color='#FF0080',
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
            side='right'
        )
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Stats
    curr = plot_df['Close'].iloc[-1]
    st.markdown(f"""
    <div class="metric-container" style="margin-top:20px;">
        <div class="metric-card"><div class="metric-label">Price</div><div class="metric-value grad-cyan-text">${curr:,.2f}</div></div>
        <div class="metric-card"><div class="metric-label">Range High</div><div class="metric-value text-silver">${plot_df['High'].max():,.2f}</div></div>
        <div class="metric-card"><div class="metric-label">Range Low</div><div class="metric-value text-silver">${plot_df['Low'].min():,.2f}</div></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing Data... (If empty, market might be closed or fetching failed)")