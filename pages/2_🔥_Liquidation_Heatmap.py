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

# --- SETTINGS MAP ---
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
    # We fetch exactly what is needed for the calculation + small buffer for initial pivots
    fetch_days = settings["days"] * 1.2 
    if fetch_days < 1: fetch_days = 2
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        # Slice to exact user request to keep it "Currently Plotted"
        cutoff = datetime.now() - timedelta(days=settings["days"])
        return df[df.index >= cutoff]
    except: return pd.DataFrame()

def generate_precise_heatmap(df, y_res=2000):
    """
    High-Precision Liquidation Engine.
    Calculates 100x, 50x, 25x liquidation levels from local pivots.
    """
    # 1. GRID SETUP
    p_min = df['Low'].min() * 0.97
    p_max = df['High'].max() * 1.03
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. MARKET DATA ARRAYS
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    volumes = df['Volume'].values
    
    # Volume Normalization (Intensity multiplier)
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else:
        vol_norm = np.zeros_like(volumes)
    vol_norm = 0.2 + (vol_norm * 0.8) # Floor intensity at 0.2
    
    # 3. LIQUIDATION LOGIC
    # Active Levels: {y_index: intensity}
    short_liqs = {} # Above Price
    long_liqs = {}  # Below Price
    
    # Leverage Tiers to simulate
    leverages = [100, 50, 25]
    
    # We need a small lookback window to define a "Pivot"
    window = 3 
    
    for t in range(window, n_cols):
        # --- A. DETECT PIVOTS (Entry Points) ---
        
        # Swing High (Shorts Entered)
        if highs[t-1] == max(highs[t-window:t+1]):
            entry = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                # Liq Price = Entry + (Entry / Leverage)
                liq_price = entry * (1 + (1/lev))
                if liq_price < p_max:
                    idx = np.searchsorted(y_bins, liq_price)
                    if idx < y_res:
                        # Add to active short liquidations
                        short_liqs[idx] = short_liqs.get(idx, 0) + (intensity * 0.5)

        # Swing Low (Longs Entered)
        if lows[t-1] == min(lows[t-window:t+1]):
            entry = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                # Liq Price = Entry - (Entry / Leverage)
                liq_price = entry * (1 - (1/lev))
                if liq_price > p_min:
                    idx = np.searchsorted(y_bins, liq_price)
                    if idx > 0:
                        long_liqs[idx] = long_liqs.get(idx, 0) + (intensity * 0.5)
        
        # --- B. WIPEOUT LOGIC (Liquidity Taken) ---
        current_h = highs[t]
        current_l = lows[t]
        
        # Remove Short Liqs if Price hits them
        h_idx = np.searchsorted(y_bins, current_h)
        short_liqs = {k:v for k,v in short_liqs.items() if k > h_idx}
        
        # Remove Long Liqs if Price hits them
        l_idx = np.searchsorted(y_bins, current_l)
        long_liqs = {k:v for k,v in long_liqs.items() if k < l_idx}
        
        # --- C. RENDER COLUMN ---
        # Draw Short Liqs (Resistance Clouds)
        for idx, val in short_liqs.items():
            # Spread heat vertically slightly for "Cloud" look
            matrix[max(0, idx-3):min(y_res, idx+4), t] += val
            short_liqs[idx] *= 0.98 # Decay heat over time
            
        # Draw Long Liqs (Support Clouds)
        for idx, val in long_liqs.items():
            matrix[max(0, idx-3):min(y_res, idx+4), t] += val
            long_liqs[idx] *= 0.98 # Decay heat over time

    # 4. SMOOTHING (The "Coinglass" Aesthetic)
    # Low Sigma on X (Time) keeps distinct start points
    # Medium Sigma on Y (Price) blends the leverage tiers
    heatmap = gaussian_filter(matrix, sigma=(6, 1))
    
    return heatmap, y_bins, df

# --- UI HEADER ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE DATA</div>
</div>
""", unsafe_allow_html=True)

# --- CONTROLS (Only 2 Inputs) ---
with st.container():
    c1, c2 = st.columns([1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "DOGE-USD"], index=0)
    with c2: mode = st.selectbox("HEATMAP VIEW", list(TIME_MODES.keys()), index=1) # Default 24H

# --- PLOTTING ---
df = get_market_data(ticker, mode)

if not df.empty and len(df) > 10:
    z, y, plot_df = generate_precise_heatmap(df)
    
    fig = go.Figure()

    # 1. HEATMAP (Synthwave Palette)
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth='best', # Essential for cloud look
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.1, '#1a0033'],        # Deep Shadow
            [0.2, '#240046'],        # Deep Purple
            [0.4, '#0070F3'],        # Electric Blue
            [0.6, '#FF0080'],        # Hot Pink
            [0.8, '#00F0FF'],        # Cyan
            [1.0, '#FFFFFF']         # White Hot
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. NEON CANDLESTICKS
    fig.add_trace(go.Candlestick(
        x=plot_df.index,
        open=plot_df['Open'], high=plot_df['High'],
        low=plot_df['Low'], close=plot_df['Close'],
        increasing_line_color='#00F0FF', # Cyan
        decreasing_line_color='#FF0080', # Pink
        increasing_fillcolor='rgba(0, 240, 255, 0.5)', # Glowing Body
        decreasing_fillcolor='rgba(255, 0, 128, 0.5)',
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
    
    # Footer
    curr = plot_df['Close'].iloc[-1]
    st.markdown(f"""
    <div style="margin-top:20px; font-family:'Space Grotesk'; color:#666; font-size:12px; display:flex; gap:30px;">
        <div>PRICE: <span style="color:#fff; font-size:16px;">${curr:,.2f}</span></div>
        <div>MODE: <span style="color:#00F0FF">{mode}</span></div>
        <div>DATA POINTS: <span style="color:#fff">{len(plot_df)}</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.error("Initializing Market Data... Please wait.")