"""
Bitcoin On-Chain Metrics Dashboard
Premium Glassnode/CryptoQuant Style
2 indicators per row, scrollable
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
from btc_metrics import get_all_metrics

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="BTC On-Chain Metrics | COCKPIT",
    page_icon="⛓️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- CUSTOM CSS ---
st.markdown("""
<style>
    .metric-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 8px;
    }
    .metric-title {
        font-size: 14px;
        font-weight: 600;
        color: #e2e8f0;
        margin: 0;
    }
    .metric-badge {
        font-size: 10px;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 12px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .badge-green { background: rgba(34, 197, 94, 0.2); color: #22c55e; }
    .badge-yellow { background: rgba(234, 179, 8, 0.2); color: #eab308; }
    .badge-orange { background: rgba(249, 115, 22, 0.2); color: #f97316; }
    .badge-red { background: rgba(239, 68, 68, 0.2); color: #ef4444; }
    .badge-cyan { background: rgba(34, 211, 238, 0.2); color: #22d3ee; }
    .badge-purple { background: rgba(168, 85, 247, 0.2); color: #a855f7; }
    
    .metric-value-large {
        font-size: 28px;
        font-weight: 700;
        color: #f8fafc;
        margin: 8px 0 4px 0;
    }
    .metric-subtitle {
        font-size: 11px;
        color: #64748b;
        margin-bottom: 12px;
    }
    
    .chart-container {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 16px;
    }
    
    .section-divider {
        border: none;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        margin: 32px 0;
    }
    
    .section-title {
        font-size: 12px;
        font-weight: 700;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.15em;
        margin-bottom: 20px;
    }
    
    /* Fear & Greed Gauge */
    .gauge-container {
        text-align: center;
        padding: 20px 0;
    }
    .gauge-value {
        font-size: 64px;
        font-weight: 800;
        margin: 0;
    }
    .gauge-label {
        font-size: 14px;
        font-weight: 600;
        margin-top: 8px;
    }
</style>
""", unsafe_allow_html=True)


# --- HELPER FUNCTIONS ---
def get_badge_class(zone: str) -> str:
    """Map zone/signal to badge color class."""
    zone_lower = zone.lower()
    if any(x in zone_lower for x in ['buy', 'undervalue', 'accumul', 'low risk', 'deep', 'capitulation', 'oversold']):
        return 'badge-green'
    elif any(x in zone_lower for x in ['sell', 'overheat', 'top', 'high risk', 'euphoria', 'overbought', 'danger']):
        return 'badge-red'
    elif any(x in zone_lower for x in ['elevat', 'caution', 'reduce', 'warning', 'bubble']):
        return 'badge-orange'
    elif any(x in zone_lower for x in ['fair', 'neutral', 'hold', 'moderate']):
        return 'badge-yellow'
    else:
        return 'badge-cyan'


def create_sparkline(series: pd.Series, color: str = '#22d3ee', height: int = 80) -> go.Figure:
    """Create a minimal sparkline chart."""
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=series.index,
        y=series.values,
        mode='lines',
        line=dict(color=color, width=1.5),
        fill='tozeroy',
        fillcolor=f'rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.1)',
        hovertemplate='%{y:.2f}<extra></extra>',
    ))
    
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        hovermode='x unified',
    )
    
    return fig


def create_metric_chart(
    df: pd.DataFrame,
    price_col: str = 'Close',
    indicator_series: pd.Series = None,
    indicator_name: str = 'Indicator',
    indicator_color: str = '#22d3ee',
    bands: dict = None,
    height: int = 200,
) -> go.Figure:
    """Create a chart with price and indicator overlay."""
    
    fig = make_subplots(
        rows=2, cols=1,
        row_heights=[0.6, 0.4],
        shared_xaxes=True,
        vertical_spacing=0.05,
    )
    
    # Price
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df[price_col],
            name='BTC Price',
            line=dict(color='#94a3b8', width=1),
        ),
        row=1, col=1
    )
    
    # Indicator
    if indicator_series is not None:
        fig.add_trace(
            go.Scatter(
                x=indicator_series.index,
                y=indicator_series.values,
                name=indicator_name,
                line=dict(color=indicator_color, width=2),
                fill='tozeroy',
                fillcolor=f'rgba({int(indicator_color[1:3], 16)}, {int(indicator_color[3:5], 16)}, {int(indicator_color[5:7], 16)}, 0.15)',
            ),
            row=2, col=1
        )
    
    # Add horizontal bands if provided
    if bands:
        for level, color in bands.items():
            fig.add_hline(
                y=level, 
                line=dict(color=color, width=1, dash='dot'),
                row=2, col=1
            )
    
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        hovermode='x unified',
        xaxis=dict(showgrid=False, showline=False, visible=False),
        xaxis2=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9)),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9), side='right'),
        yaxis2=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9), side='right'),
    )
    
    return fig


def create_dual_line_chart(
    df: pd.DataFrame,
    series1: pd.Series,
    series2: pd.Series,
    name1: str,
    name2: str,
    color1: str = '#22d3ee',
    color2: str = '#ec4899',
    height: int = 180,
) -> go.Figure:
    """Create chart with two overlaid indicators."""
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df.index,
        y=df['Close'],
        name='BTC',
        line=dict(color='#475569', width=1),
        yaxis='y2',
    ))
    
    fig.add_trace(go.Scatter(
        x=series1.index,
        y=series1.values,
        name=name1,
        line=dict(color=color1, width=2),
    ))
    
    fig.add_trace(go.Scatter(
        x=series2.index,
        y=series2.values,
        name=name2,
        line=dict(color=color2, width=2),
    ))
    
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=50, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=True,
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1,
            font=dict(size=9, color='#64748b'),
            bgcolor='rgba(0,0,0,0)',
        ),
        hovermode='x unified',
        xaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9)),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9), side='left'),
        yaxis2=dict(showgrid=False, showline=False, visible=False, overlaying='y'),
    )
    
    return fig


# --- LOAD DATA ---
@st.cache_data(ttl=600)
def load_metrics():
    return get_all_metrics()

with st.spinner("Loading on-chain metrics..."):
    metrics = load_metrics()

df = metrics['price_data']
current_price = df['Close'].iloc[-1]


# --- HEADER ---
st.markdown("""
<div class="header-container">
    <h1 class="main-title"><span class="title-gradient">Bitcoin</span> On-Chain Dashboard</h1>
</div>
""", unsafe_allow_html=True)

# --- TOP ROW: Key Stats ---
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("BTC Price", f"${current_price:,.0f}", delta=f"{df['Close'].pct_change().iloc[-1]*100:.2f}%")

with col2:
    fg = metrics['fear_greed']
    fg_val = fg['current_value'] if fg['current_value'] else 50
    st.metric("Fear & Greed", f"{fg_val}", delta=fg['classification'])

with col3:
    mvrv = metrics['mvrv']
    st.metric("MVRV Z-Score", f"{mvrv['current_z']:.2f}", delta=mvrv['zone'])

with col4:
    mom = metrics['momentum']
    st.metric("Momentum", f"{mom['current_momentum']:.0f}", delta=mom['zone'])


st.markdown('<hr class="section-divider">', unsafe_allow_html=True)


# ============================================================================
# SECTION 1: SENTIMENT & CYCLE
# ============================================================================
st.markdown('<p class="section-title">📊 Sentiment & Market Cycle</p>', unsafe_allow_html=True)

row1_col1, row1_col2 = st.columns(2)

# --- Fear & Greed Index ---
with row1_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    fg = metrics['fear_greed']
    fg_val = fg['current_value'] if fg['current_value'] else 50
    
    # Color based on value
    if fg_val < 25:
        fg_color = '#ef4444'
        fg_class = 'badge-red'
    elif fg_val < 45:
        fg_color = '#f97316'
        fg_class = 'badge-orange'
    elif fg_val < 55:
        fg_color = '#eab308'
        fg_class = 'badge-yellow'
    elif fg_val < 75:
        fg_color = '#22c55e'
        fg_class = 'badge-green'
    else:
        fg_color = '#22d3ee'
        fg_class = 'badge-cyan'
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Fear & Greed Index</p>
        <span class="metric-badge {fg_class}">{fg['classification']}</span>
    </div>
    <div class="gauge-container">
        <p class="gauge-value" style="color: {fg_color};">{fg_val}</p>
    </div>
    ''', unsafe_allow_html=True)
    
    # Historical chart
    if not fg['history'].empty:
        fig = create_sparkline(fg['history']['value'].tail(90), color=fg_color, height=60)
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    
    st.markdown('<p class="metric-subtitle">Source: Alternative.me | 90-day history</p>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


# --- NUPL ---
with row1_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    nupl = metrics['nupl']
    badge_class = get_badge_class(nupl['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">NUPL (Net Unrealized Profit/Loss)</p>
        <span class="metric-badge {badge_class}">{nupl['zone']}</span>
    </div>
    <p class="metric-value-large">{nupl['current_nupl']:.2%}</p>
    <p class="metric-subtitle">Network profit/loss relative to market cap</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(365),
        indicator_series=nupl['nupl'].tail(365),
        indicator_name='NUPL',
        indicator_color='#a855f7',
        bands={0: '#ef4444', 0.25: '#f97316', 0.5: '#eab308', 0.75: '#22c55e'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 2: VALUATION METRICS
# ============================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<p class="section-title">💎 Valuation Metrics</p>', unsafe_allow_html=True)

row2_col1, row2_col2 = st.columns(2)

# --- MVRV Z-Score ---
with row2_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    mvrv = metrics['mvrv']
    badge_class = get_badge_class(mvrv['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">MVRV Z-Score</p>
        <span class="metric-badge {badge_class}">{mvrv['signal']}</span>
    </div>
    <p class="metric-value-large">{mvrv['current_z']:.2f}</p>
    <p class="metric-subtitle">Market Value vs Realized Value deviation | Zone: {mvrv['zone']}</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(730),
        indicator_series=mvrv['z_score'].tail(730),
        indicator_name='MVRV Z',
        indicator_color='#22d3ee',
        bands={7: '#ef4444', 4: '#f97316', 0: '#64748b', -0.5: '#22c55e'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- 200WMA Multiple ---
with row2_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    ma200w = metrics['ma_200w']
    badge_class = get_badge_class(ma200w['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">200 Week MA Multiple</p>
        <span class="metric-badge {badge_class}">{ma200w['zone']}</span>
    </div>
    <p class="metric-value-large">{ma200w['multiple']:.2f}x</p>
    <p class="metric-subtitle">Price relative to 200WMA (${ma200w['current_200w']:,.0f})</p>
    ''', unsafe_allow_html=True)
    
    # Chart with price and 200WMA
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=df['Close'].tail(730), name='Price', line=dict(color='#94a3b8', width=1)))
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=ma200w['ma_200w'].tail(730), name='200WMA', line=dict(color='#22c55e', width=2)))
    fig.update_layout(
        height=160,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        xaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9)),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9), side='right', type='log'),
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 3: CYCLE TOP/BOTTOM INDICATORS
# ============================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<p class="section-title">🔄 Cycle Top & Bottom Indicators</p>', unsafe_allow_html=True)

row3_col1, row3_col2 = st.columns(2)

# --- Pi Cycle Top ---
with row3_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    pi = metrics['pi_cycle']
    badge_class = get_badge_class(pi['status'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Pi Cycle Top Indicator</p>
        <span class="metric-badge {badge_class}">{pi['signal']}</span>
    </div>
    <p class="metric-value-large">{pi['pct_to_cross']:.1f}%</p>
    <p class="metric-subtitle">Distance to crossover | 111DMA vs 350DMA×2</p>
    ''', unsafe_allow_html=True)
    
    fig = create_dual_line_chart(
        df.tail(730),
        pi['ma_111'].tail(730),
        pi['ma_350_x2'].tail(730),
        '111 DMA',
        '350 DMA × 2',
        '#22d3ee',
        '#ec4899',
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- Reserve Risk ---
with row3_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    rr = metrics['reserve_risk']
    badge_class = get_badge_class(rr['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Reserve Risk</p>
        <span class="metric-badge {badge_class}">{rr['zone']}</span>
    </div>
    <p class="metric-value-large">{rr['current_rr']:.3f}</p>
    <p class="metric-subtitle">Confidence vs price - low = accumulation zone</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(730),
        indicator_series=rr['reserve_risk'].tail(730),
        indicator_name='Reserve Risk',
        indicator_color='#f97316',
        bands={0.2: '#22c55e', 0.8: '#ef4444'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 4: PROFIT/LOSS METRICS
# ============================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<p class="section-title">💰 Profit & Loss Metrics</p>', unsafe_allow_html=True)

row4_col1, row4_col2 = st.columns(2)

# --- SOPR ---
with row4_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    sopr = metrics['sopr']
    badge_class = get_badge_class(sopr['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">SOPR (Spent Output Profit Ratio)</p>
        <span class="metric-badge {badge_class}">{sopr['zone']}</span>
    </div>
    <p class="metric-value-large">{sopr['current_sopr']:.3f}</p>
    <p class="metric-subtitle">{sopr['signal']} | >1 = selling in profit</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(365),
        indicator_series=sopr['sopr'].tail(365),
        indicator_name='SOPR',
        indicator_color='#eab308',
        bands={1: '#64748b', 0.97: '#22c55e', 1.05: '#ef4444'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- RHODL Ratio ---
with row4_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    rhodl = metrics['rhodl']
    badge_class = get_badge_class(rhodl['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">RHODL Ratio</p>
        <span class="metric-badge {badge_class}">{rhodl['zone']}</span>
    </div>
    <p class="metric-value-large">{rhodl['current_rhodl']:.2f}</p>
    <p class="metric-subtitle">Short-term vs long-term holder activity</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(730),
        indicator_series=rhodl['rhodl'].tail(730),
        indicator_name='RHODL',
        indicator_color='#8b5cf6',
        bands={0.3: '#22c55e', 0.7: '#f97316', 0.9: '#ef4444'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 5: SUPPLY & ISSUANCE
# ============================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<p class="section-title">⛏️ Supply & Issuance</p>', unsafe_allow_html=True)

row5_col1, row5_col2 = st.columns(2)

# --- Puell Multiple ---
with row5_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    puell = metrics['puell']
    badge_class = get_badge_class(puell['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Puell Multiple</p>
        <span class="metric-badge {badge_class}">{puell['signal']}</span>
    </div>
    <p class="metric-value-large">{puell['current_puell']:.2f}</p>
    <p class="metric-subtitle">Daily issuance value vs 365-day MA</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(730),
        indicator_series=puell['puell'].tail(730),
        indicator_name='Puell',
        indicator_color='#06b6d4',
        bands={0.5: '#22c55e', 2: '#ef4444'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- Stock to Flow ---
with row5_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    s2f = metrics['stock_to_flow']
    
    if s2f['deviation'] > 50:
        s2f_zone = "Above Model"
        badge_class = 'badge-red'
    elif s2f['deviation'] > 0:
        s2f_zone = "At Model"
        badge_class = 'badge-yellow'
    else:
        s2f_zone = "Below Model"
        badge_class = 'badge-green'
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Stock-to-Flow Model</p>
        <span class="metric-badge {badge_class}">{s2f_zone}</span>
    </div>
    <p class="metric-value-large">S2F: {s2f['s2f']:.1f}</p>
    <p class="metric-subtitle">Model Price: ${s2f['model_price']:,.0f} | Deviation: {s2f['deviation']:+.0f}%</p>
    ''', unsafe_allow_html=True)
    
    # Simple info display
    st.markdown(f'''
    <div style="padding: 20px 0;">
        <p style="color: #64748b; font-size: 12px;">Current Block Reward: <span style="color: #f8fafc;">{s2f['block_reward']} BTC</span></p>
        <p style="color: #64748b; font-size: 12px;">Scarcity Ratio: <span style="color: #f8fafc;">{s2f['s2f']:.1f} years to reproduce supply</span></p>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 6: TECHNICAL & VOLATILITY
# ============================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<p class="section-title">📈 Technical & Volatility</p>', unsafe_allow_html=True)

row6_col1, row6_col2 = st.columns(2)

# --- Momentum Oscillator ---
with row6_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    mom = metrics['momentum']
    badge_class = get_badge_class(mom['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Momentum Oscillator</p>
        <span class="metric-badge {badge_class}">{mom['zone']}</span>
    </div>
    <p class="metric-value-large">{mom['current_momentum']:.0f}</p>
    <p class="metric-subtitle">RSI: {mom['current_rsi']:.0f} | Combined momentum score</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(180),
        indicator_series=mom['momentum'].tail(180),
        indicator_name='Momentum',
        indicator_color='#22d3ee',
        bands={30: '#22c55e', 70: '#ef4444', 50: '#64748b'},
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- Volatility ---
with row6_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    vol = metrics['volatility']
    
    if vol['vol_percentile'] > 80:
        vol_zone = "High Volatility"
        badge_class = 'badge-red'
    elif vol['vol_percentile'] > 50:
        vol_zone = "Normal"
        badge_class = 'badge-yellow'
    else:
        vol_zone = "Low Volatility"
        badge_class = 'badge-green'
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">30-Day Realized Volatility</p>
        <span class="metric-badge {badge_class}">{vol_zone}</span>
    </div>
    <p class="metric-value-large">{vol['current_vol']:.1f}%</p>
    <p class="metric-subtitle">Annualized | Percentile: {vol['vol_percentile']:.0f}%</p>
    ''', unsafe_allow_html=True)
    
    fig = create_metric_chart(
        df.tail(365),
        indicator_series=vol['vol_30d'].tail(365),
        indicator_name='Volatility',
        indicator_color='#f43f5e',
        height=160,
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 7: RAINBOW & GOLDEN RATIO
# ============================================================================
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<p class="section-title">🌈 Long-Term Models</p>', unsafe_allow_html=True)

row7_col1, row7_col2 = st.columns(2)

# --- Rainbow Chart ---
with row7_col1:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    rainbow = metrics['rainbow']
    badge_class = get_badge_class(rainbow['current_band'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Rainbow Price Bands</p>
        <span class="metric-badge {badge_class}">{rainbow['current_band']}</span>
    </div>
    <p class="metric-value-large">{rainbow['ratio']:.2f}x</p>
    <p class="metric-subtitle">Price relative to log regression fair value</p>
    ''', unsafe_allow_html=True)
    
    # Rainbow chart
    fig = go.Figure()
    colors = ['#0000ff', '#00ff00', '#80ff00', '#ffff00', '#ffa500', '#ff6600', '#ff0000', '#ff00ff']
    band_names = ['fire_sale', 'buy', 'accumulate', 'fair', 'hold', 'bubble', 'fomo', 'sell']
    
    for i, (name, color) in enumerate(zip(band_names, colors)):
        if name in rainbow['bands']:
            fig.add_trace(go.Scatter(
                x=df.tail(730).index,
                y=rainbow['bands'][name][-730:],
                name=name,
                line=dict(color=color, width=1),
                opacity=0.5,
            ))
    
    fig.add_trace(go.Scatter(
        x=df.tail(730).index,
        y=df['Close'].tail(730),
        name='BTC',
        line=dict(color='white', width=2),
    ))
    
    fig.update_layout(
        height=160,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        xaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9)),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9), side='right', type='log'),
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- Golden Ratio Multiplier ---
with row7_col2:
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    golden = metrics['golden_ratio']
    badge_class = get_badge_class(golden['zone'])
    
    st.markdown(f'''
    <div class="metric-header">
        <p class="metric-title">Golden Ratio Multiplier</p>
        <span class="metric-badge {badge_class}">{golden['zone']}</span>
    </div>
    <p class="metric-value-large">{golden['current_level']:.2f}x</p>
    <p class="metric-subtitle">Price relative to 350DMA × Fibonacci levels</p>
    ''', unsafe_allow_html=True)
    
    # Golden ratio chart
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=df['Close'].tail(730), name='BTC', line=dict(color='white', width=2)))
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=golden['ma_350'].tail(730), name='350DMA', line=dict(color='#22c55e', width=1)))
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=(golden['ma_350'] * 1.618).tail(730), name='1.618x', line=dict(color='#eab308', width=1, dash='dot')))
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=(golden['ma_350'] * 2).tail(730), name='2x', line=dict(color='#f97316', width=1, dash='dot')))
    fig.add_trace(go.Scatter(x=df.tail(730).index, y=(golden['ma_350'] * 3).tail(730), name='3x', line=dict(color='#ef4444', width=1, dash='dot')))
    
    fig.update_layout(
        height=160,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        xaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9)),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(color='#475569', size=9), side='right', type='log'),
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


# --- FOOTER ---
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.caption(f"Updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} • Data: yfinance, alternative.me • Note: Some metrics are proxies based on price action")