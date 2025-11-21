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
# ... imports ...

# --- CONFIG: Change to EXPANDED ---
st.set_page_config(
    page_title="Liq Heatmap | AlphaNatt", 
    page_icon="🔥", 
    layout="wide", 
    initial_sidebar_state="expanded" # <--- CHANGED FROM COLLAPSED
)
inject_custom_css()

# --- CSS OVERRIDES ---
st.markdown("""
<style>
    /* REMOVED THE LINE THAT HID THE SIDEBAR */
    
    .control-deck {
        background: rgba(5, 5, 5, 0.9); border-bottom: 1px solid #222;
        padding: 15px; margin-bottom: 0px;
    }
    div[data-baseweb="select"] > div {
        background-color: #111 !important; border-color: #333 !important; color: #fff !important;
    }
</style>
""", unsafe_allow_html=True)

# ... rest of the script ...

# --- SETTINGS (Pivot Lookback Windows) ---
TIME_MODES = {
    "12 Hours": {"interval": "5m",  "days": 0.5, "window": 6},
    "24 Hours": {"interval": "5m",  "days": 1,   "window": 12},
    "48 Hours": {"interval": "15m", "days": 2,   "window": 8},
    "3 Days":   {"interval": "15m", "days": 3,   "window": 12},
    "1 Week":   {"interval": "30m", "days": 7,   "window": 8},
    "2 Weeks":  {"interval": "60m", "days": 14,  "window": 10},
    "1 Month":  {"interval": "60m", "days": 30,  "window": 12},
    "3 Months": {"interval": "1d",  "days": 90,  "window": 5},
    "6 Months": {"interval": "1d",  "days": 180, "window": 8},
    "1 Year":   {"interval": "1d",  "days": 365, "window": 10},
}

