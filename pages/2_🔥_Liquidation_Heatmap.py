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
    
    # FETCH BUFFER: We need history BEFORE the start date to generate clouds
    # that flow INTO the visible area. We fetch 3x the needed duration or min 5 days.
    fetch_days = max(5, settings["days"] * 3)
    
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        
        # TIMEZONE FIX: Remove timezone info to allow comparison with datetime.now()
        if df.index.tz is not None:
            df.index = df.index.tz_localize(None)
            
        return df
    except: return pd.DataFrame()

def generate_precise_heatmap(df, mode_key, y_res=1500):
    """
    Calculates Liquidation Density based on Pivot Points.
    Slices the final result to match the User's View.
    """
    # 1. SETUP FULL GRID (Based on Full Data)
    p_min = df['Low'].min() * 0.97
    p_max = df['High'].max() * 1.03
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. ARRAYS
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Normalize Volume
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    else:
        vol_norm = np.zeros_like(volumes)
    vol_norm = 0.3 + (vol_norm * 0.7)
    
    # 3. LIQUIDATION LOGIC
    active_shorts = {} # {y_idx: intensity}
    active_longs = {} 
    
    # Pivots: Look 2 bars back and 2 bars forward (Fractal)
    # We can't look forward in real-time, so we look at completed pivots (2 bars lag)
    window = 3
    
    leverages = [100, 50, 25, 10]

    for t in range(window, n_cols):
        # --- A. IDENTIFY PIVOTS ---
        curr_high = highs[t]
        curr_low = lows[t]
        
        # Swing High (Shorts Enter)
        if highs[t-1] == max(highs[t-window:t+1]):
            entry = highs[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                liq_price = entry * (1 + (1/lev))
                idx = np.searchsorted(y_bins, liq_price)
                if 0 <= idx < y_res:
                    active_shorts[idx] = active_shorts.get(idx, 0) + (intensity / lev * 20) # Weight by lev

        # Swing Low (Longs Enter)
        if lows[t-1] == min(lows[t-window:t+1]):
            entry = lows[t-1]
            intensity = vol_norm[t-1]
            for lev in leverages:
                liq_price = entry * (1 - (1/lev))
                idx = np.searchsorted(y_bins, liq_price)
                if 0 <= idx < y_res:
                    active_longs[idx] = active_longs.get(idx, 0) + (intensity / lev * 20)

        # --- B. WIPEOUT (Price hits Liq) ---
        h_idx = np.searchsorted(y_bins, curr_high)
        l_idx = np.searchsorted(y_bins, curr_low)
        
        # Shorts Rekt (Price went up)
        wipe_s = [k for k in active_shorts if k <= h_idx]
        for k in wipe_s: del active_shorts[k]
        
        # Longs Rekt (Price went down)
        wipe_l = [k for k in active_longs if k >= l_idx]
        for k in wipe_l: del active_longs[k]
        
        # --- C. DRAW ---
        for idx, val in active_shorts.items():
            matrix[max(0, idx-2):min(y_res, idx+3), t] += val
            active_shorts[idx] *= 0.99 # Decay
            
        for idx, val in active_longs.items():
            matrix[max(0, idx-2):min(y_res, idx+3), t] += val
            active_longs[idx] *= 0.99 # Decay

    # 4. SMOOTHING
    heatmap = gaussian_filter(matrix, sigma=(4, 1))
    
    # 5. SLICE TO USER VIEW (The Final Cut)
    # We did all that math, now we only show the requested timeframe
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    
    # Find the index in the DataFrame where the date is >= cutoff
    # This ensures the heatmap matrix and the price data line up perfectly
    mask = df.index >= cutoff_date
    
    if not any(mask): return heatmap, y_bins, df # Fallback if empty
    
    # Slice both
    final_df = df.loc[mask]
    # We need the integer indices for the matrix slicing
    start_idx = np.argmax(mask) # First True value
    final_heatmap = heatmap[:, start_idx:]
    
    return final_heatmap, y_bins, final_df

# --- UI HEADER ---
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE DATA</div>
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
    z, y, plot_df = generate_precise_heatmap(full_df, mode)
    
    fig = go.Figure()

    # 1. HEATMAP
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth='best',
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.05, '#1a0033'],        # Shadow
            [0.2, '#240046'],         # Deep Purple
            [0.4, '#0070F3'],         # Blue
            [0.6, '#FF0080'],         # Pink
            [0.8, '#00F0FF'],         # Cyan
            [1.0, '#FFFFFF']          # White
        ],
        showscale=False, hoverinfo='skip'
    ))

    # 2. NEON CANDLES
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
            side='right',
            title=dict(text="PRICE LEVELS", font=dict(family='Space Grotesk', size=10))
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
        <div>DATA: <span style="color:#fff">{len(plot_df)} candles</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing Market Data... If this persists, the API may be rate-limiting or the asset has no recent data.")