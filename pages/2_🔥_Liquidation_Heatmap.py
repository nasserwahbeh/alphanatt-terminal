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

# --- CUSTOM CSS FOR CONTROLS ---
st.markdown("""
<style>
    [data-testid="stSidebar"] { display: none; }
    
    .control-deck {
        background: rgba(10, 10, 10, 0.8);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 20px;
    }
    /* Override Selectbox */
    div[data-baseweb="select"] > div {
        background-color: #000 !important;
        border-color: #333 !important;
        color: #fff !important;
    }
</style>
""", unsafe_allow_html=True)

# --- ALPHA ENGINE: ESTIMATED LEVERAGE LIQUIDATION ---
@st.cache_data(ttl=3600)
def get_market_data(ticker, days, interval):
    start = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    try:
        df = yf.download(ticker, start=start, interval=interval, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df
    except: return pd.DataFrame()

def generate_liquidation_matrix(df, y_res=1200):
    """
    Simulates Coinglass Model 2 by projecting leverage liquidation levels
    from Swing Highs/Lows and keeping them active until price hits them.
    """
    # 1. SETUP PRICE GRID
    # We need a very fine grid to show distinct price levels
    p_min = df['Low'].min() * 0.95
    p_max = df['High'].max() * 1.05
    y_bins = np.linspace(p_min, p_max, y_res)
    
    # The Matrix: Rows=Price, Cols=Time
    matrix = np.zeros((y_res, len(df)))
    
    # 2. DETECT SWING POINTS (Local Highs/Lows)
    # We look for fractal points where degens enter positions
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    volumes = df['Volume'].values
    
    # Normalize volume to weight the intensity (Heavy volume = More degens)
    vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    
    # Leverage Tiers to Simulate
    leverages = [100, 50, 25, 10] 
    
    # Active Liquidation Clusters: {price_index: intensity}
    active_short_liqs = {} # Liquidity ABOVE price (Shorts get wrekt up here)
    active_long_liqs = {}  # Liquidity BELOW price (Longs get wrekt down here)
    
    # 3. TIME STEP SIMULATION
    for t in range(2, len(df)):
        current_close = closes[t]
        current_high = highs[t]
        current_low = lows[t]
        
        # --- A. DETECT NEW POSITIONS (Swing High/Low logic) ---
        # If we just made a local high/low, assume people entered there
        
        # Potential Short Entries (at Swing High)
        if highs[t-1] > highs[t-2] and highs[t-1] > highs[t]: 
            entry_price = highs[t-1]
            vol_factor = vol_norm[t-1]
            for lev in leverages:
                # Short Liq Price = Entry * (1 + 1/Lev)
                liq_price = entry_price * (1 + (1/lev))
                if liq_price < p_max:
                    idx = np.searchsorted(y_bins, liq_price)
                    if idx < y_res:
                        # Add to active clusters
                        active_short_liqs[idx] = active_short_liqs.get(idx, 0) + (vol_factor * lev * 0.5)

        # Potential Long Entries (at Swing Low)
        if lows[t-1] < lows[t-2] and lows[t-1] < lows[t]:
            entry_price = lows[t-1]
            vol_factor = vol_norm[t-1]
            for lev in leverages:
                # Long Liq Price = Entry * (1 - 1/Lev)
                liq_price = entry_price * (1 - (1/lev))
                if liq_price > p_min:
                    idx = np.searchsorted(y_bins, liq_price)
                    if idx > 0:
                        active_long_liqs[idx] = active_long_liqs.get(idx, 0) + (vol_factor * lev * 0.5)

        # --- B. WIPE LIQUIDITY (The "Stop Run") ---
        # If price hits a level, those positions are dead. Remove them.
        
        # Wipe Shorts: If High > Liq Level
        current_high_idx = np.searchsorted(y_bins, current_high)
        keys_to_remove = [k for k in active_short_liqs if k <= current_high_idx]
        for k in keys_to_remove: del active_short_liqs[k]
        
        # Wipe Longs: If Low < Liq Level
        current_low_idx = np.searchsorted(y_bins, current_low)
        keys_to_remove = [k for k in active_long_liqs if k >= current_low_idx]
        for k in keys_to_remove: del active_long_liqs[k]
        
        # --- C. RENDER HEATMAP COLUMN ---
        # Decay existing heat slightly (Positions close over time)
        # Map active clusters to the matrix column
        
        # Render Shorts (Yellow/Red)
        for idx, intensity in active_short_liqs.items():
            matrix[idx, t] += intensity
            active_short_liqs[idx] *= 0.99 # Decay
            
        # Render Longs (Yellow/Red)
        for idx, intensity in active_long_liqs.items():
            matrix[idx, t] += intensity
            active_long_liqs[idx] *= 0.99 # Decay

    # Clip extremes for better visual contrast
    v_max = np.percentile(matrix, 99)
    matrix = np.clip(matrix, 0, v_max)
    
    return matrix, y_bins, df.index

# --- UI ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION MAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

# Control Deck
with st.container():
    st.markdown('<div class="control-deck">', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"], index=0)
    with c2:
        timeframe = st.selectbox("TIMEFRAME", ["1h", "4h", "1d"], index=0)
    with c3:
        days = st.number_input("LOOKBACK", 30, 365, 90)
    st.markdown('</div>', unsafe_allow_html=True)

# --- PLOTTING ---
df = get_market_data(ticker, days, timeframe)

if not df.empty:
    z, y, x = generate_liquidation_matrix(df)
    
    fig = go.Figure()

    # 1. HEATMAP (The "Coinglass" Style)
    fig.add_trace(go.Heatmap(
        z=z, x=x, y=y,
        # Custom Colorscale: Transparent -> Purple -> Blue -> Cyan -> Yellow
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],
            [0.05, '#240046'],   # Deep Purple (Low Risk)
            [0.2, '#3C096C'],
            [0.4, '#0070F3'],    # Blue (Medium Risk)
            [0.6, '#00F0FF'],    # Cyan (High Risk)
            [0.8, '#FFD60A'],    # Yellow
            [1.0, '#FFFFFF']     # White (Imminent Liq)
        ],
        zsmooth='best', # SMOOTH RENDER
        showscale=False,
        hoverinfo='skip'
    ))

    # 2. PRICE LINE (High Contrast White)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['Close'],
        mode='lines',
        line=dict(color='#FFFFFF', width=2),
        name='Price',
        hoverinfo='y'
    ))

    # 3. LAYOUT
    fig.update_layout(
        height=800,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=20),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            showgrid=False, zeroline=False, color='#444',
            tickfont=dict(family='Space Grotesk', size=10)
        ),
        yaxis=dict(
            showgrid=True, gridcolor='#111', gridwidth=1,
            zeroline=False, color='#444',
            tickfont=dict(family='Space Grotesk', size=10),
            side='right',
            title="Price Levels"
        )
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)

    # Stats
    curr = df['Close'].iloc[-1]
    st.markdown(f"""
    <div style="display:flex; gap:30px; margin-top:10px; font-family:'Space Grotesk'; color:#666; font-size:12px;">
        <div>CURRENT PRICE: <span style="color:#fff; font-size:16px;">${curr:,.2f}</span></div>
        <div>DATA POINTS: <span style="color:#fff; font-size:16px;">{len(df)}</span></div>
        <div>MODEL: <span style="color:#00F0FF">LEVERAGE DELTA v2</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.error("Waiting for data...")