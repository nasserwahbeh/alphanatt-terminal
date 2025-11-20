import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
from scipy.ndimage import gaussian_filter
import sys
import os

# Fix path for Utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- CONFIG ---
st.set_page_config(page_title="Liq Heatmap | AlphaNatt", page_icon="🔥", layout="wide", initial_sidebar_state="collapsed")
inject_custom_css()

# --- CUSTOM CSS FOR CONTROLS ---
st.markdown("""
<style>
    /* CONTROL DECK STYLING */
    .control-deck {
        background: rgba(20, 20, 20, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 30px;
        backdrop-filter: blur(10px);
    }
    
    /* Styled Selectboxes */
    div[data-baseweb="select"] > div {
        background-color: #000 !important;
        border-color: #333 !important;
        color: #fff !important;
        border-radius: 8px !important;
    }
</style>
""", unsafe_allow_html=True)

# --- MATH ENGINE ---
@st.cache_data(ttl=3600)
def get_data(ticker, days, interval):
    start = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    try:
        df = yf.download(ticker, start=start, interval=interval, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df
    except: return pd.DataFrame()

def generate_liquid_heatmap(df, resolution=1200): # INCREASED RES
    # 1. High-Res Grid
    price_min = df['Low'].min() * 0.95
    price_max = df['High'].max() * 1.05
    price_bins = np.linspace(price_min, price_max, resolution)
    
    # 2. Density Matrix
    n_cols = len(df)
    matrix = np.zeros((resolution, n_cols))
    
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Volume Intensity
    vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    vol_norm = 0.3 + (vol_norm * 0.7) 

    # 3. Vectorized Mapping
    for t in range(n_cols):
        idx_low = np.searchsorted(price_bins, lows[t])
        idx_high = np.searchsorted(price_bins, highs[t])
        # Fill range
        matrix[idx_low:idx_high+1, t] += vol_norm[t]

    # 4. GAUSSIAN BLUR (The Cloud Effect)
    # Sigma (Y, X) -> Blur heavily on Price (Y), blend slightly on Time (X)
    smoothed_matrix = gaussian_filter(matrix, sigma=(10, 0.8))
    
    # 5. Time Decay (Old liquidity fades)
    decay = np.linspace(0.6, 1.0, n_cols)
    smoothed_matrix = smoothed_matrix * decay
    
    return smoothed_matrix, price_bins, df.index

# --- UI HEADER ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

# --- CONTROL DECK (ON PAGE, NOT SIDEBAR) ---
with st.container():
    st.markdown('<div class="control-deck">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([2, 1, 1, 2])
    
    with c1:
        ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD", "DOGE-USD"], index=0)
    with c2:
        timeframe = st.selectbox("TIMEFRAME", ["1h", "4h", "1d"], index=0)
    with c3:
        days = st.number_input("LOOKBACK (DAYS)", min_value=7, max_value=365, value=60)
    with c4:
        st.markdown(f"""
        <div style="text-align: right; padding-top: 25px; font-family: 'Space Grotesk'; color: #666;">
            RESOLUTION: <span style="color: #00F0FF">ULTRA</span>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown('</div>', unsafe_allow_html=True)

# --- PLOTTING ---
df = get_data(ticker, days, timeframe)

if not df.empty:
    z, y, x = generate_liquid_heatmap(df, resolution=1200)
    
    fig = go.Figure()

    # 1. THE LIQUID HEATMAP
    # zsmooth='best' is the key to removing blockiness
    fig.add_trace(go.Heatmap(
        z=z, x=x, y=y,
        zsmooth='best',  # <--- THIS MAKES IT LOOK LIKE A CLOUD
        colorscale=[
            [0.0, 'black'],              # Void
            [0.2, '#240046'],            # Deep Purple (Low Liq)
            [0.4, '#7B2CBF'],            # Violet
            [0.6, '#0070F3'],            # Electric Blue
            [0.8, '#00F0FF'],            # Cyan
            [1.0, '#FFFFFF']             # White Hot (High Liq)
        ],
        showscale=False,
        hoverinfo='skip'
    ))

    # 2. PRICE LINE (Floating)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['Close'],
        mode='lines',
        line=dict(color='rgba(255,255,255,0.9)', width=1.5),
        name='Price'
    ))

    # 3. LAYOUT
    fig.update_layout(
        height=750,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=10, b=20),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            showgrid=False, zeroline=False, color='#444',
            tickfont=dict(family='Space Grotesk', size=10)
        ),
        yaxis=dict(
            showgrid=True, gridcolor='#111', gridwidth=1, # Subtle grid
            zeroline=False, color='#444',
            tickfont=dict(family='Space Grotesk', size=10),
            side='right'
        )
    )
    
    # Tooltip
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Footer Stats
    curr = df['Close'].iloc[-1]
    st.markdown(f"""
    <div style="display: flex; gap: 20px; font-family: 'Space Grotesk'; font-size: 14px; color: #666;">
        <div>PRICE: <span style="color: #fff">${curr:,.2f}</span></div>
        <div>HIGH: <span style="color: #fff">${df['High'].max():,.2f}</span></div>
        <div>LOW: <span style="color: #fff">${df['Low'].min():,.2f}</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.error("No data found. Try different settings.")