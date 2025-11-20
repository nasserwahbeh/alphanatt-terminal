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

# --- CUSTOM CSS ---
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

# --- HARDCODED SETTINGS MAP ---
# "User View" -> {Interval, Days Lookback}
TIME_MODES = {
    "12 Hours": {"interval": "5m",  "days": 0.5},
    "24 Hours": {"interval": "5m",  "days": 1},
    "48 Hours": {"interval": "15m", "days": 2},
    "3 Days":   {"interval": "15m", "days": 3},
    "1 Week":   {"interval": "30m", "days": 7},
    "2 Weeks":  {"interval": "60m", "days": 14}, # YF doesnt support 30m for >7d well, using 60m
    "1 Month":  {"interval": "60m", "days": 30}, # 2h not std on YF, using 1h
    "3 Months": {"interval": "1d",  "days": 90}, # 6h not std, using Daily
    "6 Months": {"interval": "1d",  "days": 180},
    "1 Year":   {"interval": "1d",  "days": 365},
}

# --- DATA ENGINE ---
@st.cache_data(ttl=900) # Cache 15 min
def get_market_data(ticker, mode_key):
    settings = TIME_MODES[mode_key]
    # Add buffer to lookback to find pivots *before* the view window
    fetch_days = settings["days"] * 1.5 
    if fetch_days < 1: fetch_days = 2 # Min fetch
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df
    except: return pd.DataFrame()

def generate_pivot_heatmap(df, mode_key, y_res=1200):
    """
    Generates Liquidity Clouds based on Market Structure Pivots (Wicks).
    Logic:
    1. Identify Swing Highs/Lows (Pivots).
    2. Extend 'Heat' forward from these price levels.
    3. If Price hits the level, Heat is removed (Liquidity Taken).
    """
    # 1. Setup Grid
    # Dynamic range padding
    p_min = df['Low'].min() * 0.98
    p_max = df['High'].max() * 1.02
    y_bins = np.linspace(p_min, p_max, y_res)
    
    # Matrix: Rows=Price, Cols=Time
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # Arrays for speed
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    volumes = df['Volume'].values
    
    # Volume Normalization (heavier wicks = brighter clouds)
    vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    vol_norm = 0.3 + (vol_norm * 0.7) # Base brightness 0.3
    
    # 2. Pivot Detection & Projection
    # We keep a list of active liquidity zones: {y_index: intensity}
    active_resistance = {} # Supply zones (Above price)
    active_support = {}    # Demand zones (Below price)
    
    # Swing Strength Lookback based on timeframe
    # Shorter TFs need tighter pivots, Longer TFs need major pivots
    swing_len = 3 
    
    for t in range(swing_len, n_cols):
        # --- A. IDENTIFY PIVOTS ---
        
        # Swing High (Fractal)
        # Check if t-swing_len was the highest point in the window
        window_highs = highs[t-swing_len : t+1]
        if len(window_highs) > 0 and highs[t-swing_len] == np.max(window_highs):
            # Found a local top at t-swing_len
            pivot_idx = t - swing_len
            price_lvl = highs[pivot_idx]
            # Map to grid
            y_idx = np.searchsorted(y_bins, price_lvl)
            
            if 0 <= y_idx < y_res:
                # Add to active resistance
                # Intensity depends on volume at that pivot
                active_resistance[y_idx] = vol_norm[pivot_idx]

        # Swing Low (Fractal)
        window_lows = lows[t-swing_len : t+1]
        if len(window_lows) > 0 and lows[t-swing_len] == np.min(window_lows):
            # Found a local bottom
            pivot_idx = t - swing_len
            price_lvl = lows[pivot_idx]
            y_idx = np.searchsorted(y_bins, price_lvl)
            
            if 0 <= y_idx < y_res:
                active_support[y_idx] = vol_norm[pivot_idx]
        
        # --- B. CHECK FOR LIQUIDITY SWEEPS ---
        # If current High breaks a Resistance level -> Wipe it
        curr_h_idx = np.searchsorted(y_bins, highs[t])
        curr_l_idx = np.searchsorted(y_bins, lows[t])
        
        # Wipe Resistance (Shorts Rect) if Price > Level
        # We use a small buffer so we don't wipe it instantly on the touch, but on the breach
        wiped_res = [k for k in active_resistance if k <= curr_h_idx]
        for k in wiped_res: 
            del active_resistance[k]
            
        # Wipe Support (Longs Rect) if Price < Level
        wiped_sup = [k for k in active_support if k >= curr_l_idx]
        for k in wiped_sup: 
            del active_support[k]
            
        # --- C. PAINT THE MATRIX ---
        # Draw the active levels into the current time column
        # We draw a small Gaussian vertical spread for each level (thickness)
        
        # Resistance
        for y_idx, intensity in active_resistance.items():
            # Draw a band +/- 2 pixels high
            y_start = max(0, y_idx - 2)
            y_end = min(y_res, y_idx + 3)
            matrix[y_start:y_end, t] += intensity

        # Support
        for y_idx, intensity in active_support.items():
            y_start = max(0, y_idx - 2)
            y_end = min(y_res, y_idx + 3)
            matrix[y_start:y_end, t] += intensity

    # 3. APPLY CLOUD SMOOTHING
    # Sigma(Y, X): Blur Y to merge close levels, Blur X to look like gas
    cloud_matrix = gaussian_filter(matrix, sigma=(4, 2))
    
    # 4. SLICE TO USER VIEW
    # We fetched extra data for pivots, now clip to the requested view
    user_days = TIME_MODES[mode_key]["days"]
    
    # Find index where date matches "now - days"
    # This is approximate, we just take the tail percentage
    pct_keep = user_days / (user_days * 1.5) # roughly
    keep_len = int(n_cols * 0.66) # Keep last 2/3rds
    
    return cloud_matrix[:, -keep_len:], y_bins, df.index[-keep_len:], df.iloc[-keep_len:]

