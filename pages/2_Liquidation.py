"""
Liquidation Heatmap Dashboard - CoinGlass Model 2 Style
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os
from datetime import datetime, timezone

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css
from liquidation_heatmap_v2 import calculate_liquidation_heatmap

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Liquidation Heatmap | COCKPIT",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- MINIMAL CSS ---
st.markdown("""
<style>
    .metric-row {
        display: flex;
        gap: 20px;
        margin-bottom: 20px;
    }
    .metric-card {
        flex: 1;
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px 20px;
        text-align: center;
    }
    .metric-card.long {
        border-left: 3px solid #ec4899;
    }
    .metric-card.current {
        border: 1px solid rgba(34, 211, 238, 0.4);
        background: rgba(34, 211, 238, 0.05);
    }
    .metric-card.short {
        border-left: 3px solid #22d3ee;
    }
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
    .metric-sub {
        font-size: 11px;
        margin-top: 2px;
    }
    .metric-sub.down { color: #ec4899; }
    .metric-sub.up { color: #22d3ee; }
</style>
""", unsafe_allow_html=True)


# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Settings")
    symbol = st.selectbox("Asset", ["BTC-USD", "ETH-USD", "SOL-USD"], index=0)
    days = st.slider("Lookback (Days)", 7, 90, 30)
    
    if st.button("🔄 Refresh"):
        st.cache_data.clear()
        st.rerun()


# --- HEADER ---
asset = symbol.replace("-USD", "")
st.markdown(f"""
<div class="header-container">
    <h1 class="main-title"><span class="title-gradient">{asset}</span> Liquidation Heatmap</h1>
    <div class="update-text" style="color: #64748b;">Model 2 • {days}D</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# --- LOAD DATA ---
@st.cache_data(ttl=300)
def load_data(sym, d):
    return calculate_liquidation_heatmap(sym, days=d)

try:
    with st.spinner("Loading..."):
        data = load_data(symbol, days)
except Exception as e:
    st.error(f"Error: {e}")
    st.stop()

heatmap = data['heatmap']
price_levels = data['price_levels']
timestamps = data['timestamps']
ohlc = data['ohlc']
current_price = data['current_price']
long_zone = data['long_zone']
short_zone = data['short_zone']


# --- METRICS ROW ---
long_price = long_zone['price'] if long_zone else None
long_pct = ((current_price - long_price) / current_price * 100) if long_price else None
short_price = short_zone['price'] if short_zone else None
short_pct = ((short_price - current_price) / current_price * 100) if short_price else None

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(f"""
    <div class="metric-card long">
        <div class="metric-label">🔻 Long Liquidation Zone</div>
        <div class="metric-value">${long_price:,.0f}</div>
        <div class="metric-sub down">-{long_pct:.1f}% below</div>
    </div>
    """ if long_price else """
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
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card short">
        <div class="metric-label">🔺 Short Liquidation Zone</div>
        <div class="metric-value">${short_price:,.0f}</div>
        <div class="metric-sub up">+{short_pct:.1f}% above</div>
    </div>
    """ if short_price else """
    <div class="metric-card short">
        <div class="metric-label">🔺 Short Liquidation Zone</div>
        <div class="metric-value" style="color: #475569;">—</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# --- MAIN CHART ---
fig = go.Figure()

# CoinGlass-style colorscale (purple → teal → green → yellow)
colorscale = [
    [0.00, 'rgb(48, 18, 59)'],      # Deep purple
    [0.15, 'rgb(70, 35, 122)'],     # Purple
    [0.25, 'rgb(68, 78, 153)'],     # Blue-purple
    [0.35, 'rgb(45, 112, 142)'],    # Teal
    [0.45, 'rgb(40, 140, 130)'],    # Cyan-teal
    [0.55, 'rgb(54, 166, 108)'],    # Green-teal
    [0.65, 'rgb(94, 188, 69)'],     # Green
    [0.75, 'rgb(148, 203, 45)'],    # Yellow-green
    [0.85, 'rgb(200, 213, 40)'],    # Yellow
    [0.95, 'rgb(245, 230, 50)'],    # Bright yellow
    [1.00, 'rgb(252, 255, 164)'],   # White-yellow
]

# Heatmap
fig.add_trace(
    go.Heatmap(
        z=heatmap.T,
        x=timestamps,
        y=price_levels,
        colorscale=colorscale,
        showscale=True,
        colorbar=dict(
            title="",
            thickness=12,
            len=0.6,
            y=0.5,
            tickfont=dict(color='#64748b', size=9),
            borderwidth=0,
        ),
        hovertemplate="<b>$%{y:,.0f}</b><br>Intensity: %{z:.2f}<extra></extra>",
        zsmooth='best',  # Smooth interpolation
    )
)

# Candlesticks
colors = ['#22d3ee' if c >= o else '#ec4899' for o, c in zip(ohlc['Open'], ohlc['Close'])]

# Candle bodies
for i, (ts, row) in enumerate(ohlc.iterrows()):
    o, h, l, c = row['Open'], row['High'], row['Low'], row['Close']
    color = '#22d3ee' if c >= o else '#ec4899'
    
    # Wick
    fig.add_trace(go.Scatter(
        x=[ts, ts],
        y=[l, h],
        mode='lines',
        line=dict(color=color, width=1),
        hoverinfo='skip',
        showlegend=False,
    ))
    
    # Body
    fig.add_trace(go.Scatter(
        x=[ts, ts],
        y=[min(o, c), max(o, c)],
        mode='lines',
        line=dict(color=color, width=4),
        hoverinfo='skip',
        showlegend=False,
    ))

# Current price line
fig.add_hline(
    y=current_price,
    line=dict(color='#ffffff', width=1, dash='dot'),
    annotation=dict(
        text=f"${current_price:,.0f}",
        font=dict(color='#ffffff', size=10),
        bgcolor='rgba(0,0,0,0.5)',
        x=1.01,
        xanchor='left',
    ),
)

# Layout
fig.update_layout(
    height=600,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=60, r=80, t=20, b=40),
    showlegend=False,
    xaxis=dict(
        showgrid=False,
        showline=False,
        tickfont=dict(color='#64748b', size=10),
        tickformat='%b %d',
    ),
    yaxis=dict(
        showgrid=False,
        showline=False,
        tickfont=dict(color='#64748b', size=10),
        tickformat='$,.0f',
        side='right',
    ),
    hovermode='closest',
)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# --- FOOTER ---
st.markdown("---")
st.caption(f"Updated: {datetime.now(timezone.utc).strftime('%H:%M UTC')} • Liquidation estimates based on historical price action and common leverage levels")