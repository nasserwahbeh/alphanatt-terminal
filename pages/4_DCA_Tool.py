"""
Bitcoin DCA Tool Dashboard Page
================================
Visualizes valuation-based DCA signals with ML-optimized periods
Features both Medium-Term and Long-Term views
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os
from datetime import datetime, timezone
import time
import textwrap

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css
from dca_tool import BitcoinDCATool, fetch_bitcoin_data

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="DCA Tool | COCKPIT",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- PAGE-SPECIFIC CSS ---
st.markdown("""
<style>
    /* Minimal additional styling - most styling is inline now */
    @keyframes pulse-cyan {
        0%, 100% { box-shadow: 0 0 0 0 rgba(34, 211, 238, 0.4); }
        50% { box-shadow: 0 0 0 8px rgba(34, 211, 238, 0); }
    }
    
    @keyframes pulse-orange {
        0%, 100% { box-shadow: 0 0 0 0 rgba(249, 115, 22, 0.4); }
        50% { box-shadow: 0 0 0 8px rgba(249, 115, 22, 0); }
    }
</style>
""", unsafe_allow_html=True)


# --- DATA LOADING ---
@st.cache_data(ttl=3600)
def load_dca_data():
    """Load and process DCA data."""
    df = fetch_bitcoin_data(days=1500)
    tool = BitcoinDCATool()
    tool.fit(df)
    
    signal_med, signal_long = tool.get_current_signals()
    zscore_med, zscore_long = tool.get_valuation_history()
    indicators_med, indicators_long = tool.get_indicator_breakdown()
    
    return {
        'df': df,
        'signal_med': signal_med,
        'signal_long': signal_long,
        'zscore_med': zscore_med,
        'zscore_long': zscore_long,
        'indicators_med': indicators_med,
        'indicators_long': indicators_long,
    }


# --- HELPER FUNCTIONS ---
def get_zscore_color(zscore: float) -> str:
    """Get color based on Z-score."""
    if zscore <= -2.5:
        return "#00ff88"
    elif zscore <= -1.8:
        return "#22d3ee"
    elif zscore <= -1.0:
        return "#60a5fa"
    elif zscore <= -0.5:
        return "#a5b4fc"
    elif zscore <= 0.5:
        return "#94a3b8"
    elif zscore <= 1.0:
        return "#fbbf24"
    elif zscore <= 1.8:
        return "#f97316"
    elif zscore <= 2.5:
        return "#ef4444"
    else:
        return "#dc2626"


def render_dca_card(signal, timeframe: str, is_medium: bool = True):
    """Render a DCA signal card."""
    zscore_color = get_zscore_color(signal.valuation_zscore)
    
    # Determine card styling
    if signal.signal_type == 'BUY':
        border_color = "#22d3ee"
        shadow = "0 0 40px rgba(34, 211, 238, 0.15)"
    elif signal.signal_type == 'SELL':
        border_color = "#f97316"
        shadow = "0 0 40px rgba(249, 115, 22, 0.15)"
    else:
        border_color = "#64748b"
        shadow = "none"
    
    # Signal badge
    if signal.signal_type == 'NONE':
        badge_bg = "rgba(100, 116, 139, 0.2)"
        badge_color = "#94a3b8"
        badge_text = "NO SIGNAL"
    elif signal.signal_type == 'BUY':
        if signal.signal_status == 'START':
            badge_bg = "linear-gradient(135deg, rgba(34, 211, 238, 0.3), rgba(34, 211, 238, 0.1))"
            badge_text = "🚀 START DCA BUY"
        else:
            badge_bg = "rgba(34, 211, 238, 0.15)"
            badge_text = "📈 CONTINUE DCA"
        badge_color = "#22d3ee"
    else:
        if signal.signal_status == 'START':
            badge_bg = "linear-gradient(135deg, rgba(249, 115, 22, 0.3), rgba(249, 115, 22, 0.1))"
            badge_text = "🔻 START DCA SELL"
        else:
            badge_bg = "rgba(249, 115, 22, 0.15)"
            badge_text = "📉 CONTINUE DCA"
        badge_color = "#f97316"
import textwrap

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css
from dca_tool import BitcoinDCATool, fetch_bitcoin_data

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="DCA Tool | COCKPIT",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- PAGE-SPECIFIC CSS ---
st.markdown("""
<style>
    /* Minimal additional styling - most styling is inline now */
    @keyframes pulse-cyan {
        0%, 100% { box-shadow: 0 0 0 0 rgba(34, 211, 238, 0.4); }
        50% { box-shadow: 0 0 0 8px rgba(34, 211, 238, 0); }
    }
    
    @keyframes pulse-orange {
        0%, 100% { box-shadow: 0 0 0 0 rgba(249, 115, 22, 0.4); }
        50% { box-shadow: 0 0 0 8px rgba(249, 115, 22, 0); }
    }
