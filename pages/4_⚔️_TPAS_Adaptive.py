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

# --- MODERNIZED QUANTUM-FINANCE UI ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@300;400;500&display=swap');
    
    /* === GLOBAL RESET & BASE === */
    * {
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
    }
    
    .main { 
        background: #0A0A0F;
        min-height: 100vh;
        padding: 2rem 3rem;
        position: relative;
        overflow-x: hidden;
    }
    
    /* === ANIMATED BACKGROUND MESH === */
    .main::before {
        content: '';
        position: fixed;
        top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: 
            radial-gradient(circle at 20% 20%, rgba(0, 255, 200, 0.08) 0%, transparent 50%),
            radial-gradient(circle at 80% 80%, rgba(138, 43, 226, 0.06) 0%, transparent 50%),
            radial-gradient(circle at 50% 50%, rgba(255, 20, 147, 0.04) 0%, transparent 60%);
        animation: mesh-move 20s ease-in-out infinite;
        pointer-events: none;
        z-index: 0;
    }
    
    @keyframes mesh-move {
        0%, 100% { transform: translate(0, 0) rotate(0deg); }
        33% { transform: translate(5%, -5%) rotate(120deg); }
        66% { transform: translate(-5%, 5%) rotate(240deg); }
    }
    
    /* === SUBTLE GRID === */
    .main::after {
        content: '';
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        background-image: 
            linear-gradient(rgba(255, 255, 255, 0.01) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255, 255, 255, 0.01) 1px, transparent 1px);
        background-size: 80px 80px;
        pointer-events: none;
        z-index: 0;
        opacity: 0.5;
    }
    
    /* All content above background */
    .main > div {
        position: relative;
        z-index: 1;
    }
    
    /* === HEADER SECTION === */
    .quantum-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 3rem;
        gap: 2rem;
    }
    
    .header-left {
        flex: 1;
    }
    
    .system-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 400;
        letter-spacing: 2.5px;
        text-transform: uppercase;
        color: rgba(0, 255, 200, 0.7);
        padding: 8px 16px;
        background: linear-gradient(135deg, rgba(0, 255, 200, 0.08), rgba(0, 212, 255, 0.08));
        border: 1px solid rgba(0, 255, 200, 0.2);
        border-radius: 6px;
        backdrop-filter: blur(20px);
        display: inline-block;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px rgba(0, 255, 200, 0.1);
    }
    
    .main-title-quantum {
        font-family: 'Space Grotesk', sans-serif;
        font-size: clamp(40px, 5vw, 72px);
        font-weight: 700;
        line-height: 1.1;
        letter-spacing: -1.5px;
        background: linear-gradient(135deg, 
            #00FFC8 0%, 
            #00D4FF 30%, 
            #8A2BE2 60%,
            #FF1493 100%);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        animation: gradient-flow 8s ease infinite;
        margin: 0;
    }
    
    @keyframes gradient-flow {
        0%, 100% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
    }
    
    .status-module {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 12px;
    }
    
    .live-indicator {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 12px 20px;
        background: linear-gradient(135deg, rgba(255, 20, 147, 0.12), rgba(138, 43, 226, 0.12));
        border: 1px solid rgba(255, 20, 147, 0.25);
        border-radius: 50px;
        backdrop-filter: blur(30px);
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 500;
        color: #FF1493;
        letter-spacing: 1.2px;
        box-shadow: 
            0 4px 20px rgba(255, 20, 147, 0.15),
            inset 0 1px 1px rgba(255, 255, 255, 0.1);
    }
    
    .pulse-dot {
        width: 8px; 
        height: 8px;
        background: linear-gradient(135deg, #FF1493, #FF00F5);
        border-radius: 50%;
        animation: pulse-glow 2s ease-in-out infinite;
        box-shadow: 0 0 0 0 rgba(255, 20, 147, 0.7);
    }
    
    @keyframes pulse-glow {
        0%, 100% { 
            transform: scale(1);
            box-shadow: 0 0 0 0 rgba(255, 20, 147, 0.7); 
        }
        50% { 
            transform: scale(1.1);
            box-shadow: 0 0 0 8px rgba(255, 20, 147, 0); 
        }
    }
    
    .timestamp {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        color: rgba(255, 255, 255, 0.35);
        letter-spacing: 0.5px;
    }
    
    /* === METRICS GRID === */
    .metrics-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 20px;
        margin: 3rem 0;
    }
    
    .metric-module {
        background: linear-gradient(135deg, 
            rgba(255, 255, 255, 0.03) 0%, 
            rgba(255, 255, 255, 0.01) 100%);
        backdrop-filter: blur(40px) saturate(1.8);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 20px;
        padding: 28px 24px;
        position: relative;
        overflow: hidden;
        transition: all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    
    /* Gradient border effect on hover */
    .metric-module::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        border-radius: 20px;
        padding: 1px;
        background: linear-gradient(135deg, 
            rgba(0, 255, 200, 0.3), 
            rgba(138, 43, 226, 0.3), 
            rgba(255, 20, 147, 0.3));
        -webkit-mask: 
            linear-gradient(#fff 0 0) content-box, 
            linear-gradient(#fff 0 0);
        -webkit-mask-composite: xor;
        mask-composite: exclude;
        opacity: 0;
        transition: opacity 0.4s ease;
    }
    
    .metric-module:hover::before {
        opacity: 1;
    }
    
    .metric-module:hover {
        transform: translateY(-6px);
        border-color: rgba(0, 255, 200, 0.2);
        box-shadow: 
            0 20px 60px rgba(0, 0, 0, 0.4),
            0 10px 30px rgba(0, 255, 200, 0.15),
            inset 0 1px 1px rgba(255, 255, 255, 0.1);
    }
    
    .metric-label-quantum {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 500;
        color: rgba(255, 255, 255, 0.5);
        text-transform: uppercase;
        letter-spacing: 1.5px;
        margin-bottom: 16px;
        display: block;
    }
    
    .metric-value-quantum {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 44px;
        font-weight: 600;
        line-height: 1;
        margin: 12px 0;
        letter-spacing: -1px;
    }
    
    .metric-value-quantum.profit {
        background: linear-gradient(135deg, #00FFC8 0%, #00D4FF 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        filter: drop-shadow(0 0 24px rgba(0, 255, 200, 0.3));
    }
    
    .metric-value-quantum.risk {
        color: rgba(255, 255, 255, 0.95);
        text-shadow: 0 2px 20px rgba(255, 255, 255, 0.1);
    }
    
    .metric-value-quantum.loss {
        background: linear-gradient(135deg, #FF1493 0%, #FF00F5 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        filter: drop-shadow(0 0 24px rgba(255, 20, 147, 0.3));
    }
    
    .metric-delta {
        font-family: 'Inter', sans-serif;
        font-size: 12px;
        font-weight: 400;
        color: rgba(255, 255, 255, 0.4);
        margin-top: 12px;
    }
    
    /* === SIGNAL CARD (SPECIAL) === */
    .signal-module {
        grid-column: span 2;
        background: linear-gradient(135deg,
            rgba(138, 43, 226, 0.12) 0%,
            rgba(0, 255, 200, 0.08) 50%,
            rgba(255, 20, 147, 0.12) 100%);
        backdrop-filter: blur(40px) saturate(2);
        border: 1px solid rgba(255, 255, 255, 0.12);
        position: relative;
        overflow: hidden;
    }
    
    /* Animated gradient border */
    .signal-module::after {
        content: '';
        position: absolute;
        top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: conic-gradient(
            from 0deg,
            transparent 0deg,
            rgba(0, 255, 200, 0.4) 90deg,
            transparent 180deg,
            rgba(255, 20, 147, 0.4) 270deg,
            transparent 360deg
        );
        animation: rotate-border 6s linear infinite;
        opacity: 0.5;
    }
    
    @keyframes rotate-border {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    .signal-module > * {
        position: relative;
        z-index: 1;
    }
    
    .signal-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 52px;
        font-weight: 700;
        letter-spacing: 1px;
    }
    
    .signal-value.momentum { 
        color: #00FFC8; 
        text-shadow: 0 0 40px rgba(0, 255, 200, 0.6);
    }
    .signal-value.tactical { 
        color: #FF00F5; 
        text-shadow: 0 0 40px rgba(255, 0, 245, 0.6);
    }
    .signal-value.neutral { 
        color: #FFD700; 
        text-shadow: 0 0 40px rgba(255, 215, 0, 0.6);
    }
    
    .signal-desc {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 2px;
        color: rgba(255, 255, 255, 0.5);
        margin-top: 12px;
    }
    
    /* === CHART CONTAINER === */
    .chart-container {
        background: linear-gradient(135deg, 
            rgba(255, 255, 255, 0.02) 0%,
            rgba(255, 255, 255, 0.01) 100%);
        backdrop-filter: blur(30px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 24px;
        padding: 32px 24px;
        margin: 3rem 0;
        position: relative;
        overflow: hidden;
        box-shadow: 
            0 20px 60px rgba(0, 0, 0, 0.3),
            inset 0 1px 1px rgba(255, 255, 255, 0.05);
    }
    
    /* Subtle rotating gradient overlay */
    .chart-container::before {
        content: '';
        position: absolute;
        top: -100%; left: -100%;
        width: 300%; height: 300%;
        background: conic-gradient(
            from 0deg at 50% 50%,
            transparent 0deg,
            rgba(0, 255, 200, 0.03) 90deg,
            transparent 180deg,
            rgba(138, 43, 226, 0.03) 270deg,
            transparent 360deg
        );
        animation: rotate-slow 40s linear infinite;
        pointer-events: none;
    }
    
    @keyframes rotate-slow {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* === STATS STRIP === */
    .stats-strip {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        gap: 20px;
        padding: 32px;
        background: linear-gradient(135deg, 
            rgba(0, 0, 0, 0.4) 0%,
            rgba(0, 0, 0, 0.2) 100%);
        backdrop-filter: blur(40px);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 20px;
        margin-top: 3rem;
        box-shadow: 
            0 10px 40px rgba(0, 0, 0, 0.3),
            inset 0 1px 1px rgba(255, 255, 255, 0.05);
    }
    
    .stat-item {
        text-align: center;
        padding: 12px;
        border-radius: 12px;
        transition: all 0.3s ease;
    }
    
    .stat-item:hover {
        background: rgba(255, 255, 255, 0.03);
        transform: scale(1.05);
    }
    
    .stat-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 28px;
        font-weight: 600;
        color: rgba(255, 255, 255, 0.95);
        margin-bottom: 8px;
        letter-spacing: -0.5px;
    }
    
    .stat-label {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: rgba(0, 255, 200, 0.6);
    }
    
    /* === RESPONSIVE === */
    @media (max-width: 1200px) {
        .signal-module {
            grid-column: span 1;
        }
    }
    
    @media (max-width: 768px) {
        .main {
            padding: 1.5rem;
        }
        
        .quantum-header {
            flex-direction: column;
            gap: 1.5rem;
        }
        
        .status-module {
            align-items: flex-start;
        }
        
        .metrics-grid {
            grid-template-columns: 1fr;
        }
        
        .signal-module {
            grid-column: span 1;
        }
    }
    
    /* === LOADING ANIMATIONS === */
    @keyframes fade-in-up {
        0% { 
            opacity: 0; 
            transform: translateY(30px);
        }
        100% { 
            opacity: 1; 
            transform: translateY(0);
        }
    }
    
    .metric-module, .chart-container, .stats-strip {
        animation: fade-in-up 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) backwards;
    }
    
    .metric-module:nth-child(1) { animation-delay: 0.05s; }
    .metric-module:nth-child(2) { animation-delay: 0.1s; }
    .metric-module:nth-child(3) { animation-delay: 0.15s; }
    .metric-module:nth-child(4) { animation-delay: 0.2s; }
    .metric-module:nth-child(5) { animation-delay: 0.25s; }
    .metric-module:nth-child(6) { animation-delay: 0.3s; }
    .chart-container { animation-delay: 0.35s; }
    .stats-strip { animation-delay: 0.4s; }
    
    /* === SCROLLBAR === */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.02);
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, rgba(0, 255, 200, 0.3), rgba(138, 43, 226, 0.3));
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, rgba(0, 255, 200, 0.5), rgba(138, 43, 226, 0.5));
    }
</style>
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
        <div class="header-left">
            <div class="system-badge">Adaptive Quantitative Engine v2.0</div>
            <h1 class="main-title-quantum">TWO-PHASE<br>ADAPTIVE SYSTEM</h1>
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
            <span class="metric-label-quantum">Net Profit</span>
            <div class="metric-value-quantum profit">{sys_ret:,.0f}%</div>
            <div class="metric-delta">vs BTC {btc_ret:+,.0f}%</div>
        </div>
        <div class="metric-module">
            <span class="metric-label-quantum">Sharpe Ratio</span>
            <div class="metric-value-quantum risk">{sys_shrp:.2f}</div>
            <div class="metric-delta">Risk Adjusted</div>
        </div>
        <div class="metric-module">
            <span class="metric-label-quantum">Sortino Ratio</span>
            <div class="metric-value-quantum risk">{sys_sort:.2f}</div>
            <div class="metric-delta">Downside Protection</div>
        </div>
        <div class="metric-module">
            <span class="metric-label-quantum">Omega Ratio</span>
            <div class="metric-value-quantum risk">{sys_omega:.2f}</div>
            <div class="metric-delta">Win/Loss Magnitude</div>
        </div>
        <div class="metric-module">
            <span class="metric-label-quantum">Max Drawdown</span>
            <div class="metric-value-quantum loss">{sys_dd:.1f}%</div>
            <div class="metric-delta">Peak to Valley</div>
        </div>
        <div class="metric-module signal-module">
            <span class="metric-label-quantum">Current Signal</span>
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

    # Gradient fill under TPAS line
    fig.add_trace(go.Scatter(
        x=dates, y=vals,
        fill='tozeroy',
        fillcolor='rgba(0, 255, 200, 0.08)',
        line=dict(width=0),
        showlegend=False,
        hoverinfo='skip'
    ))

    # TPAS glow layers
    for i in range(1, 6):
        width = 2.5 + (i * 0.8)
        opacity = 0.12 - (i * 0.02)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#00FFC8', width=width), 
            opacity=opacity, hoverinfo='skip', showlegend=False
        ))

    # Core TPAS line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#00FFC8', width=3.5),
        text=df['State'],
        hovertemplate='<b style="color:#00FFC8;font-family:Space Grotesk">TPAS: %{y:.2f}x</b><br>'+
                      '<span style="color:#888;font-family:Inter">Signal:</span> '+
                      '<span style="color:#fff;font-family:JetBrains Mono">%{text}</span>'+
                      '<extra></extra>'
    ))

    # BTC benchmark
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='rgba(255, 255, 255, 0.2)', width=2, dash='dot'),
        hovertemplate='<span style="color:#666;font-family:Inter">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    # Layout
    fig.update_layout(
        height=550,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=20, r=100, t=30, b=60),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            title=dict(
                text="TIME HORIZON",
                font=dict(family='Inter', size=11, color='rgba(255, 255, 255, 0.4)')
            ),
            showgrid=True,
            gridcolor='rgba(255, 255, 255, 0.04)',
            gridwidth=1,
            zeroline=False,
            color='rgba(255, 255, 255, 0.4)',
            tickfont=dict(family='JetBrains Mono', size=10)
        ),
        yaxis=dict(
            title=dict(
                text="LOGARITHMIC EQUITY",
                font=dict(family='Inter', size=11, color='rgba(255, 255, 255, 0.4)')
            ),
            type='log',
            showgrid=True,
            gridcolor='rgba(255, 255, 255, 0.04)',
            gridwidth=1,
            zeroline=False,
            color='rgba(255, 255, 255, 0.4)',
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
        text=f"<b>TPAS</b><br>{last_sys:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=12,
        font=dict(family="Space Grotesk", size=14, color="#00FFC8"),
        align="left"
    )
    
    fig.add_annotation(
        x=last_x, y=last_btc,
        text=f"BTC<br>{last_btc:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=12,
        font=dict(family="Inter", size=12, color="rgba(255, 255, 255, 0.35)"),
        align="left"
    )
    
    # Hover styling
    fig.update_layout(
        hoverlabel=dict(
            bgcolor="rgba(0, 0, 0, 0.95)",
            bordercolor="rgba(0, 255, 200, 0.3)",
            font_family="Inter",
            font_size=12
        )
    )
    
    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # --- PERFORMANCE STATS STRIP ---
    total_days = (df.index[-1] - df.index[0]).days
    annual_return = (sys_ret / (total_days / 365)) if total_days > 0 else 0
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