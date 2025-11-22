import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="TPAS | AlphaNatt",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_custom_css()

# --- ULTRAMODERN QUANTUM-FINANCE UI ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Oswald:wght@200;400;600&family=JetBrains+Mono:wght@300;500;700&family=Bebas+Neue&display=swap');
    
    /* Global Theme - Quantum Finance Aesthetic */
    .main { 
        background: radial-gradient(ellipse at 20% 0%, rgba(120, 119, 198, 0.1) 0%, transparent 50%),
                    radial-gradient(ellipse at 80% 100%, rgba(255, 119, 198, 0.05) 0%, transparent 50%),
                    radial-gradient(ellipse at 50% 50%, rgba(0, 212, 255, 0.02) 0%, transparent 70%),
                    linear-gradient(180deg, #0a0a0a 0%, #050505 100%);
        min-height: 100vh;
        position: relative;
    }
    
    /* Quantum Grid Overlay */
    .main::before {
        content: '';
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        background-image: 
            linear-gradient(rgba(0, 255, 200, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(0, 255, 200, 0.03) 1px, transparent 1px);
        background-size: 100px 100px;
        pointer-events: none;
        animation: grid-flow 20s linear infinite;
        z-index: -1;
    }
    
    @keyframes grid-flow {
        0% { transform: translate(0, 0); }
        100% { transform: translate(100px, 100px); }
    }
    
    /* Floating Particles Effect */
    @keyframes float-up {
        0% { transform: translateY(100vh) scale(0); opacity: 0; }
        10% { opacity: 1; }
        90% { opacity: 1; }
        100% { transform: translateY(-100vh) scale(1); opacity: 0; }
    }
    
    .particle {
        position: fixed;
        width: 2px;
        height: 2px;
        background: radial-gradient(circle, rgba(0, 255, 200, 0.8), transparent);
        border-radius: 50%;
        pointer-events: none;
        animation: float-up 10s linear infinite;
    }
    
    /* Header - Brutalist Typography meets Luxury */
    .quantum-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        padding: 2rem 0;
        margin-bottom: 3rem;
        position: relative;
    }
    
    .system-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 9px;
        font-weight: 300;
        letter-spacing: 3px;
        text-transform: uppercase;
        color: rgba(0, 255, 200, 0.7);
        padding: 8px 16px;
        border: 1px solid rgba(0, 255, 200, 0.2);
        background: linear-gradient(135deg, rgba(0, 255, 200, 0.05), transparent);
        backdrop-filter: blur(10px);
        position: relative;
        overflow: hidden;
    }
    
    .system-badge::before {
        content: '';
        position: absolute;
        top: 0; left: -100%;
        width: 100%; height: 100%;
        background: linear-gradient(90deg, transparent, rgba(0, 255, 200, 0.3), transparent);
        animation: scan 3s infinite;
    }
    
    @keyframes scan {
        0% { left: -100%; }
        100% { left: 100%; }
    }
    
    .main-title-quantum {
        font-family: 'Bebas Neue', sans-serif;
        font-size: clamp(48px, 6vw, 88px);
        font-weight: 400;
        line-height: 0.9;
        letter-spacing: -2px;
        background: linear-gradient(45deg, 
            #00FFC8 0%, 
            #00D4FF 25%, 
            #FF00F5 50%, 
            #FFD700 75%, 
            #00FFC8 100%);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: gradient-shift 4s ease infinite;
        filter: drop-shadow(0 0 30px rgba(0, 255, 200, 0.3));
    }
    
    @keyframes gradient-shift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    .status-module {
        text-align: right;
        position: relative;
    }
    
    .live-indicator {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 10px 20px;
        background: rgba(255, 20, 147, 0.1);
        border: 1px solid rgba(255, 20, 147, 0.3);
        backdrop-filter: blur(20px);
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 500;
        color: #FF1493;
        text-transform: uppercase;
        letter-spacing: 1px;
        position: relative;
        overflow: hidden;
    }
    
    .pulse-dot {
        width: 8px; height: 8px;
        background: #FF1493;
        border-radius: 50%;
        animation: pulse-glow 2s infinite;
    }
    
    @keyframes pulse-glow {
        0%, 100% { box-shadow: 0 0 20px rgba(255, 20, 147, 0.8); }
        50% { box-shadow: 0 0 40px rgba(255, 20, 147, 1); }
    }
    
    .timestamp {
        font-family: 'JetBrains Mono', monospace;
        font-size: 9px;
        color: rgba(255, 255, 255, 0.3);
        letter-spacing: 1px;
        margin-top: 8px;
    }
    
    /* Metrics Cards - Glassmorphic Luxury */
    .metrics-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 20px;
        margin: 3rem 0;
        position: relative;
    }
    
    .metric-module {
        background: linear-gradient(135deg, 
            rgba(255, 255, 255, 0.02) 0%, 
            rgba(255, 255, 255, 0.05) 100%);
        backdrop-filter: blur(40px) saturate(1.5);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 24px;
        position: relative;
        overflow: hidden;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        transform-style: preserve-3d;
        perspective: 1000px;
    }
    
    .metric-module::before {
        content: '';
        position: absolute;
        top: 0; left: 0;
        width: 100%; height: 100%;
        background: linear-gradient(45deg, transparent 30%, rgba(255, 255, 255, 0.05) 50%, transparent 70%);
        transform: translateX(-100%);
        transition: transform 0.6s;
    }
    
    .metric-module:hover::before {
        transform: translateX(100%);
    }
    
    .metric-module:hover {
        transform: translateY(-5px) rotateX(5deg);
        border-color: rgba(0, 255, 200, 0.3);
        box-shadow: 
            0 20px 40px rgba(0, 0, 0, 0.3),
            0 10px 20px rgba(0, 255, 200, 0.1),
            inset 0 0 60px rgba(0, 255, 200, 0.05);
    }
    
    .metric-label-quantum {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 300;
        color: rgba(0, 255, 200, 0.6);
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 12px;
    }
    
    .metric-value-quantum {
        font-family: 'Oswald', sans-serif;
        font-size: 42px;
        font-weight: 600;
        line-height: 1;
        margin: 8px 0;
        position: relative;
    }
    
    .metric-value-quantum.profit {
        background: linear-gradient(135deg, #00FFC8, #00D4FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 20px rgba(0, 255, 200, 0.4));
    }
    
    .metric-value-quantum.risk {
        color: rgba(255, 255, 255, 0.9);
    }
    
    .metric-value-quantum.loss {
        background: linear-gradient(135deg, #FF1493, #FF00F5);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 20px rgba(255, 20, 147, 0.4));
    }
    
    .metric-delta {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        color: rgba(255, 255, 255, 0.4);
        margin-top: 8px;
    }
    
    /* Signal Card - Special Treatment */
    .signal-module {
        grid-column: span 2;
        background: linear-gradient(135deg,
            rgba(138, 43, 226, 0.1) 0%,
            rgba(0, 255, 200, 0.05) 50%,
            rgba(255, 20, 147, 0.1) 100%);
        backdrop-filter: blur(40px) saturate(2);
        border: 2px solid transparent;
        background-clip: padding-box;
        position: relative;
    }
    
    .signal-module::before {
        content: '';
        position: absolute;
        top: -2px; left: -2px;
        right: -2px; bottom: -2px;
        background: linear-gradient(45deg,
            #00FFC8, #00D4FF, #FF00F5, #FFD700);
        border-radius: inherit;
        z-index: -1;
        opacity: 0.5;
        animation: border-rotate 4s linear infinite;
    }
    
    @keyframes border-rotate {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    .signal-value {
        font-family: 'Bebas Neue', sans-serif;
        font-size: 56px;
        letter-spacing: 2px;
        animation: signal-pulse 2s ease-in-out infinite;
    }
    
    @keyframes signal-pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.8; transform: scale(1.02); }
    }
    
    .signal-value.momentum { color: #00FFC8; text-shadow: 0 0 30px rgba(0, 255, 200, 0.5); }
    .signal-value.tactical { color: #FF00F5; text-shadow: 0 0 30px rgba(255, 0, 245, 0.5); }
    .signal-value.neutral { color: #FFD700; text-shadow: 0 0 30px rgba(255, 215, 0, 0.5); }
    
    .signal-desc {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 3px;
        color: rgba(255, 255, 255, 0.5);
        margin-top: 8px;
    }
    
    /* Chart Container - Holographic Effect */
    .chart-container {
        background: linear-gradient(135deg, 
            rgba(138, 43, 226, 0.03) 0%,
            rgba(0, 0, 0, 0) 50%,
            rgba(0, 255, 200, 0.03) 100%);
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        padding: 20px;
        margin: 3rem 0;
        position: relative;
        overflow: hidden;
    }
    
    .chart-container::before {
        content: '';
        position: absolute;
        top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: conic-gradient(
            from 0deg at 50% 50%,
            transparent 0deg,
            rgba(0, 255, 200, 0.1) 60deg,
            transparent 120deg,
            rgba(255, 0, 245, 0.1) 180deg,
            transparent 240deg,
            rgba(0, 212, 255, 0.1) 300deg,
            transparent 360deg
        );
        animation: rotate-slow 30s linear infinite;
    }
    
    @keyframes rotate-slow {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* Performance Stats Strip */
    .stats-strip {
        display: flex;
        justify-content: space-around;
        padding: 20px;
        background: rgba(0, 0, 0, 0.5);
        backdrop-filter: blur(30px);
        border-top: 1px solid rgba(0, 255, 200, 0.2);
        margin-top: 3rem;
    }
    
    .stat-item {
        text-align: center;
    }
    
    .stat-value {
        font-family: 'Oswald', sans-serif;
        font-size: 24px;
        font-weight: 400;
        color: rgba(255, 255, 255, 0.9);
    }
    
    .stat-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 9px;
        text-transform: uppercase;
        letter-spacing: 2px;
        color: rgba(0, 255, 200, 0.5);
        margin-top: 4px;
    }
    
    /* Responsive Adjustments */
    @media (max-width: 768px) {
        .metrics-grid {
            grid-template-columns: 1fr;
        }
        .signal-module {
            grid-column: span 1;
        }
        .quantum-header {
            flex-direction: column;
            gap: 20px;
        }
    }
    
    /* Loading Animation */
    @keyframes quantum-load {
        0% { opacity: 0; transform: translateY(30px) scale(0.9); }
        100% { opacity: 1; transform: translateY(0) scale(1); }
    }
    
    .metric-module, .chart-container {
        animation: quantum-load 0.8s cubic-bezier(0.4, 0, 0.2, 1) forwards;
    }
    
    .metric-module:nth-child(1) { animation-delay: 0.1s; }
    .metric-module:nth-child(2) { animation-delay: 0.2s; }
    .metric-module:nth-child(3) { animation-delay: 0.3s; }
    .metric-module:nth-child(4) { animation-delay: 0.4s; }
    .metric-module:nth-child(5) { animation-delay: 0.5s; }
    .metric-module:nth-child(6) { animation-delay: 0.6s; }
    .chart-container { animation-delay: 0.7s; }
</style>

<!-- Particle Effects -->
<div class="particle" style="left: 10%; animation-delay: 0s;"></div>
<div class="particle" style="left: 30%; animation-delay: 2s;"></div>
<div class="particle" style="left: 50%; animation-delay: 4s;"></div>
<div class="particle" style="left: 70%; animation-delay: 6s;"></div>
<div class="particle" style="left: 90%; animation-delay: 8s;"></div>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=60)
def load_data():
    try:
        df = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', CSV_FILE), index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            start_sys = df['System_Equity'].iloc[0]
            start_btc = df['BTC_Equity'].iloc[0]
            
            if start_sys > 0.000001:
                df['System_Equity'] = df['System_Equity'] / start_sys
            
            if start_btc > 0.000001:
                df['BTC_Equity'] = df['BTC_Equity'] / start_btc
        return df
    except: return pd.DataFrame()

def calc_metrics(s):
    if s.empty: return 0,0,0,0,0
    net = (s.iloc[-1] - 1) * 100
    daily = s.pct_change().dropna()
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    neg = daily[daily<0]
    sortino = (daily.mean() / neg.std()) * np.sqrt(365) if neg.std() != 0 else 0
    dd = (s - s.cummax()) / s.cummax()
    mdd = dd.min() * 100
    pos, neg_sum = daily[daily>0].sum(), abs(daily[daily<0].sum())
    omega = pos/neg_sum if neg_sum!=0 else 0
    return net, sharpe, sortino, omega, mdd

# --- MAIN APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    # Signal Processing
    raw_state = df['State'].iloc[-1]
    
    if pd.isna(raw_state) or raw_state is None:
        raw_state = "CASH"
        sys_desc, sig_class = "NEUTRAL", "neutral"
    elif "MDS" in str(raw_state): 
        sys_desc, sig_class = "MOMENTUM", "momentum"
    elif "MRS" in str(raw_state): 
        sys_desc, sig_class = "TACTICAL", "tactical"
    else: 
        sys_desc, sig_class = "NEUTRAL", "neutral"
    
    try:
        last_update = df.index[-1].strftime('%Y-%m-%d %H:%M')
    except:
        last_update = str(df.index[-1])[:16]

    # --- HEADER ---
    st.markdown(f"""
    <div class="quantum-header">
        <div>
            <div class="system-badge">Adaptive Quantitative Engine v2.0</div>
            <div class="main-title-quantum">TWO-PHASE<br>ADAPTIVE SYSTEM</div>
        </div>
        <div class="status-module">
            <div class="live-indicator">
                <div class="pulse-dot"></div>
                <span>LIVE EXECUTION</span>
            </div>
            <div class="timestamp">UPDATED: {last_update} UTC</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- METRICS GRID ---
    st.markdown(f"""
    <div class="metrics-grid">
        <div class="metric-module">
            <div class="metric-label-quantum">Net Profit</div>
            <div class="metric-value-quantum profit">{sys_ret:,.0f}%</div>
            <div class="metric-delta">vs BTC {btc_ret:+,.0f}%</div>
        </div>
        <div class="metric-module">
            <div class="metric-label-quantum">Sharpe Ratio</div>
            <div class="metric-value-quantum risk">{sys_shrp:.2f}</div>
            <div class="metric-delta">Risk Adjusted</div>
        </div>
        <div class="metric-module">
            <div class="metric-label-quantum">Sortino Ratio</div>
            <div class="metric-value-quantum risk">{sys_sort:.2f}</div>
            <div class="metric-delta">Downside Protection</div>
        </div>
        <div class="metric-module">
            <div class="metric-label-quantum">Omega Ratio</div>
            <div class="metric-value-quantum risk">{sys_omega:.2f}</div>
            <div class="metric-delta">Win/Loss Magnitude</div>
        </div>
        <div class="metric-module">
            <div class="metric-label-quantum">Max Drawdown</div>
            <div class="metric-value-quantum loss">{sys_dd:.1f}%</div>
            <div class="metric-delta">Peak to Valley</div>
        </div>
        <div class="metric-module signal-module">
            <div class="metric-label-quantum">Current Signal</div>
            <div class="signal-value {sig_class}">{raw_state}</div>
            <div class="signal-desc">{sys_desc} PHASE ACTIVE</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- ADVANCED CHART ---
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # Add gradient fill under TPAS line
    fig.add_trace(go.Scatter(
        x=dates, y=vals,
        fill='tozeroy',
        fillcolor='rgba(0, 255, 200, 0.05)',
        line=dict(width=0),
        showlegend=False,
        hoverinfo='skip'
    ))

    # TPAS main line with glow effect
    for i in range(1, 8):
        width = 3 + (i * 0.8)
        opacity = 0.15 - (i * 0.02)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#00FFC8', width=width), 
            opacity=opacity, hoverinfo='skip', showlegend=False
        ))

    # Core TPAS line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#00FFC8', width=3),
        text=df['State'],
        hovertemplate='<b style="color:#00FFC8">TPAS: %{y:.2f}x</b><br>'+
                      '<span style="color:#888">Signal:</span> '+
                      '<span style="color:#fff;font-family:monospace">%{text}</span>'+
                      '<extra></extra>'
    ))

    # BTC benchmark
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='rgba(255, 255, 255, 0.2)', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    # Layout with dark theme
    fig.update_layout(
        height=500,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=80, t=40, b=60),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            title=dict(
                text="TIME HORIZON",
                font=dict(family='JetBrains Mono', size=10, color='rgba(0, 255, 200, 0.5)')
            ),
            showgrid=True,
            gridcolor='rgba(255, 255, 255, 0.03)',
            gridwidth=1,
            zeroline=False,
            color='rgba(255, 255, 255, 0.3)',
            tickfont=dict(family='JetBrains Mono', size=10)
        ),
        yaxis=dict(
            title=dict(
                text="LOGARITHMIC EQUITY",
                font=dict(family='JetBrains Mono', size=10, color='rgba(0, 255, 200, 0.5)')
            ),
            type='log',
            showgrid=True,
            gridcolor='rgba(255, 255, 255, 0.03)',
            gridwidth=1,
            zeroline=False,
            color='rgba(255, 255, 255, 0.3)',
            tickfont=dict(family='JetBrains Mono', size=10),
            tickvals=[1, 10, 100, 1000, 10000],
            ticktext=["1x", "10x", "100x", "1,000x", "10,000x"]
        )
    )
    
    # End labels
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_x, y=last_sys,
        text=f" TPAS<br> {last_sys:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=10,
        font=dict(family="Oswald", size=14, color="#00FFC8"),
        align="left"
    )
    
    fig.add_annotation(
        x=last_x, y=last_btc,
        text=f" BTC<br> {last_btc:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=10,
        font=dict(family="Oswald", size=12, color="rgba(255, 255, 255, 0.3)"),
        align="left"
    )
    
    # Hover styling
    fig.update_layout(
        hoverlabel=dict(
            bgcolor="rgba(0, 0, 0, 0.9)",
            bordercolor="rgba(0, 255, 200, 0.3)",
            font_family="JetBrains Mono",
            font_size=12
        )
    )
    
    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # --- PERFORMANCE STATS STRIP ---
    # Calculate additional metrics
    total_days = (df.index[-1] - df.index[0]).days
    annual_return = (sys_ret / (total_days / 365))
    win_rate = (df['System_Equity'].pct_change() > 0).mean() * 100
    
    st.markdown(f"""
    <div class="stats-strip">
        <div class="stat-item">
            <div class="stat-value">{total_days:,}</div>
            <div class="stat-label">Trading Days</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">{annual_return:.1f}%</div>
            <div class="stat-label">Annual Return</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">{win_rate:.1f}%</div>
            <div class="stat-label">Win Rate</div>
        </div>
        <div class="stat-item">
            <div class="stat-value">{df['System_Equity'].iloc[-1]:.1f}x</div>
            <div class="stat-label">Total Multiple</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
else:
    st.error("⚠️ Data unavailable. Check connection to data source.")