</style>
""", unsafe_allow_html=True)


# --- DATA LOADING ---
@st.cache_data(ttl=3600)
def load_dca_data():
    """Load and process DCA data."""
    df = fetch_bitcoin_data(days=1500)
    tool = BitcoinDCATool()
    tool.fit(df)
    
    signal_med, signal_long = tool.get_current_signals()
    zscore_med, zscore_long = tool.get_valuation_history()
    indicators_med, indicators_long = tool.get_indicator_breakdown()
    
    return {
        'df': df,
        'signal_med': signal_med,
        'signal_long': signal_long,
        'zscore_med': zscore_med,
        'zscore_long': zscore_long,
        'indicators_med': indicators_med,
        'indicators_long': indicators_long,
    }


# --- HELPER FUNCTIONS ---
def get_zscore_color(zscore: float) -> str:
    """Get color based on Z-score."""
    if zscore <= -2.5:
        return "#00ff88"
    elif zscore <= -1.8:
        return "#22d3ee"
    elif zscore <= -1.0:
        return "#60a5fa"
    elif zscore <= -0.5:
        return "#a5b4fc"
    elif zscore <= 0.5:
        return "#94a3b8"
    elif zscore <= 1.0:
        return "#fbbf24"
    elif zscore <= 1.8:
        return "#f97316"
    elif zscore <= 2.5:
        return "#ef4444"
    else:
        return "#dc2626"


def render_dca_card(signal, timeframe: str, is_medium: bool = True):
    """Render a DCA signal card."""
    zscore_color = get_zscore_color(signal.valuation_zscore)
    
    # Determine card styling
    if signal.signal_type == 'BUY':
        border_color = "#22d3ee"
        shadow = "0 0 40px rgba(34, 211, 238, 0.15)"
    elif signal.signal_type == 'SELL':
        border_color = "#f97316"
        shadow = "0 0 40px rgba(249, 115, 22, 0.15)"
    else:
        border_color = "#64748b"
        shadow = "none"
    
    # Signal badge
    if signal.signal_type == 'NONE':
        badge_bg = "rgba(100, 116, 139, 0.2)"
        badge_color = "#94a3b8"
        badge_text = "NO SIGNAL"
    elif signal.signal_type == 'BUY':
        if signal.signal_status == 'START':
            badge_bg = "linear-gradient(135deg, rgba(34, 211, 238, 0.3), rgba(34, 211, 238, 0.1))"
            badge_text = "🚀 START DCA BUY"
        else:
            badge_bg = "rgba(34, 211, 238, 0.15)"
            badge_text = "📈 CONTINUE DCA"
        badge_color = "#22d3ee"
    else:
        if signal.signal_status == 'START':
            badge_bg = "linear-gradient(135deg, rgba(249, 115, 22, 0.3), rgba(249, 115, 22, 0.1))"
            badge_text = "🔻 START DCA SELL"
        else:
            badge_bg = "rgba(249, 115, 22, 0.15)"
            badge_text = "📉 CONTINUE DCA"
        badge_color = "#f97316"
    
    # Build content based on signal type
    if signal.signal_type != 'NONE':
        progress_pct = min(100, signal.pct_allocated)
        progress_color = "#22d3ee" if signal.signal_type == 'BUY' else "#f97316"
        
        details_html = textwrap.dedent(f'''
        <div style="margin: 20px 0;">
            <div style="display: flex; justify-content: space-between; font-size: 11px; color: #94a3b8; margin-bottom: 8px;">
                <span>DCA Progress</span>
                <span>{progress_pct:.1f}% Allocated</span>
            </div>
            <div style="height: 10px; background: rgba(15, 23, 42, 0.6); border-radius: 999px; overflow: hidden; border: 1px solid rgba(255,255,255,0.1);">
                <div style="height: 100%; width: {progress_pct}%; background: {progress_color}; border-radius: 999px; box-shadow: 0 0 15px {progress_color};"></div>
            </div>
        </div>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;">
            <div style="background: rgba(0,0,0,0.2); border-radius: 12px; padding: 16px; text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 700; color: white;">{signal.remaining_days}</div>
                <div style="font-size: 10px; color: #94a3b8; text-transform: uppercase;">Days Left</div>
            </div>
            <div style="background: rgba(0,0,0,0.2); border-radius: 12px; padding: 16px; text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 700; color: white;">{signal.current_daily_pct:.2f}%</div>
                <div style="font-size: 10px; color: #94a3b8; text-transform: uppercase;">Today's Alloc</div>
            </div>
            <div style="background: rgba(0,0,0,0.2); border-radius: 12px; padding: 16px; text-align: center;">
                <div style="font-size: 1.5rem; font-weight: 700; color: white;">{signal.days_elapsed}</div>
                <div style="font-size: 10px; color: #94a3b8; text-transform: uppercase;">Days Elapsed</div>
            </div>
        </div>
        <div style="background: rgba(139, 92, 246, 0.1); border: 1px dashed rgba(139, 92, 246, 0.4); border-radius: 12px; padding: 16px; margin-top: 16px;">
            <div style="font-size: 11px; font-weight: 800; color: #a78bfa; text-transform: uppercase; margin-bottom: 8px;">🕐 If Starting Today</div>
            <div style="display: flex; justify-content: space-around;">
                <div style="text-align: center;">
                    <div style="font-size: 1.2rem; font-weight: 700; color: #c4b5fd;">{signal.late_start_days} days</div>
                    <div style="font-size: 9px; color: #a78bfa; text-transform: uppercase;">Recommended</div>
                </div>
                <div style="text-align: center;">
                    <div style="font-size: 1.2rem; font-weight: 700; color: #c4b5fd;">{signal.late_start_daily_pct:.2f}%</div>
                    <div style="font-size: 9px; color: #a78bfa; text-transform: uppercase;">Daily Alloc</div>
                </div>
            </div>
        </div>
        <div style="display: flex; align-items: center; gap: 12px; margin-top: 16px; padding: 12px; background: rgba(0,0,0,0.2); border-radius: 10px;">
            <span style="font-size: 10px; color: #94a3b8; text-transform: uppercase;">ML Confidence</span>
            <div style="flex: 1; height: 6px; background: rgba(255,255,255,0.1); border-radius: 3px;">
                <div style="height: 100%; width: {signal.confidence * 100}%; border-radius: 3px; background: linear-gradient(90deg, #f97316, #22d3ee);"></div>
            </div>
            <span style="font-size: 12px; font-weight: 700; color: white;">{signal.confidence * 100:.0f}%</span>
        </div>
        ''')
    else:
        details_html = textwrap.dedent(f'''
        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-top: 20px;">
            <div style="background: rgba(0,0,0,0.2); border-radius: 12px; padding: 16px; text-align: center;">
                <div style="font-size: 1.3rem; font-weight: 700; color: #22d3ee;">&lt; -1.0</div>
                <div style="font-size: 10px; color: #94a3b8; text-transform: uppercase;">Buy Zone</div>
            </div>
            <div style="background: rgba(0,0,0,0.2); border-radius: 12px; padding: 16px; text-align: center;">
                <div style="font-size: 1.3rem; font-weight: 700; color: #f97316;">&gt; 1.0</div>
                <div style="font-size: 10px; color: #94a3b8; text-transform: uppercase;">Sell Zone</div>
            </div>
        </div>
        <div style="text-align: center; margin-top: 20px; padding: 16px; background: rgba(0,0,0,0.2); border-radius: 12px;">
            <div style="font-size: 12px; color: #94a3b8;">Market at fair value. No DCA action needed.</div>
            <div style="font-size: 11px; color: #64748b; margin-top: 8px;">Wait for extreme valuation zones.</div>
        </div>
        ''')
    
    return textwrap.dedent(f'''
<div style="background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.1); border-left: 4px solid {border_color}; border-radius: 16px; padding: 24px; margin-bottom: 16px; box-shadow: {shadow};">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
        <span style="font-size: 11px; font-weight: 800; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.15em;">{timeframe}</span>
        <span style="padding: 6px 14px; border-radius: 20px; font-size: 11px; font-weight: 800; background: {badge_bg}; color: {badge_color}; border: 1px solid {badge_color}40;">{badge_text}</span>
    </div>
    <div style="text-align: center; margin: 20px 0;">
        <div style="font-size: 3rem; font-weight: 700; color: {zscore_color}; text-shadow: 0 0 30px {zscore_color};">{signal.valuation_zscore:.2f}</div>
        <div style="font-size: 14px; font-weight: 600; color: {zscore_color}; margin-top: 4px;">{signal.valuation_label}</div>
    </div>
    {details_html}
</div>
''')


def create_valuation_chart(df, zscore_med, zscore_long):
    """Create the main valuation chart."""
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.4, 0.3, 0.3],
        subplot_titles=("Bitcoin Price", "Medium-Term Valuation", "Long-Term Valuation")
    )
    
    # Price chart
    fig.add_trace(
        go.Scatter(
            x=df.index, y=df['Close'],
            mode='lines',
            name='BTC Price',
            line=dict(color='#22d3ee', width=1.5),
            hovertemplate='$%{y:,.0f}<extra></extra>'
        ),
        row=1, col=1
    )
    
    # Medium-term valuation with color gradient
    colors_med = [get_zscore_color(z) for z in zscore_med.fillna(0)]
    
    fig.add_trace(
        go.Scatter(
            x=zscore_med.index, y=zscore_med,
            mode='lines',
            name='Medium-Term Z',
            line=dict(color='#60a5fa', width=2),
            fill='tozeroy',
            fillcolor='rgba(96, 165, 250, 0.1)',
            hovertemplate='Z: %{y:.2f}<extra></extra>'
        ),
        row=2, col=1
    )
    
    # Long-term valuation
    fig.add_trace(
        go.Scatter(
            x=zscore_long.index, y=zscore_long,
            mode='lines',
            name='Long-Term Z',
            line=dict(color='#a78bfa', width=2),
            fill='tozeroy',
            fillcolor='rgba(167, 139, 250, 0.1)',
            hovertemplate='Z: %{y:.2f}<extra></extra>'
        ),
        row=3, col=1
    )
    
    # Add threshold lines for valuation charts
    for row in [2, 3]:
        # Buy zones
        fig.add_hline(y=-1.0, line=dict(color='#22d3ee', width=1, dash='dash'), row=row, col=1)
        fig.add_hline(y=-2.0, line=dict(color='#00ff88', width=1, dash='dash'), row=row, col=1)
        # Sell zones
        fig.add_hline(y=1.0, line=dict(color='#fbbf24', width=1, dash='dash'), row=row, col=1)
        fig.add_hline(y=2.0, line=dict(color='#ef4444', width=1, dash='dash'), row=row, col=1)
        # Zero line
        fig.add_hline(y=0, line=dict(color='#64748b', width=1), row=row, col=1)
        
        # Shaded regions
        fig.add_hrect(y0=-3, y1=-1.0, fillcolor="rgba(34, 211, 238, 0.1)", 
                      line_width=0, row=row, col=1)
        fig.add_hrect(y0=1.0, y1=3, fillcolor="rgba(249, 115, 22, 0.1)", 
                      line_width=0, row=row, col=1)
    
    # Update layout
    fig.update_layout(
        height=700,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=60, r=20, t=40, b=40),
        showlegend=False,
        hovermode='x unified',
    )
    
    # Update axes
    fig.update_xaxes(
        showgrid=True, gridcolor='rgba(255,255,255,0.05)',
        showline=True, linecolor='rgba(255,255,255,0.1)',
        tickfont=dict(color='#94a3b8', size=10)
    )
    
    fig.update_yaxes(
        showgrid=True, gridcolor='rgba(255,255,255,0.05)',
        showline=True, linecolor='rgba(255,255,255,0.1)',
        tickfont=dict(color='#94a3b8', size=10)
    )
    
    # Price axis
    fig.update_yaxes(type='log', title='Price (USD)', row=1, col=1)
    fig.update_yaxes(range=[-3, 3], title='Z-Score', row=2, col=1)
    fig.update_yaxes(range=[-3, 3], title='Z-Score', row=3, col=1)
    
    # Annotations
    fig.update_layout(
        annotations=[
            dict(text="AlphaNatt", xref="paper", yref="paper", x=0.5, y=0.5,
                 showarrow=False, font=dict(size=60, color='rgba(255,255,255,0.03)'))
        ]
    )
    
    return fig


def render_indicator_breakdown(indicators_df, latest_only=True):
    """Render indicator breakdown table."""
    if latest_only:
        latest = indicators_df.iloc[-1]
    else:
        latest = indicators_df.mean()
    
    # Sort by absolute value
    sorted_indicators = latest.dropna().sort_values()
    
    rows_html = ""
    for name, value in sorted_indicators.items():
        color = get_zscore_color(-value)  # Inverted for display
        display_name = name.replace('_Z', '').replace('_', ' ')
        rows_html += textwrap.dedent(f'''
        <div style="display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid rgba(255, 255, 255, 0.05);">
            <span style="font-size: 12px; color: #94a3b8;">{display_name}</span>
            <span style="font-size: 12px; font-weight: 700; color: {color};">{value:.2f}</span>
        </div>
        ''')
    
    return textwrap.dedent(f'''
<div style="background: rgba(0, 0, 0, 0.2); border-radius: 12px; padding: 16px; margin-top: 16px;">
    <div style="font-size: 11px; font-weight: 800; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 12px;">Indicator Breakdown</div>
    {rows_html}
</div>
''')


# =============================================================================
# MAIN APP
# =============================================================================

# Header
st.markdown("""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Bitcoin</span> DCA Tool</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>ML-Powered</span>
            </div>
        </div>
    </div>
    <div class="lorem-text">
        A sophisticated dollar-cost averaging tool that uses multi-indicator valuation analysis and machine learning 
        to optimize DCA timing and duration. Automatically adapts allocation periods based on market conditions.
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# Load data
with st.spinner("Loading valuation data..."):
    try:
        data = load_dca_data()
        df = data['df']
        signal_med = data['signal_med']
        signal_long = data['signal_long']
        zscore_med = data['zscore_med']
        zscore_long = data['zscore_long']
        indicators_med = data['indicators_med']
        indicators_long = data['indicators_long']
        
        current_price = df['Close'].iloc[-1]
        last_update = df.index[-1].strftime('%Y-%m-%d')
        
    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.markdown("""
        **Troubleshooting:**
        - The app tries multiple exchanges (Binance → BinanceUS → Kraken → Coinbase → Bybit)
        - If all fail, there may be a network issue
        - Try refreshing the page
        """)
        st.stop()

