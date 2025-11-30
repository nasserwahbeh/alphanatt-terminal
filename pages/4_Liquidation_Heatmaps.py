"""
Liquidation Heatmap Dashboard - CoinGlass Style
Uses CCXT with automatic exchange fallback (Binance -> BinanceUS -> Kraken -> Coinbase)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os
from datetime import datetime, timezone

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css
from liquidation_heatmap import calculate_liquidation_heatmap, TIMEFRAMES, SYMBOLS

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Liquidation Heatmaps | AlphaNatt",
    page_icon=" ",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- MINIMAL CSS ---
st.markdown("""
<style>
    .metric-card {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px 20px;
        text-align: center;
    }
    .metric-card.long { border-left: 3px solid #ec4899; }
    .metric-card.current {
        border: 1px solid rgba(34, 211, 238, 0.4);
        background: rgba(34, 211, 238, 0.05);
    }
    .metric-card.short { border-left: 3px solid #22d3ee; }
    .metric-label {
        font-size: 10px;
        font-weight: 700;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-bottom: 4px;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: 600;
        color: #f1f5f9;
    }
    .metric-sub { font-size: 11px; margin-top: 2px; }
    .metric-sub.down { color: #ec4899; }
    .metric-sub.up { color: #22d3ee; }
</style>
""", unsafe_allow_html=True)


# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Settings")
    if st.button("🔄 Refresh"):
        st.cache_data.clear()
        st.rerun()


# --- HEADER ---
current_time = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')

st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Liquidation Heatmap</span> Monitor</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Live Data</span>
            </div>
            <div class="update-text">Upd: {current_time} UTC</div>
        </div>
    </div>
    <div class="lorem-text">A powerful tool that displays the specific price levels where large volumes of leveraged trading positions are likely to be forced closed, or "liquidated". These zones of concentrated liquidity often act as "magnetic" areas that attract the price.</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# --- CONTROLS (Asset & Timeframe Dropdowns) ---
col_asset, col_tf = st.columns([1, 1])

with col_asset:
    # Asset Selector
    available_symbols = list(SYMBOLS.keys())
    symbol = st.selectbox("Asset", available_symbols, index=0)

with col_tf:
    # Timeframe Selector (Converted to Dropdown)
    timeframe_options = list(TIMEFRAMES.keys())
    
    # Determine default index based on session state or default
    default_tf = st.session_state.get('selected_timeframe', "1 month")
    default_index = timeframe_options.index(default_tf) if default_tf in timeframe_options else 0
    
    selected_timeframe = st.selectbox("Timeframe", timeframe_options, index=default_index)
    
    # Update session state to maintain consistency if needed elsewhere
    st.session_state.selected_timeframe = selected_timeframe


# --- LOAD DATA ---
@st.cache_data(ttl=300, show_spinner=False)
def load_data(sym, tf):
    return calculate_liquidation_heatmap(sym, timeframe=tf)

try:
    with st.spinner(f"Fetching {symbol} data..."):
        data = load_data(symbol, selected_timeframe)
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.info("""
    **Troubleshooting:**
    - Check your internet connection
    - Binance may be temporarily unavailable in your region
    - Try refreshing the page
    
    The system will automatically try yfinance as a fallback.
    """)
    st.stop()

heatmap = data['heatmap']
price_levels = data['price_levels']
timestamps = data['timestamps']
ohlc = data['ohlc']
current_price = data['current_price']
long_zone = data['long_zone']
short_zone = data['short_zone']
interval = data['interval']
n_bars = data['n_bars']


# --- METRICS ROW ---
# Added a small spacer to separate controls from metrics visually
st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

long_price = long_zone['price'] if long_zone else None
long_pct = ((current_price - long_price) / current_price * 100) if long_price else None
short_price = short_zone['price'] if short_zone else None
short_pct = ((short_price - current_price) / current_price * 100) if short_price else None

col1, col2, col3 = st.columns(3)

with col1:
    if long_price:
        st.markdown(f"""
        <div class="metric-card long">
            <div class="metric-label">🔻 Long Liquidation Zone</div>
            <div class="metric-value">${long_price:,.0f}</div>
            <div class="metric-sub down">-{long_pct:.1f}% below</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="metric-card long">
            <div class="metric-label">🔻 Long Liquidation Zone</div>
            <div class="metric-value" style="color: #475569;">—</div>
        </div>
        """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card current">
        <div class="metric-label">Current Price</div>
        <div class="metric-value" style="color: #22d3ee;">${current_price:,.2f}</div>
        <div class="metric-sub" style="color: #64748b;">{n_bars} bars @ {interval}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    if short_price:
        st.markdown(f"""
        <div class="metric-card short">
            <div class="metric-label">🔺 Short Liquidation Zone</div>
            <div class="metric-value">${short_price:,.0f}</div>
            <div class="metric-sub up">+{short_pct:.1f}% above</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="metric-card short">
            <div class="metric-label">🔺 Short Liquidation Zone</div>
            <div class="metric-value" style="color: #475569;">—</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# --- MAIN CHART ---
fig = go.Figure()

# CoinGlass-style colorscale
colorscale = [
    [0.00, 'rgb(2, 5, 15)'],      # Abyss
    [0.10, 'rgb(5, 15, 40)'],     # Deep Navy
    [0.20, 'rgb(10, 30, 70)'],    # Navy
    [0.30, 'rgb(20, 50, 100)'],   # Royal Blue
    [0.40, 'rgb(30, 80, 140)'],   # Medium Blue
    [0.50, 'rgb(40, 110, 180)'],  # Ocean Blue
    [0.60, 'rgb(50, 150, 210)'],  # Azure
    [0.70, 'rgb(70, 190, 230)'],  # Sky Blue
    [0.80, 'rgb(120, 220, 240)'], # Ice Blue
    [0.90, 'rgb(200, 240, 250)'], # Pale Ice
    [1.00, 'rgb(255, 255, 255)'], # White
]

# CRITICAL FIX: Use integer indices for x-axis to prevent gaps
# Then set custom tick labels with actual timestamps
x_indices = np.arange(len(timestamps))

# Create tick labels (show ~8-10 ticks)
n_ticks = min(10, len(timestamps))
tick_step = max(1, len(timestamps) // n_ticks)
tickvals = list(range(0, len(timestamps), tick_step))
ticktext = [timestamps[i].strftime('%b %d') for i in tickvals]

# Heatmap with integer x-axis
fig.add_trace(
    go.Heatmap(
        z=heatmap.T,
        x=x_indices,
        y=price_levels,
        colorscale=colorscale,
        showscale=True,
        zsmooth=False,
        colorbar=dict(
            title="",
            thickness=15,
            len=0.8,
            y=0.5,
            tickfont=dict(color='#64748b', size=9),
            borderwidth=0,
            tickvals=[0, 0.5, 1],
            ticktext=['Low', 'Med', 'High'],
        ),
        hovertemplate="<b>$%{y:,.0f}</b><br>Intensity: %{z:.2f}<extra></extra>",
    )
)

# Candlesticks - also use integer indices
# Map OHLC index to integer positions
ohlc_x = np.arange(len(ohlc))

fig.add_trace(
    go.Candlestick(
        x=ohlc_x,
        open=ohlc['Open'].values,
        high=ohlc['High'].values,
        low=ohlc['Low'].values,
        close=ohlc['Close'].values,
        increasing=dict(line=dict(color='#22d3ee', width=1), fillcolor='#22d3ee'),
        decreasing=dict(line=dict(color='#ec4899', width=1), fillcolor='#ec4899'),
        name='Price',
        showlegend=False,
    )
)

# Layout with custom tick labels
fig.update_layout(
    height=550,
    template="plotly_dark",
    paper_bgcolor='rgb(13, 8, 35)',
    plot_bgcolor='rgb(13, 8, 35)',
    margin=dict(l=10, r=80, t=10, b=40),
    showlegend=False,
    xaxis=dict(
        showgrid=False,
        showline=False,
        tickfont=dict(color='#64748b', size=10),
        tickvals=tickvals,
        ticktext=ticktext,
        rangeslider=dict(visible=False),
    ),
    yaxis=dict(
        showgrid=False,
        showline=False,
        tickfont=dict(color='#94a3b8', size=10),
        tickformat='$,.0f',
        side='right',
    ),
    hovermode='x unified',
    annotations=[
        dict(
            text="AlphaNatt",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=90, color='rgba(255, 255, 255, 0.06)', family="Inter, sans-serif"),
        )
    ]
)

fig.update_xaxes(rangeslider_visible=False)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})