"""
AlphaNatt DCA Engine Dashboard
==============================
Multi-system valuation with ML-optimized DCA periods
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
from dca_tool import BitcoinDCATool, fetch_bitcoin_data, EquanimValuation, AdaptiveDCAManager

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="DCA Tool | AlphaNatt",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT BASE THEME ---
inject_custom_css()


# --- DATA LOADING ---
@st.cache_data(ttl=3600, show_spinner=False)
def load_valuation_data():
    """Load and cache the expensive valuation calculations."""
    df = fetch_bitcoin_data(days=1500)
    tool = BitcoinDCATool()
    tool.fit(df)
    return {
        'df': df,
        'zscore': tool.zscore,
        'systems': tool.systems,
        'confirmed_date': tool.get_confirmed_date(),
    }

def get_dca_signal(zscore_series, df, systems):
    """Get DCA signal (NOT cached - depends on persistent state)."""
    tool = BitcoinDCATool()
    tool.df = df
    tool.zscore = zscore_series
    tool.systems = systems
    tool.optimizer.fit(df, zscore_series)
    return tool.get_signal(), tool


# --- HEADER ---
st.markdown("""
<div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px;">
    <div>
        <h1 style="margin: 0; font-size: 2.2rem;">
            <span style="background: linear-gradient(135deg, #06b6d4, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Bitcoin</span> 
            DCA Tool
        </h1>
        <p style="color: #64748b; margin-top: 4px; font-size: 13px;">
            AlphaNatt DCA Engine • Multi-system valuation with ML-optimized periods
        </p>
    </div>
    <div style="background: linear-gradient(135deg, rgba(34, 211, 238, 0.2), rgba(168, 85, 247, 0.2)); 
                padding: 8px 16px; border-radius: 20px; border: 1px solid rgba(34, 211, 238, 0.3);">
        <span style="color: #22d3ee; font-size: 11px; font-weight: 700;">🤖 ML-POWERED</span>
    </div>
</div>
""", unsafe_allow_html=True)

st.divider()

# --- LOAD DATA ---
with st.spinner("Loading valuation data..."):
    try:
        # Load cached valuation data
        data = load_valuation_data()
        df = data['df']
        zscore = data['zscore']
        systems = data['systems']
        confirmed_date = data['confirmed_date']
        
        # Get DCA signal (not cached - uses persistent state)
        signal, tool = get_dca_signal(zscore, df, systems)
        
        # Use CONFIRMED close (yesterday's close, not today's incomplete candle)
        current_price = df['Close'].iloc[-2]  # Confirmed close
        prev_price = df['Close'].iloc[-3]     # Day before confirmed
        price_change = ((current_price / prev_price) - 1) * 100
    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.info("Trying exchanges: Binance → BinanceUS → Kraken → Bybit")
        st.stop()


# --- MAIN LAYOUT: Price + Signal Card ---
col_price, col_signal = st.columns([1, 2])

with col_price:
    st.markdown(f"""
    <div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.1); 
                border-radius: 16px; padding: 24px; text-align: center;">
        <div style="font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; 
                    letter-spacing: 0.1em; margin-bottom: 8px;">Bitcoin Price (Confirmed Close)</div>
        <div style="font-size: 2.5rem; font-weight: 700; color: #22d3ee; 
                    text-shadow: 0 0 30px rgba(34, 211, 238, 0.3);">${current_price:,.0f}</div>
        <div style="margin-top: 8px;">
            <span style="background: {'rgba(34, 211, 238, 0.2)' if price_change >= 0 else 'rgba(239, 68, 68, 0.2)'}; 
                        color: {'#22d3ee' if price_change >= 0 else '#ef4444'}; 
                        padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: 600;">
                {'▲' if price_change >= 0 else '▼'} {abs(price_change):.2f}%
            </span>
        </div>
        <div style="font-size: 11px; color: #64748b; margin-top: 12px;">{confirmed_date}</div>
    </div>
    """, unsafe_allow_html=True)

with col_signal:
    # Signal type styling
    if signal.signal_type == 'BUY':
        border_color = "#22d3ee"
        badge_text = "🟢 BUY ZONE" if signal.signal_status == 'START' else "📈 CONTINUE BUY"
        badge_bg = "rgba(34, 211, 238, 0.15)"
    elif signal.signal_type == 'SELL':
        border_color = "#f97316"
        badge_text = "🔴 SELL ZONE" if signal.signal_status == 'START' else "📉 CONTINUE SELL"
        badge_bg = "rgba(249, 115, 22, 0.15)"
    else:
        border_color = "#64748b"
        badge_text = "⚪ FAIR VALUE"
        badge_bg = "rgba(100, 116, 139, 0.15)"
    
    st.markdown(f"""
    <div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.1); 
                border-left: 4px solid {border_color}; border-radius: 16px; padding: 24px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <span style="font-size: 11px; font-weight: 700; color: #64748b; text-transform: uppercase; 
                        letter-spacing: 0.1em;">Valuation Signal</span>
            <span style="background: {badge_bg}; color: {border_color}; padding: 6px 14px; 
                        border-radius: 20px; font-size: 11px; font-weight: 700; 
                        border: 1px solid {border_color}40;">{badge_text}</span>
        </div>
        <div style="display: flex; align-items: center; gap: 40px;">
            <div style="text-align: center;">
                <div style="font-size: 3.5rem; font-weight: 700; color: {signal.color}; 
                            text-shadow: 0 0 40px {signal.color}40; line-height: 1;">{signal.zscore:.2f}</div>
                <div style="font-size: 14px; font-weight: 600; color: {signal.color}; margin-top: 8px;">{signal.label}</div>
            </div>
            <div style="flex: 1; padding-left: 20px; border-left: 1px solid rgba(255,255,255,0.1);">
                <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px;">
                    <div style="background: rgba(0,0,0,0.2); border-radius: 10px; padding: 12px; text-align: center;">
                        <div style="font-size: 11px; color: #64748b; margin-bottom: 4px;">Buy Threshold</div>
                        <div style="font-size: 18px; font-weight: 700; color: #22d3ee;">≤ -1.5</div>
                    </div>
                    <div style="background: rgba(0,0,0,0.2); border-radius: 10px; padding: 12px; text-align: center;">
                        <div style="font-size: 11px; color: #64748b; margin-bottom: 4px;">Sell Threshold</div>
                        <div style="font-size: 18px; font-weight: 700; color: #f97316;">≥ +1.5</div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- DCA DETAILS (only show if signal active) ---
