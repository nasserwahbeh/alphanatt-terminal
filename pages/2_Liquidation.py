"""
Liquidation Heatmap Dashboard Component
Styled to match alphanatt-terminal aesthetic (dark theme, cyan/purple gradients)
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
from liquidation_heatmap import calculate_liquidation_levels, get_liquidation_summary

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Liquidation Heatmap | COCKPIT",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- PAGE-SPECIFIC CSS ---
st.markdown("""
<style>
    /* === HEATMAP SPECIFIC === */
    .heatmap-container {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 20px;
    }
    
    .zone-card {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 20px;
        text-align: center;
        transition: all 0.3s ease;
    }
    
    .zone-card:hover {
        border-color: rgba(255, 255, 255, 0.2);
        transform: translateY(-2px);
    }
    
    .zone-card.long {
        border-left: 3px solid #f472b6;
        box-shadow: 0 0 30px rgba(244, 114, 182, 0.1);
    }
    
    .zone-card.short {
        border-left: 3px solid #22d3ee;
        box-shadow: 0 0 30px rgba(34, 211, 238, 0.1);
    }
    
    .zone-label {
        font-size: 11px;
        font-weight: 800;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.15em;
        margin-bottom: 8px;
    }
    
    .zone-price {
        font-size: 1.8rem;
        font-weight: 600;
        color: white;
        text-shadow: 0 0 20px rgba(255, 255, 255, 0.4);
    }
    
    .zone-pct {
        font-size: 14px;
        font-weight: 600;
        margin-top: 4px;
    }
    
    .zone-pct.up { color: #22d3ee; }
    .zone-pct.down { color: #f472b6; }
    
    .intensity-bar {
        height: 6px;
        background: rgba(255, 255, 255, 0.1);
        border-radius: 3px;
        margin-top: 12px;
        overflow: hidden;
    }
    
    .intensity-fill {
        height: 100%;
        border-radius: 3px;
        transition: width 0.5s ease;
    }
    
    .intensity-fill.long {
        background: linear-gradient(90deg, #f472b6, #ec4899);
    }
    
    .intensity-fill.short {
        background: linear-gradient(90deg, #22d3ee, #06b6d4);
    }
    
    .current-price-card {
        background: linear-gradient(135deg, rgba(34, 211, 238, 0.1), rgba(168, 85, 247, 0.1));
        border: 1px solid rgba(34, 211, 238, 0.3);
        border-radius: 16px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 0 40px rgba(34, 211, 238, 0.15);
    }
    
    .current-label {
        font-size: 11px;
        font-weight: 800;
        color: #22d3ee;
        text-transform: uppercase;
        letter-spacing: 0.15em;
    }
    
    .current-value {
        font-size: 2.2rem;
        font-weight: 600;
        color: white;
        text-shadow: 0 0 25px rgba(255, 255, 255, 0.6);
    }
    
    .legend-container {
        display: flex;
        justify-content: center;
        gap: 30px;
        margin-top: 10px;
        padding: 10px;
    }
    
    .legend-item {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
        color: #94a3b8;
    }
    
    .legend-color {
        width: 20px;
        height: 12px;
        border-radius: 2px;
    }
</style>
""", unsafe_allow_html=True)


# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("⚙️ Heatmap Settings")
    
    symbol = st.selectbox(
        "Asset",
        ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "BNB-USD", "DOGE-USD", "ADA-USD"],
        index=0
    )
    
    days = st.slider("Lookback (Days)", 7, 90, 30)
    
    st.markdown("---")
    st.caption("Model 2: All leverage levels")
    
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()


# --- DATA LOADING ---
@st.cache_data(ttl=300)
def load_heatmap_data(symbol: str, days: int):
    return calculate_liquidation_levels(symbol, days=days)


# --- HEADER ---
asset_name = symbol.replace("-USD", "")
st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Liquidation</span> Heatmap</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>{asset_name}</span>
            </div>
            <div class="update-text">Model 2 | {days}D Lookback</div>
        </div>
    </div>
    <div class="lorem-text">
    Estimated liquidation levels based on historical price action and common leverage positions. 
    Yellow/bright zones indicate high concentration of potential liquidations. Price tends to gravitate toward these liquidity pools.
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# --- LOAD DATA ---
try:
    with st.spinner("Calculating liquidation levels..."):
        data = load_heatmap_data(symbol, days)
        summary = get_liquidation_summary(data)
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()


# --- KEY METRICS ROW ---
col1, col2, col3 = st.columns([1, 1, 1])

with col1:
    if summary['long_liq_price']:
        intensity = data['liquidation_zones']['long']['intensity'] * 100
        st.markdown(f"""
        <div class="zone-card long">
            <div class="zone-label">🔻 Long Liquidation Zone</div>
            <div class="zone-price">${summary['long_liq_price']:,.0f}</div>
            <div class="zone-pct down">-{summary['long_liq_pct']:.1f}% from current</div>
            <div class="intensity-bar">
                <div class="intensity-fill long" style="width: {intensity:.0f}%;"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="zone-card long">
            <div class="zone-label">🔻 Long Liquidation Zone</div>
            <div class="zone-price" style="color: #64748b;">No major zone</div>
        </div>
        """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="current-price-card">
        <div class="current-label">Current Price</div>
        <div class="current-value">${summary['current_price']:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    if summary['short_liq_price']:
        intensity = data['liquidation_zones']['short']['intensity'] * 100
        st.markdown(f"""
        <div class="zone-card short">
            <div class="zone-label">🔺 Short Liquidation Zone</div>
            <div class="zone-price">${summary['short_liq_price']:,.0f}</div>
            <div class="zone-pct up">+{summary['short_liq_pct']:.1f}% from current</div>
            <div class="intensity-bar">
                <div class="intensity-fill short" style="width: {intensity:.0f}%;"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="zone-card short">
            <div class="zone-label">🔺 Short Liquidation Zone</div>
            <div class="zone-price" style="color: #64748b;">No major zone</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# --- MAIN HEATMAP CHART ---
heatmap_data = data['heatmap_data']
price_levels = data['price_levels']
timestamps = data['timestamps']
ohlcv = data['ohlcv']
current_price = data['current_price']

# Create figure with secondary y-axis
fig = make_subplots(
    rows=1, cols=1,
    specs=[[{"secondary_y": False}]]
)

# Custom colorscale matching the dark theme (purple -> cyan -> yellow)
colorscale = [
    [0.0, 'rgba(15, 23, 42, 0.0)'],      # Transparent (no liquidations)
    [0.1, 'rgba(88, 28, 135, 0.3)'],     # Deep purple
    [0.25, 'rgba(124, 58, 237, 0.5)'],   # Purple
    [0.4, 'rgba(34, 211, 238, 0.6)'],    # Cyan
    [0.6, 'rgba(34, 211, 238, 0.8)'],    # Bright cyan
    [0.75, 'rgba(250, 204, 21, 0.85)'],  # Yellow
    [0.9, 'rgba(253, 224, 71, 0.95)'],   # Bright yellow
    [1.0, 'rgba(255, 255, 255, 1.0)'],   # White (highest)
]

# Add heatmap
fig.add_trace(
    go.Heatmap(
        z=heatmap_data.T,  # Transpose so price is on y-axis
        x=timestamps,
        y=price_levels,
        colorscale=colorscale,
        showscale=True,
        colorbar=dict(
            title=dict(text="Intensity", font=dict(color='#94a3b8', size=11)),
            tickfont=dict(color='#94a3b8', size=10),
            bgcolor='rgba(0,0,0,0)',
            bordercolor='rgba(255,255,255,0.1)',
            thickness=15,
            len=0.5,
        ),
        hovertemplate="Price: $%{y:,.0f}<br>Intensity: %{z:.2f}<extra></extra>",
    )
)

# Add price line on top
fig.add_trace(
    go.Scatter(
        x=ohlcv.index,
        y=ohlcv['Close'],
        mode='lines',
        name='Price',
        line=dict(color='#ffffff', width=2),
        hovertemplate="$%{y:,.2f}<extra></extra>",
    )
)

# Add current price marker
fig.add_trace(
    go.Scatter(
        x=[timestamps[-1]],
        y=[current_price],
        mode='markers',
        name='Current',
        marker=dict(
            size=12,
            color='#22d3ee',
            symbol='diamond',
            line=dict(color='white', width=2)
        ),
        hovertemplate=f"Current: ${current_price:,.2f}<extra></extra>",
    )
)

# Add horizontal lines for liquidation zones
if data['liquidation_zones']['long']:
    long_price = data['liquidation_zones']['long']['price']
    fig.add_hline(
        y=long_price,
        line=dict(color='#f472b6', width=1, dash='dash'),
        annotation=dict(
            text=f"Long Liq: ${long_price:,.0f}",
            font=dict(color='#f472b6', size=10),
            bgcolor='rgba(244, 114, 182, 0.2)',
        ),
    )

if data['liquidation_zones']['short']:
    short_price = data['liquidation_zones']['short']['price']
    fig.add_hline(
        y=short_price,
        line=dict(color='#22d3ee', width=1, dash='dash'),
        annotation=dict(
            text=f"Short Liq: ${short_price:,.0f}",
            font=dict(color='#22d3ee', size=10),
            bgcolor='rgba(34, 211, 238, 0.2)',
        ),
    )

# Update layout
fig.update_layout(
    height=550,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=60, r=20, t=30, b=60),
    showlegend=True,
    legend=dict(
        yanchor="top",
        y=0.99,
        xanchor="right",
        x=0.99,
        bgcolor="rgba(0,0,0,0.5)",
        bordercolor='rgba(255,255,255,0.1)',
        font=dict(color='#cbd5e1', size=11),
    ),
    xaxis=dict(
        title=dict(text="", font=dict(color='#94a3b8')),
        showgrid=False,
        showline=True,
        linecolor='rgba(255,255,255,0.2)',
        tickfont=dict(color='#94a3b8', size=10),
    ),
    yaxis=dict(
        title=dict(text="Price (USD)", font=dict(color='#94a3b8', size=12)),
        showgrid=True,
        gridcolor='rgba(255,255,255,0.05)',
        showline=True,
        linecolor='rgba(255,255,255,0.2)',
        tickfont=dict(color='#94a3b8', size=10),
        tickformat='$,.0f',
    ),
    hovermode='x unified',
)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# --- LEGEND ---
st.markdown("""
<div class="legend-container">
    <div class="legend-item">
        <div class="legend-color" style="background: linear-gradient(90deg, #581c87, #7c3aed);"></div>
        <span>Low Liquidation Density</span>
    </div>
    <div class="legend-item">
        <div class="legend-color" style="background: linear-gradient(90deg, #22d3ee, #06b6d4);"></div>
        <span>Medium Density</span>
    </div>
    <div class="legend-item">
        <div class="legend-color" style="background: linear-gradient(90deg, #facc15, #fde047);"></div>
        <span>High Density (Liquidity Pool)</span>
    </div>
</div>
""", unsafe_allow_html=True)


# --- INFO SECTION ---
with st.expander("ℹ️ How to read this heatmap"):
    st.markdown("""
    **Liquidation Heatmap (Model 2)** estimates where leveraged positions would be liquidated based on:
    
    - **Historical entry prices** - Where traders likely opened positions
    - **All leverage levels** - 2x to 125x (Model 2 methodology)
    - **Cumulative buildup** - Liquidations accumulate over time until triggered
    
    **Key Concepts:**
    
    🔻 **Long Liquidation Zones** (below current price)
    - Longs get liquidated when price drops
    - Formula: `Liq Price = Entry × (1 - 1/Leverage)`
    - High concentration = potential support bounce
    
    🔺 **Short Liquidation Zones** (above current price)  
    - Shorts get liquidated when price rises
    - Formula: `Liq Price = Entry × (1 + 1/Leverage)`
    - High concentration = potential resistance or short squeeze
    
    **Trading Insight:**
    Price often moves toward high-density liquidation zones because:
    1. Market makers hunt liquidity
    2. Cascading liquidations create momentum
    3. Large players need liquidity to fill orders
    """)


# --- FOOTER ---
st.markdown("---")
fetch_time = datetime.now(timezone.utc).strftime('%H:%M UTC')
st.caption(f"Data refreshed: {fetch_time} | Liquidation estimates are approximations based on typical market behavior")