"""
Bitcoin DCA Tool Dashboard
==========================
Uses native Streamlit components for reliable rendering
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
from dca_tool import BitcoinDCATool, fetch_bitcoin_data, MultiSystemValuation

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="DCA Tool | COCKPIT",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT BASE THEME ---
inject_custom_css()

# --- CUSTOM CSS (minimal) ---
st.markdown("""
<style>
    .big-number {
        font-size: 3.5rem;
        font-weight: 700;
        line-height: 1;
    }
    .valuation-label {
        font-size: 1rem;
        font-weight: 600;
        margin-top: 8px;
    }
    .signal-box {
        padding: 20px;
        border-radius: 12px;
        text-align: center;
    }
    .signal-badge {
        display: inline-block;
        padding: 8px 16px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)


# --- DATA LOADING ---
@st.cache_data(ttl=3600, show_spinner=False)
def load_data():
    df = fetch_bitcoin_data(days=1500)
    tool = BitcoinDCATool()
    tool.fit(df)
    signal_med, signal_long = tool.get_signals()
    return {
        'df': df,
        'signal_med': signal_med,
        'signal_long': signal_long,
        'zscore_med': tool.zscore_med,
        'zscore_long': tool.zscore_long,
        'systems_med': tool.systems_med,
        'systems_long': tool.systems_long,
    }


# --- HEADER ---
st.markdown("""
<div style="margin-bottom: 20px;">
    <h1 style="margin: 0; font-size: 2.5rem;">
        <span style="background: linear-gradient(135deg, #06b6d4, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Bitcoin</span> 
        DCA Tool
    </h1>
    <p style="color: #94a3b8; margin-top: 8px; font-size: 14px;">
        Multi-system valuation with ML-optimized DCA periods • Based on VALOREM methodology
    </p>
</div>
""", unsafe_allow_html=True)

st.divider()

# --- LOAD DATA ---
with st.spinner("Loading valuation data..."):
    try:
        data = load_data()
        df = data['df']
        signal_med = data['signal_med']
        signal_long = data['signal_long']
        zscore_med = data['zscore_med']
        zscore_long = data['zscore_long']
        systems_med = data['systems_med']
        systems_long = data['systems_long']
        
        current_price = df['Close'].iloc[-1]
        last_date = df.index[-1].strftime('%Y-%m-%d')
    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.info("Trying exchanges: Binance → BinanceUS → Kraken → Bybit")
        st.stop()


# --- PRICE DISPLAY ---
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.metric(
        label="Bitcoin Price",
        value=f"${current_price:,.0f}",
        delta=f"{((current_price / df['Close'].iloc[-2]) - 1) * 100:.2f}%"
    )
    st.caption(f"Last Update: {last_date}")


# --- SIGNAL CARDS ---
st.markdown("### 📊 Valuation Signals")