if signal.signal_type != 'NONE':
    col_title, col_reset = st.columns([4, 1])
    with col_title:
        st.markdown("### 📊 DCA Status")
    with col_reset:
        if st.button("🔄 Reset DCA", help="Manually reset DCA state to start fresh"):
            tool.reset_dca()
            st.rerun()
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Days Elapsed", signal.days_elapsed)
    col2.metric("Today's Rate", f"{signal.daily_pct:.2f}%", help="Adaptive rate based on current conditions")
    col3.metric("Remaining Days", f"~{signal.remaining_days}", help="Estimated based on current rate")
    col4.metric("Total Allocated", f"{signal.pct_allocated:.1f}%")
    
    # Progress bar
    st.progress(min(1.0, signal.pct_allocated / 100))
    
    # Adaptive rate explanation
    st.markdown(f"""
    <div style="background: rgba(34, 211, 238, 0.08); border: 1px solid rgba(34, 211, 238, 0.2); 
                border-radius: 8px; padding: 12px; margin-top: 8px; margin-bottom: 16px;">
        <div style="font-size: 12px; color: #94a3b8;">
            <span style="color: #22d3ee; font-weight: 600;">🔄 Adaptive Rate:</span> 
            The daily allocation rate is recalculated each day based on current market conditions. 
            If the market crashes further, the rate may increase to capitalize on better prices.
            <span style="color: #64748b;">ML Confidence: {signal.confidence*100:.0f}%</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Late starter catch-up info
    if signal.pct_allocated > signal.daily_pct and signal.pct_allocated < 100:
        remaining_to_allocate = 100 - signal.pct_allocated
        st.markdown(f"""
        <div style="background: rgba(139, 92, 246, 0.1); border: 1px solid rgba(139, 92, 246, 0.3); 
                    border-radius: 12px; padding: 16px;">
            <div style="font-weight: 700; color: #a78bfa; margin-bottom: 8px;">🕐 Starting Late?</div>
            <div style="font-size: 13px; color: #94a3b8; line-height: 1.6;">
                Lump sum invest <span style="color: #c4b5fd; font-weight: 700;">{signal.pct_allocated:.1f}%</span> of your allocation 
                to match the current progress, then continue with 
                <span style="color: #c4b5fd; font-weight: 700;">{signal.daily_pct:.2f}%</span> daily allocations 
                for the remaining <span style="color: #c4b5fd; font-weight: 700;">~{signal.remaining_days}</span> days 
                ({remaining_to_allocate:.1f}% remaining).
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Show completion message
    if signal.signal_status == 'COMPLETE':
        st.success("✅ DCA Complete! 100% of allocation has been deployed. Waiting for signal to exit threshold zone before resetting.")


# --- MAIN CHART ---
st.markdown("### 📈 Valuation History")

# Create improved chart
fig = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.12,
    row_heights=[0.5, 0.5],
    subplot_titles=("", "")
)

