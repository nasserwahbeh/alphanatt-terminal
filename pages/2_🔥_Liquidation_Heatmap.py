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

# --- DATA ENGINE ---
@st.cache_data(ttl=3600)
def get_market_data(ticker, days, interval):
    start = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    try:
        df = yf.download(ticker, start=start, interval=interval, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df
    except: return pd.DataFrame()

def generate_vapor_heatmap(df, y_res=1500):
    """
    Generates a true 'Cloud' heatmap using Gaussian Kernel Density Estimation.
    """
    # 1. SETUP HIGH-RES GRID
    p_min = df['Low'].min() * 0.90
    p_max = df['High'].max() * 1.10
    y_bins = np.linspace(p_min, p_max, y_res)
    
    # 2. INITIALIZE MATRIX
    matrix = np.zeros((y_res, len(df)))
    
    # 3. POPULATE LIQUIDATION ZONES
    # Instead of drawing lines, we add "Heat" to areas where volume & volatility clustered
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    volumes = df['Volume'].values
    
    # Normalize Volume
    vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    
    # Leverage Magnets (50x, 25x, 10x distances from pivots)
    leverages = [0.02, 0.04, 0.10] # 50x, 25x, 10x
    
    for t in range(2, len(df)):
        # Pivot High (Shorts enter)
        if highs[t-1] > highs[t-2] and highs[t-1] > highs[t]:
            base = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                liq_price = base * (1 + lev)
                idx = np.searchsorted(y_bins, liq_price)
                if 0 <= idx < y_res:
                    # Add heat that persists forward
                    # Fade factor ensures it doesn't look like a solid block
                    matrix[idx-5:idx+5, t:] += intensity * 0.5 

        # Pivot Low (Longs enter)
        if lows[t-1] < lows[t-2] and lows[t-1] < lows[t]:
            base = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                liq_price = base * (1 - lev)
                idx = np.searchsorted(y_bins, liq_price)
                if 0 <= idx < y_res:
                    matrix[idx-5:idx+5, t:] += intensity * 0.5

    # 4. THE CLOUD ALGORITHM (Gaussian Blur)
    # This melts the lines into a fog
    # Sigma=(Y_blur, X_blur) -> High Y blur makes vertical clouds, X blur blends time
    cloud_matrix = gaussian_filter(matrix, sigma=(15, 2)) 
    
    # 5. WIPE LOGIC (Price wipes liquidity)
    # If price touches a cloud, it dissipates
    for t in range(len(df)):
        p_close = closes[t]
        p_idx = np.searchsorted(y_bins, p_close)
        # Wipe an area around price for all future time steps
        cloud_matrix[p_idx-20:p_idx+20, t:] *= 0.95
        
    return cloud_matrix, y_bins, df.index

# --- UI ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES CLOUD</div><div class="main-title grad-palette-text">LIQUIDATION ZONES</div></div>
    <div class="live-pill"><div class="live-dot"></div> SIGNAL ACTIVE</div>
</div>
""", unsafe_allow_html=True)

with st.container():
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD"], index=0)
    with c2: timeframe = st.selectbox("TIMEFRAME", ["1h", "4h", "1d"], index=0)
    with c3: days = st.number_input("LOOKBACK", 30, 365, 60)

# --- PLOTTING ---
df = get_market_data(ticker, days, timeframe)

if not df.empty:
    z, y, x = generate_vapor_heatmap(df)
    
    fig = go.Figure()

    # 1. THE CLOUD LAYER (Your Palette)
    fig.add_trace(go.Heatmap(
        z=z, x=x, y=y,
        zsmooth='best', # BICUBIC SMOOTHING
        colorscale=[
            [0.0, 'black'],         # Void
            [0.1, '#240046'],       # Deep Purple (Low Heat)
            [0.3, '#7928CA'],       # Purple (Mid Low)
            [0.5, '#0070F3'],       # Blue (Medium)
            [0.7, '#FF0080'],       # Hot Pink (High)
            [0.9, '#00F0FF'],       # Cyan (Extreme)
            [1.0, '#FFFFFF']        # White (Explosive)
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. PRICE LINE (Bright Cyan Core)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['Close'],
        mode='lines',
        line=dict(color='#00F0FF', width=2),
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
        xaxis=dict(showgrid=False, zeroline=False, color='#444', tickfont=dict(family='Space Grotesk', size=10)),
        yaxis=dict(showgrid=True, gridcolor='#1a1a1a', gridwidth=1, zeroline=False, color='#444', tickfont=dict(family='Space Grotesk', size=10), side='right')
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Metrics
    curr = df['Close'].iloc[-1]
    st.markdown(f"""
    <div class="metric-container" style="margin-top:20px;">
        <div class="metric-card"><div class="metric-label">Price</div><div class="metric-value grad-cyan-text">${curr:,.2f}</div></div>
        <div class="metric-card"><div class="metric-label">Liquidity Depth</div><div class="metric-value text-silver">HIGH</div></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.error("Data Error.")