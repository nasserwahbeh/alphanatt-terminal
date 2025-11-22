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

# --- DEEP BLUE SEA UI ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@300;400;500&display=swap');
    
    /* === COLOR PALETTE - Deep Blue Sea === */
    :root {
        --midnight-navy: #0B132B;
        --misty-blue: #1C2541;
        --teal-surf: #3A506B;
        --cool-seafoam: #5BC0BE;
        --cyan-wave: #6FFFE9;
        --bg-dark: #050508;
    }
    
    /* === GLOBAL RESET === */
    .main { 
        background: var(--bg-dark);
        min-height: 100vh;
        padding: 1.5rem 2.5rem !important;
        position: relative;
        overflow-x: hidden;
    }
    
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 1rem !important;
        max-width: 100% !important;
    }
    
    /* === ANIMATED BACKGROUND === */
    .main::before {
        content: '';
        position: fixed;
        top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: 
            radial-gradient(circle at 15% 15%, rgba(28, 37, 65, 0.4) 0%, transparent 40%),
            radial-gradient(circle at 85% 85%, rgba(58, 80, 107, 0.3) 0%, transparent 40%),
            radial-gradient(circle at 50% 50%, rgba(91, 192, 190, 0.15) 0%, transparent 50%);
        animation: mesh-move 25s ease-in-out infinite;
        pointer-events: none;
        z-index: 0;
    }
    
    @keyframes mesh-move {
        0%, 100% { transform: translate(0, 0) scale(1); }
        50% { transform: translate(3%, -3%) scale(1.05); }
    }
    
    .main::after {
        content: '';
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        background-image: 
            linear-gradient(rgba(111, 255, 233, 0.02) 1px, transparent 1px),
            linear-gradient(90deg, rgba(111, 255, 233, 0.02) 1px, transparent 1px);
        background-size: 60px 60px;
        pointer-events: none;
        z-index: 0;
    }
    
    .main > div {
        position: relative;
        z-index: 1;
    }
    
    /* === HEADER === */
    .quantum-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.5rem;
        gap: 2rem;
    }
    
    .header-left {
        flex: 1;
    }
    
    .system-badge {
        font-family: 'JetBrains Mono', monospace;
        font-size: 9px;
        font-weight: 400;
        letter-spacing: 2px;
        text-transform: uppercase;
        color: var(--cyan-wave);
        padding: 6px 12px;
        background: linear-gradient(135deg, rgba(111, 255, 233, 0.15), rgba(91, 192, 190, 0.1));
        border: 1px solid rgba(111, 255, 233, 0.3);
        border-radius: 6px;
        backdrop-filter: blur(20px);
        display: inline-block;
        margin-bottom: 0.75rem;
        box-shadow: 0 0 20px rgba(111, 255, 233, 0.2);
    }
    
    .main-title-quantum {
        font-family: 'Space Grotesk', sans-serif;
        font-size: clamp(42px, 5vw, 68px);
        font-weight: 700;
        line-height: 1;
        letter-spacing: -1px;
        background: linear-gradient(90deg, 
            var(--cyan-wave) 0%, 
            var(--cool-seafoam) 35%, 
            var(--teal-surf) 70%,
            var(--misty-blue) 100%);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        animation: gradient-flow 8s ease infinite;
        margin: 0;
        filter: drop-shadow(0 0 30px rgba(111, 255, 233, 0.3));
    }
    
    @keyframes gradient-flow {
        0%, 100% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
    }
    
    .status-module {
        display: flex;
        align-items: center;
        gap: 1rem;
    }
    
    .live-indicator {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px 16px;
        background: linear-gradient(135deg, rgba(91, 192, 190, 0.2), rgba(58, 80, 107, 0.2));
        border: 1px solid rgba(91, 192, 190, 0.4);
        border-radius: 50px;
        backdrop-filter: blur(20px);
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 500;
        color: var(--cool-seafoam);
        letter-spacing: 1px;
        box-shadow: 0 0 25px rgba(91, 192, 190, 0.3);
    }
    
    .pulse-dot {
        width: 7px; 
        height: 7px;
        background: linear-gradient(135deg, var(--cool-seafoam), var(--cyan-wave));
        border-radius: 50%;
        animation: pulse-glow 2s ease-in-out infinite;
    }
    
    @keyframes pulse-glow {
        0%, 100% { 
            transform: scale(1);
            box-shadow: 0 0 0 0 rgba(91, 192, 190, 0.7); 
        }
        50% { 
            transform: scale(1.1);
            box-shadow: 0 0 0 6px rgba(91, 192, 190, 0); 
        }
    }
    
    .timestamp {
        font-family: 'JetBrains Mono', monospace;
        font-size: 9px;
        color: rgba(255, 255, 255, 0.35);
        letter-spacing: 0.5px;
        text-shadow: 0 0 10px rgba(111, 255, 233, 0.1);
    }
    
    /* === METRICS GRID === */
    .metrics-grid {
        display: grid;
        grid-template-columns: repeat(6, 1fr);
        gap: 14px;
        margin: 1.5rem 0;
    }
    
    .metric-module {
        background: linear-gradient(135deg, 
            rgba(28, 37, 65, 0.4) 0%, 
            rgba(11, 19, 43, 0.3) 100%);
        backdrop-filter: blur(30px) saturate(1.5);
        border: 1px solid rgba(91, 192, 190, 0.2);
        border-radius: 16px;
        padding: 18px 16px;
        position: relative;
        overflow: hidden;
        transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }
    
    .metric-module::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        border-radius: 16px;
        padding: 1px;
        background: linear-gradient(135deg, 
            rgba(111, 255, 233, 0), 
            rgba(91, 192, 190, 0.5), 
            rgba(58, 80, 107, 0));
        -webkit-mask: 
            linear-gradient(#fff 0 0) content-box, 
            linear-gradient(#fff 0 0);
        -webkit-mask-composite: xor;
        mask-composite: exclude;
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    
    .metric-module:hover::before {
        opacity: 1;
    }
    
    .metric-module:hover {
        transform: translateY(-4px);
        border-color: rgba(111, 255, 233, 0.4);
        box-shadow: 
            0 12px 40px rgba(0, 0, 0, 0.4),
            0 6px 20px rgba(91, 192, 190, 0.4),
            0 0 30px rgba(111, 255, 233, 0.2);
    }
    
    .metric-label-quantum {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 500;
        color: rgba(111, 255, 233, 0.7);
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 10px;
        display: block;
        text-shadow: 0 0 15px rgba(111, 255, 233, 0.15);
    }
    
    .metric-value-quantum {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 32px;
        font-weight: 600;
        line-height: 1;
        margin: 6px 0;
        letter-spacing: -0.5px;
    }
    
    .metric-value-quantum.profit {
        background: linear-gradient(135deg, var(--cyan-wave), var(--cool-seafoam));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 25px rgba(111, 255, 233, 0.5));
    }
    
    .metric-value-quantum.risk {
        color: rgba(255, 255, 255, 0.95);
        text-shadow: 0 0 20px rgba(91, 192, 190, 0.2);
    }
    
    .metric-value-quantum.loss {
        background: linear-gradient(135deg, var(--teal-surf), var(--misty-blue));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 25px rgba(58, 80, 107, 0.6));
    }
    
    .metric-delta {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 400;
        color: rgba(255, 255, 255, 0.4);
        margin-top: 6px;
        text-shadow: 0 0 10px rgba(111, 255, 233, 0.08);
    }
    
    /* === SIGNAL CARD === */
    .signal-module {
        grid-column: span 2;
        background: linear-gradient(135deg,
            rgba(28, 37, 65, 0.5) 0%,
            rgba(58, 80, 107, 0.3) 50%,
            rgba(91, 192, 190, 0.2) 100%);
        border: 1px solid rgba(111, 255, 233, 0.3);
        position: relative;
        box-shadow: 
            0 4px 20px rgba(0, 0, 0, 0.3),
            0 0 40px rgba(91, 192, 190, 0.25);
    }
    
    .signal-module::after {
        content: '';
        position: absolute;
        top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: conic-gradient(
            from 0deg,
            transparent,
            rgba(111, 255, 233, 0.4) 90deg,
            transparent 180deg,
            rgba(91, 192, 190, 0.4) 270deg,
            transparent
        );
        animation: rotate-border 8s linear infinite;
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
        font-size: 40px;
        font-weight: 700;
        letter-spacing: 0.5px;
    }
    
    .signal-value.momentum { 
        color: var(--cyan-wave); 
        text-shadow: 0 0 35px rgba(111, 255, 233, 0.8);
    }
    .signal-value.tactical { 
        color: var(--cool-seafoam); 
        text-shadow: 0 0 35px rgba(91, 192, 190, 0.8);
    }
    .signal-value.neutral { 
        color: var(--teal-surf); 
        text-shadow: 0 0 35px rgba(58, 80, 107, 0.8);
    }
    
    .signal-desc {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: rgba(111, 255, 233, 0.6);
        margin-top: 8px;
        text-shadow: 0 0 15px rgba(111, 255, 233, 0.15);
    }
    
    /* === CHART === */
    .chart-container {
        background: linear-gradient(135deg, 
            rgba(28, 37, 65, 0.3) 0%,
            rgba(11, 19, 43, 0.2) 100%);
        backdrop-filter: blur(25px);
        border: 1px solid rgba(91, 192, 190, 0.2);
        border-radius: 20px;
        padding: 24px 20px;
        margin: 1.5rem 0 1rem 0;
        position: relative;
        overflow: hidden;
        box-shadow: 
            0 8px 32px rgba(0, 0, 0, 0.3),
            0 0 40px rgba(91, 192, 190, 0.08);
    }
    
    .chart-container::before {
        content: '';
        position: absolute;
        top: -100%; left: -100%;
        width: 300%; height: 300%;
        background: conic-gradient(
            from 0deg at 50% 50%,
            transparent,
            rgba(111, 255, 233, 0.03) 90deg,
            transparent 180deg,
            rgba(91, 192, 190, 0.03) 270deg,
            transparent
        );
        animation: rotate-slow 50s linear infinite;
        pointer-events: none;
    }
    
    @keyframes rotate-slow {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* === STATS STRIP === */
    .stats-strip {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 16px;
        padding: 20px;
        background: linear-gradient(135deg, 
            rgba(28, 37, 65, 0.4),
            rgba(11, 19, 43, 0.3));
        backdrop-filter: blur(30px);
        border: 1px solid rgba(91, 192, 190, 0.15);
        border-radius: 16px;
        margin-top: 1rem;
        box-shadow: 
            0 4px 20px rgba(0, 0, 0, 0.3),
            0 0 30px rgba(91, 192, 190, 0.08);
    }
    
    .stat-item {
        text-align: center;
        padding: 8px;
        border-radius: 10px;
        transition: all 0.3s ease;
    }
    
    .stat-item:hover {
        background: rgba(91, 192, 190, 0.08);
        transform: scale(1.03);
        box-shadow: 0 0 20px rgba(111, 255, 233, 0.2);
    }
    
    .stat-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 24px;
        font-weight: 600;
        color: rgba(255, 255, 255, 0.95);
        margin-bottom: 6px;
        letter-spacing: -0.5px;
        text-shadow: 0 0 20px rgba(111, 255, 233, 0.15);
    }
    
    .stat-label {
        font-family: 'Inter', sans-serif;
        font-size: 9px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: rgba(111, 255, 233, 0.7);
        text-shadow: 0 0 15px rgba(111, 255, 233, 0.2);
    }
    
    /* === RESPONSIVE === */
    @media (max-width: 1400px) {
        .metrics-grid {
            grid-template-columns: repeat(3, 1fr);
        }
    }
    
    @media (max-width: 900px) {
        .metrics-grid {
            grid-template-columns: repeat(2, 1fr);
        }
        .signal-module {
            grid-column: span 1;
        }
    }
    
    @media (max-width: 600px) {
        .main {
            padding: 1rem !important;
        }
        
        .quantum-header {
            flex-direction: column;
            align-items: flex-start;
        }
        
        .status-module {
            flex-direction: column;
            align-items: flex-start;
        }
        
        .metrics-grid {
            grid-template-columns: 1fr;
        }
    }
    
    /* === ANIMATIONS === */
    @keyframes fade-in-up {
        0% { 
            opacity: 0; 
            transform: translateY(20px);
        }
        100% { 
            opacity: 1; 
            transform: translateY(0);
        }
    }
    
    .metric-module, .chart-container, .stats-strip {
        animation: fade-in-up 0.5s cubic-bezier(0.34, 1.56, 0.64, 1) backwards;
    }
    
    .metric-module:nth-child(1) { animation-delay: 0.05s; }
    .metric-module:nth-child(2) { animation-delay: 0.08s; }
    .metric-module:nth-child(3) { animation-delay: 0.11s; }
    .metric-module:nth-child(4) { animation-delay: 0.14s; }
    .metric-module:nth-child(5) { animation-delay: 0.17s; }
    .metric-module:nth-child(6) { animation-delay: 0.2s; }
    .chart-container { animation-delay: 0.23s; }
    .stats-strip { animation-delay: 0.26s; }
    
    /* === SCROLLBAR === */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(11, 19, 43, 0.3);
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, rgba(111, 255, 233, 0.4), rgba(91, 192, 190, 0.4));
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, rgba(111, 255, 233, 0.6), rgba(91, 192, 190, 0.6));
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
            <h1 class="main-title-quantum">TWO-PHASE ADAPTIVE SYSTEM</h1>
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

    # --- METRICS ---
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

    # --- CHART ---
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # Gradient fill
    fig.add_trace(go.Scatter(
        x=dates, y=vals,
        fill='tozeroy',
        fillcolor='rgba(111, 255, 233, 0.12)',
        line=dict(width=0),
        showlegend=False,
        hoverinfo='skip'
    ))

    # Glow layers
    for i in range(1, 5):
        width = 2 + (i * 0.7)
        opacity = 0.15 - (i * 0.03)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#6FFFE9', width=width), 
            opacity=opacity, hoverinfo='skip', showlegend=False
        ))

    # Core line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#6FFFE9', width=3),
        text=df['State'],
        hovertemplate='<b style="color:#6FFFE9">TPAS: %{y:.2f}x</b><br>'+
                      '<span style="color:#888">Signal:</span> '+
                      '<span style="color:#fff">%{text}</span>'+
                      '<extra></extra>'
    ))

    # BTC benchmark
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='rgba(255, 255, 255, 0.25)', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    # Layout
    fig.update_layout(
        height=480,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=15, r=90, t=20, b=50),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            title=dict(
                text="TIME HORIZON",
                font=dict(family='Inter', size=10, color='rgba(111, 255, 233, 0.6)')
            ),
            showgrid=True,
            gridcolor='rgba(91, 192, 190, 0.08)',
            gridwidth=1,
            zeroline=False,
            color='rgba(111, 255, 233, 0.5)',
            tickfont=dict(family='JetBrains Mono', size=9)
        ),
        yaxis=dict(
            title=dict(
                text="EQUITY MULTIPLE",
                font=dict(family='Inter', size=10, color='rgba(111, 255, 233, 0.6)')
            ),
            type='log',
            showgrid=True,
            gridcolor='rgba(91, 192, 190, 0.08)',
            gridwidth=1,
            zeroline=False,
            color='rgba(111, 255, 233, 0.5)',
            tickfont=dict(family='JetBrains Mono', size=9),
            range=[np.log10(0.8), np.log10(vals.max() * 1.3)]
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
        xshift=10,
        font=dict(family="Space Grotesk", size=13, color="#6FFFE9"),
        align="left"
    )
    
    fig.add_annotation(
        x=last_x, y=last_btc,
        text=f"BTC<br>{last_btc:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=10,
        font=dict(family="Inter", size=11, color="rgba(255, 255, 255, 0.4)"),
        align="left"
    )
    
    fig.update_layout(
        hoverlabel=dict(
            bgcolor="rgba(11, 19, 43, 0.95)",
            bordercolor="rgba(111, 255, 233, 0.4)",
            font_family="Inter",
            font_size=11
        )
    )
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)
    
    # --- STATS ---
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