# --- Row 1: Bitcoin Price ---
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

# Add price annotations
fig.add_annotation(
    x=0.01, y=0.98,
    xref='paper', yref='paper',
    text=f"<b>Bitcoin Price</b>",
    showarrow=False,
    font=dict(size=14, color='#94a3b8'),
    xanchor='left', yanchor='top'
)

# --- Row 2: Z-Score with gradient fill ---
# Create color-coded segments
zscore_values = zscore.values
dates = zscore.index

# Add the main z-score line
fig.add_trace(
    go.Scatter(
        x=dates, y=zscore_values,
        mode='lines',
        name='Z-Score',
        line=dict(color='#a78bfa', width=2),
        hovertemplate='Z: %{y:.2f}<extra></extra>'
    ),
    row=2, col=1
)

# Add fill to zero
fig.add_trace(
    go.Scatter(
        x=dates, y=zscore_values,
        fill='tozeroy',
        mode='none',
        fillcolor='rgba(167, 139, 250, 0.15)',
        showlegend=False,
        hoverinfo='skip'
    ),
    row=2, col=1
)

# Add zero line
fig.add_hline(y=0, line=dict(color='#64748b', width=1), row=2, col=1)

# Add threshold lines
fig.add_hline(y=-1.5, line=dict(color='#22d3ee', width=1.5, dash='dash'), row=2, col=1)
fig.add_hline(y=-2.0, line=dict(color='#00ff88', width=1, dash='dot'), row=2, col=1)
fig.add_hline(y=1.5, line=dict(color='#f97316', width=1.5, dash='dash'), row=2, col=1)
fig.add_hline(y=2.0, line=dict(color='#ef4444', width=1, dash='dot'), row=2, col=1)

# Shaded zones
fig.add_hrect(y0=-3, y1=-1.5, fillcolor="rgba(34, 211, 238, 0.08)", 
              line_width=0, row=2, col=1, annotation_text="BUY ZONE", 
              annotation_position="bottom left", 
              annotation=dict(font=dict(size=10, color='#22d3ee')))
fig.add_hrect(y0=1.5, y1=3, fillcolor="rgba(249, 115, 22, 0.08)", 
              line_width=0, row=2, col=1, annotation_text="SELL ZONE",
              annotation_position="top left",
              annotation=dict(font=dict(size=10, color='#f97316')))

# Add valuation label
fig.add_annotation(
    x=0.01, y=0.48,
    xref='paper', yref='paper',
    text=f"<b>Valuation Z-Score</b>",
    showarrow=False,
    font=dict(size=14, color='#94a3b8'),
    xanchor='left', yanchor='top'
)

# Current value marker
fig.add_trace(
    go.Scatter(
        x=[dates[-1]], y=[zscore_values[-1]],
        mode='markers+text',
        marker=dict(size=12, color=signal.color, symbol='circle',
                   line=dict(width=2, color='white')),
        text=[f'{zscore_values[-1]:.2f}'],
        textposition='top center',
        textfont=dict(size=12, color=signal.color, family='Arial Black'),
        showlegend=False,
        hoverinfo='skip'
    ),
    row=2, col=1
)

# Layout
fig.update_layout(
    height=550,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=60, r=40, t=20, b=40),
    showlegend=False,
    hovermode='x unified',
    hoverlabel=dict(bgcolor='rgba(30,41,59,0.95)', font_size=12),
)

# Axes styling
fig.update_xaxes(
    showgrid=True, gridcolor='rgba(255,255,255,0.03)',
    showline=True, linecolor='rgba(255,255,255,0.1)',
    tickfont=dict(size=10, color='#64748b'),
    row=1, col=1
)
fig.update_xaxes(
    showgrid=True, gridcolor='rgba(255,255,255,0.03)',
    showline=True, linecolor='rgba(255,255,255,0.1)',
    tickfont=dict(size=10, color='#64748b'),
    row=2, col=1
)

