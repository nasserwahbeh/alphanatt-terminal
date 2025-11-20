import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# --- THE FIX: TELL PYTHON TO LOOK "UPSTAIRS" FOR UTILS.PY ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(page_title="Liq Heatmap | AlphaNatt", page_icon="🔥", layout="wide")

# --- INJECT THEME ---
inject_custom_css()

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.markdown("### 🔥 HEATMAP SETTINGS")
    ticker = st.selectbox("Asset", ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"])
    timeframe = st.selectbox("Timeframe", ["1h", "4h", "1d"], index=2)
    lookback = st.slider("Lookback (Days)", 30, 365, 90)
    resolution = st.select_slider("Heatmap Resolution", options=["Low", "Medium", "High"], value="Medium")

# --- DATA ENGINE ---
@st.cache_data(ttl=3600)
def get_heatmap_data(ticker, period_days, interval):
    start_date = (datetime.now() - timedelta(days=period_days)).strftime('%Y-%m-%d')
    try:
        df = yf.download(ticker, start=start_date, interval=interval, progress=False)
        if df.empty: return pd.DataFrame()
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df
    except:
        return pd.DataFrame()

def calculate_heatmap_matrix(df, resolution_mode):
    y_bins = 100 if resolution_mode == "Low" else 200 if resolution_mode == "Medium" else 300
    price_min = df['Low'].min() * 0.95
    price_max = df['High'].max() * 1.05
    price_range = np.linspace(price_min, price_max, y_bins)
    
    matrix = np.zeros((len(price_range), len(df)))
    closes = df['Close'].values
    highs = df['High'].values
    lows = df['Low'].values
    volumes = df['Volume'].values
    
    vol_norm = (volumes - volumes.min()) / (volumes.max() - volumes.min()) if volumes.max() > volumes.min() else volumes * 0
    
    decay = 0.98 
    current_heat_column = np.zeros(len(price_range))
    
    for t in range(len(df)):
        current_heat_column *= decay
        p_low = lows[t]
        p_high = highs[t]
        idx_start = np.searchsorted(price_range, p_low)
        idx_end = np.searchsorted(price_range, p_high)
        intensity = 0.5 + (vol_norm[t] * 0.5)
        current_heat_column[idx_start:idx_end+1] += intensity
        matrix[:, t] = current_heat_column
        
    return matrix, price_range, df.index

# --- MAIN EXECUTION ---
st.markdown(f"""
<div class="header-container">
    <div>
        <div class="sub-title">DERIVATIVES ANALYTICS</div>
        <div class="main-title grad-palette-text">{ticker.split('-')[0]} HEATMAP</div>
    </div>
    <div class="live-pill"><div class="live-dot"></div> LIVE FEED</div>
</div>
""", unsafe_allow_html=True)

df = get_heatmap_data(ticker, lookback, timeframe)

if not df.empty:
    z_data, y_data, x_data = calculate_heatmap_matrix(df, resolution)
    
    fig = go.Figure()

    # Heatmap Layer
    fig.add_trace(go.Heatmap(
        z=z_data, x=x_data, y=y_data,
        colorscale=[
            [0.0, 'rgba(0,0,0,0)'], 
            [0.1, '#240046'], 
            [0.3, '#3C096C'], 
            [0.5, '#0070F3'], 
            [0.7, '#00F0FF'], 
            [0.9, '#70E000'], 
            [1.0, '#FFD60A']
        ],
        showscale=False, hoverinfo='skip'
    ))

    # Price Line
    fig.add_trace(go.Scatter(
        x=df.index, y=df['Close'], mode='lines',
        line=dict(color='white', width=1.5), name='Price'
    ))

    # Layout
    fig.update_layout(
        height=700, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=50, t=0, b=0),
        xaxis=dict(showgrid=False, zeroline=False, color='#444', tickfont=dict(family='Space Grotesk', size=10)),
        yaxis=dict(showgrid=True, gridcolor='#1a1a1a', gridwidth=1, zeroline=False, color='#444', tickfont=dict(family='Space Grotesk', size=10), side='right'),
        hovermode="x unified"
    )
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#333", font_family="Space Grotesk"))

    st.plotly_chart(fig, use_container_width=True)
    
    # Stats
    curr_price = df['Close'].iloc[-1]
    liq_intensity = z_data[:, -1].max()
    
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card"><div class="metric-label">Price</div><div class="metric-value grad-cyan-text">${curr_price:,.2f}</div></div>
        <div class="metric-card"><div class="metric-label">Intensity</div><div class="metric-value text-silver">{liq_intensity:.1f}</div></div>
        <div class="metric-card"><div class="metric-label">Data Points</div><div class="metric-value text-silver">{len(df)}</div></div>
    </div>
    """, unsafe_allow_html=True)

else:
    st.error("Loading data... or API error.")