# --- UI ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES CLOUD</div><div class="main-title grad-palette-text">MARKET STRUCTURE</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

# --- CONTROLS (Just 2 Inputs) ---
with st.container():
    c1, c2 = st.columns([1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "DOGE-USD"], index=0)
    with c2: mode = st.selectbox("HEATMAP DURATION", list(TIME_MODES.keys()), index=1)

# --- PLOTTING ---
full_df = get_market_data(ticker, mode)

if not full_df.empty and len(full_df) > 50:
    z, y, x, plot_df = generate_pivot_heatmap(full_df, mode)
    
    fig = go.Figure()

    # 1. THE LIQUIDITY CLOUDS (Coinglass Palette)
    fig.add_trace(go.Heatmap(
        z=z, x=x, y=y,
        zsmooth='best', 
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.1, '#1a0033'],        # Faint Purple
            [0.3, '#240046'],        # Deep Purple
            [0.5, '#0070F3'],        # Blue
            [0.7, '#FF0080'],        # Pink
            [0.9, '#00F0FF'],        # Cyan
            [1.0, '#FFFFFF']         # White (Cluster)
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. NEON CANDLESTICKS
    fig.add_trace(go.Candlestick(
        x=plot_df.index,
        open=plot_df['Open'], high=plot_df['High'],
        low=plot_df['Low'], close=plot_df['Close'],
        increasing_line_color='#00F0FF', # Cyan Up
        decreasing_line_color='#FF0080', # Pink Down
        increasing_fillcolor='rgba(0, 240, 255, 0.3)',
        decreasing_fillcolor='rgba(255, 0, 128, 0.3)',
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
        xaxis_rangeslider_visible=False, # Hide the bottom slider
        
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
        <div class="metric-card"><div class="metric-label">Current Price</div><div class="metric-value grad-cyan-text">${curr:,.2f}</div></div>
        <div class="metric-card"><div class="metric-label">Range High</div><div class="metric-value text-silver">${plot_df['High'].max():,.2f}</div></div>
        <div class="metric-card"><div class="metric-label">Range Low</div><div class="metric-value text-silver">${plot_df['Low'].min():,.2f}</div></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.error("Initializing Data... Try a different timeframe if this persists.")