# --- DATA ENGINE ---
@st.cache_data(ttl=300)
def get_market_data(ticker, mode_key):
    settings = TIME_MODES[mode_key]
    # Fetch 3x buffer to allow accumulation before the view starts
    fetch_days = max(2, settings["days"] * 3) 
    start = (datetime.now() - timedelta(days=fetch_days)).strftime('%Y-%m-%d')
    
    try:
        df = yf.download(ticker, start=start, interval=settings["interval"], progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        if df.index.tz is not None: df.index = df.index.tz_localize(None)
        return df
    except: return pd.DataFrame()

def generate_growth_heatmap(df, mode_key, y_res=700):
    """
    Mk. XII Engine: Loop-Based Accumulation Clouds.
    Logic: Liquidity grows over time as new pivots add to existing levels.
    """
    # 1. GRID SETUP
    p_min = df['Low'].min() * 0.95
    p_max = df['High'].max() * 1.05
    y_bins = np.linspace(p_min, p_max, y_res)
    n_cols = len(df)
    matrix = np.zeros((y_res, n_cols))
    
    # 2. DATA & NORMALIZATION
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    vol_norm = np.zeros_like(volumes)
    if volumes.max() > volumes.min():
        vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    vol_norm = 0.2 + (vol_norm * 0.8) # Base intensity multiplier
    
    # 3. STATE TRACKING (The "Snowball" buckets)
    # Format: { bin_index : accumulated_intensity }
    active_shorts = {} 
    active_longs = {} 
    
    leverages = [100, 50, 25, 10]
    window = TIME_MODES[mode_key]["window"]
    
    # --- THE MAIN LOOP (Iterate through time) ---
    for t in range(window, n_cols):
        curr_h = highs[t]
        curr_l = lows[t]
        
        # --- A. CHECK FOR NEW PIVOTS (Grow liquidity) ---
        # Swing High -> Add to Short Liquidity
        if highs[t-1] == max(highs[t-window:t+1]):
            base = highs[t-1]
            added_heat = vol_norm[t-1] * 0.3 # How much heat this pivot adds
            for lev in leverages:
                lvl = base * (1 + 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    # ACCUMULATE: Add to existing heat, cap at a reasonable max (e.g., 5.0) before norm
                    current_heat = active_shorts.get(idx, 0)
                    active_shorts[idx] = min(5.0, current_heat + added_heat)

        # Swing Low -> Add to Long Liquidity
        if lows[t-1] == min(lows[t-window:t+1]):
            base = lows[t-1]
            added_heat = vol_norm[t-1] * 0.3
            for lev in leverages:
                lvl = base * (1 - 1/lev)
                idx = np.searchsorted(y_bins, lvl)
                if 0 <= idx < y_res:
                    current_heat = active_longs.get(idx, 0)
                    active_longs[idx] = min(5.0, current_heat + added_heat)
                    
        # --- B. CHECK FOR WIPEOUTS (Instant removal) ---
        h_idx = np.searchsorted(y_bins, curr_h)
        l_idx = np.searchsorted(y_bins, curr_l)
        
        # Filter out anything touched by price this candle
        active_shorts = {k:v for k,v in active_shorts.items() if k > h_idx}
        active_longs = {k:v for k,v in active_longs.items() if k < l_idx}
        
        # --- C. RENDER CURRENT STATE (Paint the blocks) ---
        # Paint a 3-bin tall block for visibility, creating "clouds" when close
        for idx, intensity in active_shorts.items():
            # We use the raw accumulated intensity here
            matrix[max(0, idx-1):min(y_res, idx+2), t] = intensity
            
        for idx, intensity in active_longs.items():
            matrix[max(0, idx-1):min(y_res, idx+2), t] = intensity

    # 4. SLICE & NORMALIZE
    view_days = TIME_MODES[mode_key]["days"]
    cutoff_date = datetime.now() - timedelta(days=view_days)
    mask = df.index >= cutoff_date
    
    if not any(mask): return matrix, y_bins, df
    
    start_idx = np.argmax(mask)
    final_matrix = matrix[:, start_idx:]
    final_df = df.loc[mask]
    
    # Normalize the accumulated heat to 0-1 range for plotting
    v_max = np.percentile(final_matrix, 99.5) # Use percentile to ignore extreme outliers
    if v_max > 0:
        final_matrix = np.clip(final_matrix / v_max, 0, 1)
    
    return final_matrix, y_bins, final_df


# --- UI HEADER (FIXED) ---
# Use plot_df (the visible data) to get the date, not 'df'
#last_update = plot_df.index[-1].strftime('%Y-%m-%d %H:%M')

st.markdown(f"""
<div class="header-container">
    <div>
        <div class="sub-title">DERIVATIVES ANALYTICS</div>
        <div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div>
    </div>
    <div style="text-align:right;">
        <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
        <div style="font-family:'Space Grotesk'; font-size:10px; color:#444; margin-top:5px;">UPDATED: {last_update}</div>
    </div>
</div>
""", unsafe_allow_html=True)

with st.container():
    c1, c2 = st.columns([1, 1])
    with c1: ticker = st.selectbox("ASSET", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "DOGE-USD"], index=0)
    with c2: mode = st.selectbox("HEATMAP VIEW", list(TIME_MODES.keys()), index=1)

# --- PLOT ---
full_df = get_market_data(ticker, mode)

if not full_df.empty and len(full_df) > 50:
    z, y, plot_df = generate_growth_heatmap(full_df, mode)
    
    fig = go.Figure()

    # 1. GROWTH HEATMAP (Hard Pixels)
    fig.add_trace(go.Heatmap(
        z=z, x=plot_df.index, y=y,
        zsmooth=False, # Hard pixels for blocky cloud look
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'],   # Void
            [0.1, '#1a0033'],        # Dark Purple (Low Accumulation)
            [0.3, '#3C096C'],        # Purple
            [0.5, '#0070F3'],        # Blue (Medium Accumulation)
            [0.7, '#00F0FF'],        # Cyan
            [0.9, '#FF0080'],        # Hot Pink (High Accumulation)
            [1.0, '#FFFFFF']         # White (Extreme Cluster)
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
        <div>LOGIC: <span style="color:#fff">ACCUMULATION LOOP</span></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.warning("Initializing Data Stream... (Needs sufficient history to build clouds)")