fig.update_yaxes(
    type='log',
    showgrid=True, gridcolor='rgba(255,255,255,0.03)',
    showline=True, linecolor='rgba(255,255,255,0.1)',
    tickfont=dict(size=10, color='#64748b'),
    tickprefix='$',
    row=1, col=1
)
fig.update_yaxes(
    range=[-3, 3],
    showgrid=True, gridcolor='rgba(255,255,255,0.03)',
    showline=True, linecolor='rgba(255,255,255,0.1)',
    tickfont=dict(size=10, color='#64748b'),
    tickvals=[-2, -1, 0, 1, 2],
    row=2, col=1
)

# Watermark
fig.add_annotation(
    x=0.99, y=0.02,
    xref='paper', yref='paper',
    text="AlphaNatt",
    showarrow=False,
    font=dict(size=12, color='rgba(255,255,255,0.15)'),
    xanchor='right', yanchor='bottom'
)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# --- SYSTEM BREAKDOWN ---
st.markdown("### 🔍 System Components")

# Get confirmed values (yesterday's close) and sort
latest_values = {name: series.iloc[-2] for name, series in systems.items()}
sorted_systems = sorted(latest_values.items(), key=lambda x: x[1])

cols = st.columns(5)
for i, (name, value) in enumerate(sorted_systems):
    _, color = EquanimValuation.get_label(value)
    with cols[i]:
        st.markdown(f"""
        <div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.1); 
                    border-radius: 12px; padding: 16px; text-align: center;">
            <div style="font-size: 11px; color: #64748b; margin-bottom: 8px;">{name}</div>
            <div style="font-size: 1.8rem; font-weight: 700; color: {color};">{value:.2f}</div>
        </div>
        """, unsafe_allow_html=True)


# --- GUIDE ---
st.divider()
st.markdown("### 📖 How It Works")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(f"""
    <div style="background: rgba(34, 211, 238, 0.08); border: 1px solid rgba(34, 211, 238, 0.3); 
                border-radius: 12px; padding: 20px; height: 100%;">
        <div style="font-size: 24px; margin-bottom: 8px;">🟢</div>
        <div style="font-weight: 700; color: #22d3ee; margin-bottom: 8px;">Buy Zone (Z ≤ -1.5)</div>
        <div style="font-size: 13px; color: #94a3b8; line-height: 1.5;">
            Start DCA accumulation. Rate adapts daily—if market crashes further, 
            rate increases to capitalize on better prices.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div style="background: rgba(100, 116, 139, 0.08); border: 1px solid rgba(100, 116, 139, 0.3); 
                border-radius: 12px; padding: 20px; height: 100%;">
        <div style="font-size: 24px; margin-bottom: 8px;">⚪</div>
        <div style="font-weight: 700; color: #94a3b8; margin-bottom: 8px;">Fair Value (-1.5 to +1.5)</div>
        <div style="font-size: 13px; color: #94a3b8; line-height: 1.5;">
            DCA pauses/ends. If active DCA exists, it completes and resets. 
            Wait for next extreme reading.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div style="background: rgba(249, 115, 22, 0.08); border: 1px solid rgba(249, 115, 22, 0.3); 
                border-radius: 12px; padding: 20px; height: 100%;">
        <div style="font-size: 24px; margin-bottom: 8px;">🔴</div>
        <div style="font-weight: 700; color: #f97316; margin-bottom: 8px;">Sell Zone (Z ≥ +1.5)</div>
        <div style="font-size: 13px; color: #94a3b8; line-height: 1.5;">
            Start DCA distribution. Rate adapts daily—if market pumps further, 
            rate increases to take profits at better prices.
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown(f"""
<div style="margin-top: 20px; padding: 20px; background: rgba(139, 92, 246, 0.08); 
            border: 1px solid rgba(139, 92, 246, 0.3); border-radius: 12px;">
    <div style="font-weight: 700; color: #a78bfa; margin-bottom: 8px;">🔄 Adaptive DCA Engine</div>
    <div style="font-size: 13px; color: #94a3b8; line-height: 1.6;">
        <b>How it works:</b> Each day, the ML optimizer analyzes current market conditions and recommends 
        an optimal deployment period. The daily allocation rate = remaining allocation ÷ optimal period.
        <br><br>
        <b>DCA ends when:</b> Either 100% is allocated, OR the z-score exits the threshold zone (whichever comes first).
        State persists between sessions so you never lose track of your progress.
    </div>
</div>
""", unsafe_allow_html=True)


# --- FOOTER ---
st.divider()
st.caption(f"Updated: {datetime.now(timezone.utc).strftime('%H:%M UTC')} • AlphaNatt DCA Engine v1.0")