# Current Price Banner
st.markdown(f"""
<div style="display: flex; justify-content: center; margin-bottom: 24px;">
    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; padding: 16px 40px; text-align: center;">
        <div style="font-size: 11px; font-weight: 800; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.15em;">Bitcoin Price</div>
        <div style="font-size: 2.5rem; font-weight: 700; color: #22d3ee; text-shadow: 0 0 30px rgba(34, 211, 238, 0.5);">${current_price:,.0f}</div>
        <div style="font-size: 11px; color: #64748b;">Last Update: {last_update}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Signal Cards Row
col1, col2 = st.columns(2)

with col1:
    st.markdown(render_dca_card(signal_med, "Medium-Term Valuation", True), unsafe_allow_html=True)

with col2:
    st.markdown(render_dca_card(signal_long, "Long-Term Valuation", False), unsafe_allow_html=True)

# Main Chart
st.markdown("### 📊 Valuation History")
fig = create_valuation_chart(df, zscore_med, zscore_long)
st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

# Indicator Breakdowns
st.markdown("### 🔍 Indicator Breakdown")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**Medium-Term Components**")
    st.markdown(render_indicator_breakdown(indicators_med), unsafe_allow_html=True)

with col2:
    st.markdown("**Long-Term Components**")
    st.markdown(render_indicator_breakdown(indicators_long), unsafe_allow_html=True)

# Legend/Guide
st.markdown("---")
st.markdown("### 📖 How to Use This Tool")

st.markdown(textwrap.dedent("""
<div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: 16px;">
    <div style="background: rgba(34, 211, 238, 0.1); border: 1px solid rgba(34, 211, 238, 0.3); border-radius: 12px; padding: 20px;">
        <div style="font-size: 24px; margin-bottom: 8px;">🟢</div>
        <div style="font-size: 14px; font-weight: 700; color: #22d3ee; margin-bottom: 8px;">Buy Zone (Z < -1.0)</div>
        <div style="font-size: 12px; color: #94a3b8;">
            When Z-score drops below -1.0, Bitcoin is considered undervalued. 
            The tool recommends starting a DCA buy program with ML-optimized duration.
        </div>
    </div>
    
    <div style="background: rgba(148, 163, 184, 0.1); border: 1px solid rgba(148, 163, 184, 0.3); border-radius: 12px; padding: 20px;">
        <div style="font-size: 24px; margin-bottom: 8px;">⚪</div>
        <div style="font-size: 14px; font-weight: 700; color: #94a3b8; margin-bottom: 8px;">Fair Value (-1.0 < Z < 1.0)</div>
        <div style="font-size: 12px; color: #94a3b8;">
            No DCA action recommended. Market is fairly valued based on technical indicators.
            Wait for valuation to reach extreme zones.
        </div>
    </div>
    
    <div style="background: rgba(249, 115, 22, 0.1); border: 1px solid rgba(249, 115, 22, 0.3); border-radius: 12px; padding: 20px;">
        <div style="font-size: 24px; margin-bottom: 8px;">🔴</div>
        <div style="font-size: 14px; font-weight: 700; color: #f97316; margin-bottom: 8px;">Sell Zone (Z > 1.0)</div>
        <div style="font-size: 12px; color: #94a3b8;">
            When Z-score rises above 1.0, Bitcoin is considered overvalued.
            The tool recommends starting a DCA sell program to take profits.
        </div>
    </div>
</div>

<div style="margin-top: 24px; padding: 20px; background: rgba(139, 92, 246, 0.1); border: 1px solid rgba(139, 92, 246, 0.3); border-radius: 12px;">
    <div style="font-size: 14px; font-weight: 700; color: #a78bfa; margin-bottom: 12px;">🤖 ML-Powered Period Optimization</div>
    <div style="font-size: 12px; color: #94a3b8; line-height: 1.6;">
        The tool uses K-Nearest Neighbors (KNN) machine learning to find historically similar market conditions 
        and analyze which DCA periods performed best. It considers factors like Z-score level, momentum, 
        volatility, and price action to recommend optimal DCA duration. The period adapts in real-time as 
        market conditions change.
    </div>
</div>
"""), unsafe_allow_html=True)

# Footer
st.markdown("---")
st.caption(f"Updated: {datetime.now(timezone.utc).strftime('%H:%M UTC')} • Valuation based on 16+ technical indicators")