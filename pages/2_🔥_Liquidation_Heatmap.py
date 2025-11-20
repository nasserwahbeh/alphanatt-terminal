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
    /* Hide Sidebar completely if possible to focus on main UI */
    [data-testid="stSidebar"] { display: none; }
    
    /* Control Bar Styling */
    .control-row {
        background: #0a0a0a;
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #222;
        margin-bottom: 20px;
    }
    
    /* Fix Selectbox styling to match dark theme */
    .stSelectbox > div > div {
        background-color: #000;
        color: #fff;
        border: 1px solid #333;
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

def generate_liquid_heatmap(df, resolution=1000):
    """
    Generates a high-res Gaussian smoothed heatmap.
    """
    # 1. Setup High-Res Grid
    # We use more bins for a smoother look
    price_min = df['Low'].min() * 0.98
    price_max = df['High'].max() * 1.02
    price_bins = np.linspace(price_min, price_max, resolution)
    
    # 2. Create Density Matrix
    n_cols = len(df)
    matrix = np.zeros((resolution, n_cols))
    
    # Pre-calc arrays
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    # Normalize Volume (0.1 to 1.0) for intensity
    vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min())
    vol_norm = 0.2 + (vol_norm * 0.8) 

    # 3. Fill Matrix (Vectorized approximate)
    # We map every candle's High/Low range to the grid
    for t in range(n_cols):
        # Find indices in the grid
        idx_low = np.searchsorted(price_bins, lows[t])
        idx_high = np.searchsorted(price_bins, highs[t])
        
        # Fill the column for this price range
        # We add "Heat" based on volume
        matrix[idx_low:idx_high+1, t] += vol_norm[t]

    # 4. The "Ultramodern" Trick: Gaussian Smoothing
    # This turns blocks into clouds.
    # Sigma (2, 1) means blur heavily on Price axis (0), slightly on Time axis (1)
    smoothed_matrix = gaussian_filter(matrix, sigma=(8, 0.5))
    
    # 5. Decay Function (Liquidity fades over time)
    # We multiply by a horizontal gradient so recent data is brighter?
    # Actually, simple decay is better for realism.
    decay_array = np.linspace(0.7, 1.0, n_cols) # Older data is 70% brightness
    smoothed_matrix = smoothed_matrix * decay_array
    
    return smoothed_matrix, price_bins, df.index

# --- UI LAYOUT ---

# Header
st.markdown(f"""
<div class="header-container">
    <div><div class="sub-title">DERIVATIVES ANALYTICS</div><div class="main-title grad-palette-text">LIQUIDATION HEATMAP</div></div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

# On-Page Controls (The Fix for Sidebar)
with st.container():
    st.markdown('<div class="control-row">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([2, 1, 1, 2])
    with c1:
        ticker = st.selectbox("Asset", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"], index=0)
    with c2:
        timeframe = st.selectbox("Timeframe", ["1h", "4h", "1d"], index=0)
    with c3:
        days = st.number_input("Lookback Days", min_value=7, max_value=365, value=30)
    with c4:
        # Just visual padding or an extra metric
        pass
    st.markdown('</div>', unsafe_allow_html=True)

# --- PLOTTING ---
df = get_data(ticker, days, timeframe)

if not df.empty:
    # Calc
    z, y, x = generate_liquid_heatmap(df, resolution=800) # 800 bins is high res
    
    fig = go.Figure()

    # 1. HEATMAP LAYER (The Palette)
    fig.add_trace(go.Heatmap(
        z=z, x=x, y=y,
        colorscale=[
            [0.0, 'rgb(0,0,0)'],           # Void
            [0.1, '#240046'],              # Deep Purple
            [0.3, '#7B2CBF'],              # Violet
            [0.5, '#0070F3'],              # Electric Blue
            [0.7, '#00F0FF'],              # Cyan
            [0.9, '#FF0080'],              # Hot Pink
            [1.0, '#FFFFFF']               # Core White
        ],
        showscale=False,
        hoverinfo='skip'
    ))

    # 2. PRICE LINE (Floating above)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['Close'],
        mode='lines',
        line=dict(color='rgba(255,255,255,0.8)', width=1.5),
        name='Price'
    ))

    # 3. LAYOUT
    fig.update_layout(
        height=700,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=10, b=20),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            showgrid=False, zeroline=False,
            color='#444',
            tickfont=dict(family='Space Grotesk', size=10)
        ),
        yaxis=dict(
            showgrid=True, gridcolor='#1a1a1a', gridwidth=1, # Subtle horizontal guides
            zeroline=False,
            color='#444',
            tickfont=dict(family='Space Grotesk', size=10),
            side='right'
        )
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Stats Footer
    curr = df['Close'].iloc[-1]
    c1, c2, c3 = st.columns(3)
    c1.metric("Current Price", f"${curr:,.2f}")
    c2.metric("Range High", f"${df['High'].max():,.2f}")
    c3.metric("Range Low", f"${df['Low'].min():,.2f}")

else:
    st.error("No data found. Try different settings.")