def render_signal_card(signal, title):
    """Render a signal card using native Streamlit components."""
    
    # Signal type styling
    if signal.signal_type == 'BUY':
        border_color = "#22d3ee"
        badge_text = "🟢 BUY ZONE" if signal.signal_status == 'START' else "📈 CONTINUE BUY"
    elif signal.signal_type == 'SELL':
        border_color = "#f97316"
        badge_text = "🔴 SELL ZONE" if signal.signal_status == 'START' else "📉 CONTINUE SELL"
    else:
        border_color = "#64748b"
        badge_text = "⚪ NO SIGNAL"
    
    # Container
    with st.container():
        st.markdown(f"""
        <div style="border: 1px solid {border_color}40; border-left: 4px solid {border_color}; 
                    border-radius: 12px; padding: 20px; background: rgba(255,255,255,0.02);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
                <span style="font-size: 12px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.1em;">{title}</span>
                <span style="background: {border_color}20; color: {border_color}; padding: 6px 12px; border-radius: 20px; font-size: 11px; font-weight: 700;">{badge_text}</span>
            </div>
            <div style="text-align: center; padding: 20px 0;">
                <div class="big-number" style="color: {signal.color};">{signal.zscore:.2f}</div>
                <div class="valuation-label" style="color: {signal.color};">{signal.label}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # DCA details (native Streamlit)
        if signal.signal_type != 'NONE':
            st.progress(min(1.0, signal.pct_allocated / 100))
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Days Left", signal.remaining_days)
            c2.metric("Today's %", f"{signal.daily_pct:.1f}%")
            c3.metric("Allocated", f"{signal.pct_allocated:.1f}%")
            
            # Late starter info
            with st.expander("🕐 Starting Today?"):
                st.write(f"**Recommended Period:** {signal.late_start_days} days")
                st.write(f"**Daily Allocation:** {signal.late_start_pct:.2f}%")
                st.write(f"**ML Confidence:** {signal.confidence*100:.0f}%")
        else:
            st.info("Market at fair value. Wait for valuation extremes.")
            c1, c2 = st.columns(2)
            c1.markdown(f"**Buy Zone:** Z < -0.5")
            c2.markdown(f"**Sell Zone:** Z > 0.5")


col1, col2 = st.columns(2)

with col1:
    render_signal_card(signal_med, "MEDIUM-TERM VALUATION")

with col2:
    render_signal_card(signal_long, "LONG-TERM VALUATION")


# --- VALUATION CHART ---
st.markdown("### 📈 Valuation History")

fig = make_subplots(
    rows=3, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.08,
    row_heights=[0.4, 0.3, 0.3],
    subplot_titles=("Bitcoin Price (Log)", "Medium-Term Z-Score", "Long-Term Z-Score")
)

# Price
fig.add_trace(
    go.Scatter(x=df.index, y=df['Close'], mode='lines', name='BTC',
               line=dict(color='#22d3ee', width=1.5)),
    row=1, col=1
)

# Medium-term Z-score with fill
fig.add_trace(
    go.Scatter(x=zscore_med.index, y=zscore_med, mode='lines', name='Medium Z',
               line=dict(color='#60a5fa', width=2),
               fill='tozeroy', fillcolor='rgba(96, 165, 250, 0.1)'),
    row=2, col=1
)

# Long-term Z-score with fill
fig.add_trace(
    go.Scatter(x=zscore_long.index, y=zscore_long, mode='lines', name='Long Z',
               line=dict(color='#a78bfa', width=2),
               fill='tozeroy', fillcolor='rgba(167, 139, 250, 0.1)'),
    row=3, col=1
)

# Threshold lines
for row in [2, 3]:
    fig.add_hline(y=-1.5, line=dict(color='#22d3ee', width=1, dash='dash'), row=row, col=1)
    fig.add_hline(y=-0.5, line=dict(color='#60a5fa', width=1, dash='dot'), row=row, col=1)
    fig.add_hline(y=0, line=dict(color='#64748b', width=1), row=row, col=1)
    fig.add_hline(y=0.5, line=dict(color='#fbbf24', width=1, dash='dot'), row=row, col=1)
    fig.add_hline(y=1.5, line=dict(color='#f97316', width=1, dash='dash'), row=row, col=1)
    
    # Shaded zones
    fig.add_hrect(y0=-3, y1=-0.5, fillcolor="rgba(34, 211, 238, 0.05)", line_width=0, row=row, col=1)
    fig.add_hrect(y0=0.5, y1=3, fillcolor="rgba(249, 115, 22, 0.05)", line_width=0, row=row, col=1)

fig.update_layout(
    height=650,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=60, r=20, t=40, b=40),
    showlegend=False,
    hovermode='x unified',
)

fig.update_xaxes(showgrid=True, gridcolor='rgba(255,255,255,0.05)')
fig.update_yaxes(showgrid=True, gridcolor='rgba(255,255,255,0.05)')
fig.update_yaxes(type='log', row=1, col=1)
fig.update_yaxes(range=[-3, 3], row=2, col=1)
fig.update_yaxes(range=[-3, 3], row=3, col=1)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# --- SYSTEM BREAKDOWN ---
st.markdown("### 🔍 Valuation Systems Breakdown")

def show_systems(systems, title):
    st.markdown(f"**{title}**")
    
    # Get latest values
    latest = {name: series.iloc[-1] for name, series in systems.items()}
    sorted_systems = sorted(latest.items(), key=lambda x: x[1])
    
    for name, value in sorted_systems:
        _, color = MultiSystemValuation.get_label(value)
        
        # Create a simple bar representation
        col1, col2, col3 = st.columns([3, 1, 6])
        col1.markdown(f"<span style='color: #94a3b8;'>{name}</span>", unsafe_allow_html=True)
        col2.markdown(f"<span style='color: {color}; font-weight: 700;'>{value:.2f}</span>", unsafe_allow_html=True)
        
        # Visual bar
        normalized = (value + 3) / 6  # Normalize -3 to 3 → 0 to 1
        col3.progress(max(0, min(1, normalized)))

col1, col2 = st.columns(2)

with col1:
    show_systems(systems_med, "Medium-Term Components")

with col2:
    show_systems(systems_long, "Long-Term Components")


# --- GUIDE ---
st.divider()
st.markdown("### 📖 How It Works")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div style="background: rgba(34, 211, 238, 0.1); border: 1px solid rgba(34, 211, 238, 0.3); border-radius: 12px; padding: 20px; height: 100%;">
        <div style="font-size: 24px; margin-bottom: 8px;">🟢</div>
        <div style="font-weight: 700; color: #22d3ee; margin-bottom: 8px;">Buy Zone (Z < -0.5)</div>
        <div style="font-size: 13px; color: #94a3b8;">
            Start DCA buying when valuation drops below -0.5. 
            ML optimizes the accumulation period.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div style="background: rgba(148, 163, 184, 0.1); border: 1px solid rgba(148, 163, 184, 0.3); border-radius: 12px; padding: 20px; height: 100%;">
        <div style="font-size: 24px; margin-bottom: 8px;">⚪</div>
        <div style="font-weight: 700; color: #94a3b8; margin-bottom: 8px;">Fair Value (-0.5 to 0.5)</div>
        <div style="font-size: 13px; color: #94a3b8;">
            No action recommended. Market is fairly valued. 
            Wait for extreme readings.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div style="background: rgba(249, 115, 22, 0.1); border: 1px solid rgba(249, 115, 22, 0.3); border-radius: 12px; padding: 20px; height: 100%;">
        <div style="font-size: 24px; margin-bottom: 8px;">🔴</div>
        <div style="font-weight: 700; color: #f97316; margin-bottom: 8px;">Sell Zone (Z > 0.5)</div>
        <div style="font-size: 13px; color: #94a3b8;">
            Start DCA selling when valuation rises above 0.5. 
            Take profits systematically.
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<div style="margin-top: 20px; padding: 20px; background: rgba(139, 92, 246, 0.1); border: 1px solid rgba(139, 92, 246, 0.3); border-radius: 12px;">
    <div style="font-weight: 700; color: #a78bfa; margin-bottom: 8px;">🤖 Multi-System Valuation (VALOREM-style)</div>
    <div style="font-size: 13px; color: #94a3b8;">
        Averages 5 independent valuation systems: Price Deviation, Momentum Oscillator, 
        Trend Strength, Volatility-Adjusted, and Weekly RSI. ML (KNN) finds historically 
        similar conditions to optimize DCA duration.
    </div>
</div>
""", unsafe_allow_html=True)


# --- FOOTER ---
st.divider()
st.caption(f"Updated: {datetime.now(timezone.utc).strftime('%H:%M UTC')} • 5-System Valuation Composite")