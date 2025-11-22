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

# --- MISTY FOREST UI - CLEAN & MODERN ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&family=Fira+Code:wght@300;400;500&display=swap');
    
    /* === MISTY FOREST PALETTE === */
    :root {
        --fog-blue: #74B3CE;
        --sage-mist: #508991;
        --deep-teal: #172A3A;
        --forest-dark: #004346;
        --emerald: #09BC8A;
        --bg-dark: #0A0E14;
        --card-bg: #0F1419;
    }
    
    /* === GLOBAL === */
    .main { 
        background: var(--bg-dark);
        min-height: 100vh;
        padding: 2rem 3rem !important;
    }
    
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 100% !important;
    }
    
    /* Ambient atmosphere */
    .main::before {
        content: '';
        position: fixed;
        top: -50%; left: -50%;
        width: 200%; height: 200%;
        background: 
            radial-gradient(circle at 20% 30%, rgba(116, 179, 206, 0.06) 0%, transparent 50%),
            radial-gradient(circle at 80% 70%, rgba(0, 67, 70, 0.08) 0%, transparent 50%),
            radial-gradient(circle at 50% 50%, rgba(9, 188, 138, 0.03) 0%, transparent 60%);
        pointer-events: none;
        z-index: 0;
    }
    
    .main > div { position: relative; z-index: 1; }
    
    /* === HEADER === */
    .header-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 2rem;
        padding-bottom: 1.5rem;
        border-bottom: 1px solid rgba(116, 179, 206, 0.08);
    }
    
    .title-section {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
    }
    
    .system-tag {
        font-family: 'Fira Code', monospace;
        font-size: 10px;
        font-weight: 400;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        color: var(--emerald);
        padding: 6px 14px;
        background: rgba(9, 188, 138, 0.08);
        border: 1px solid rgba(9, 188, 138, 0.2);
        border-radius: 6px;
        display: inline-block;
        width: fit-content;
    }
    
    .main-title {
        font-family: 'Manrope', sans-serif;
        font-size: clamp(36px, 4.5vw, 64px);
        font-weight: 800;
        line-height: 1.1;
        letter-spacing: -1.5px;
        background: linear-gradient(120deg, 
            var(--emerald) 0%, 
            var(--fog-blue) 50%,
            var(--sage-mist) 100%);
        background-size: 200% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: title-shimmer 8s ease infinite;
        margin: 0;
    }
    
    @keyframes title-shimmer {
        0%, 100% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
    }
    
    .status-bar {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px 18px;
        background: rgba(0, 67, 70, 0.3);
        border: 1px solid rgba(9, 188, 138, 0.2);
        border-radius: 100px;
        backdrop-filter: blur(20px);
    }
    
    .status-dot {
        width: 8px;
        height: 8px;
        background: var(--emerald);
        border-radius: 50%;
        box-shadow: 0 0 0 0 rgba(9, 188, 138, 0.7);
        animation: pulse-ring 2.5s cubic-bezier(0.455, 0.03, 0.515, 0.955) infinite;
    }
    
    @keyframes pulse-ring {
        0%, 100% { box-shadow: 0 0 0 0 rgba(9, 188, 138, 0.7); }
        50% { box-shadow: 0 0 0 8px rgba(9, 188, 138, 0); }
    }
    
    .status-text {
        font-family: 'Fira Code', monospace;
        font-size: 11px;
        font-weight: 500;
        color: var(--emerald);
        letter-spacing: 0.5px;
    }
    
    .timestamp {
        font-family: 'Fira Code', monospace;
        font-size: 9px;
        color: rgba(116, 179, 206, 0.4);
        margin-left: 8px;
        padding-left: 12px;
        border-left: 1px solid rgba(116, 179, 206, 0.15);
    }
    
    /* === METRICS === */
    .metrics-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 16px;
        margin: 2rem 0;
    }
    
    .metric-card {
        background: linear-gradient(135deg, 
            rgba(15, 20, 25, 0.9) 0%,
            rgba(23, 42, 58, 0.3) 100%);
        border: 1px solid rgba(116, 179, 206, 0.12);
        border-radius: 16px;
        padding: 22px 20px;
        position: relative;
        overflow: hidden;
        transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0;
        width: 100%; height: 2px;
        background: linear-gradient(90deg, 
            transparent,
            var(--emerald),
            transparent);
        opacity: 0;
        transition: opacity 0.35s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-3px);
        border-color: rgba(9, 188, 138, 0.3);
        box-shadow: 
            0 12px 28px rgba(0, 0, 0, 0.4),
            0 0 40px rgba(9, 188, 138, 0.1);
    }
    
    .metric-card:hover::before {
        opacity: 1;
    }
    
    .metric-label {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 600;
        color: rgba(116, 179, 206, 0.6);
        text-transform: uppercase;
        letter-spacing: 1.2px;
        margin-bottom: 12px;
        display: block;
    }
    
    .metric-value {
        font-family: 'Manrope', sans-serif;
        font-size: 36px;
        font-weight: 700;
        line-height: 1;
        margin: 8px 0;
        letter-spacing: -1px;
    }
    
    .metric-value.positive {
        background: linear-gradient(135deg, var(--emerald), var(--fog-blue));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 2px 8px rgba(9, 188, 138, 0.3));
    }
    
    .metric-value.neutral {
        color: rgba(255, 255, 255, 0.95);
    }
    
    .metric-value.negative {
        color: rgba(116, 179, 206, 0.8);
    }
    
    .metric-subtext {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 400;
        color: rgba(255, 255, 255, 0.35);
        margin-top: 8px;
    }
    
    /* === SIGNAL CARD === */
    .signal-card {
        grid-column: span 2;
        background: linear-gradient(135deg,
            rgba(0, 67, 70, 0.4) 0%,
            rgba(23, 42, 58, 0.3) 50%,
            rgba(15, 20, 25, 0.9) 100%);
        border: 1px solid rgba(9, 188, 138, 0.25);
        position: relative;
    }
    
    .signal-card::after {
        content: '';
        position: absolute;
        inset: -1px;
        background: linear-gradient(45deg,
            transparent 30%,
            rgba(9, 188, 138, 0.15) 50%,
            transparent 70%);
        border-radius: 16px;
        opacity: 0;
        transition: opacity 0.5s ease;
        pointer-events: none;
    }
    
    .signal-card:hover::after {
        opacity: 1;
        animation: shimmer 2s ease infinite;
    }
    
    @keyframes shimmer {
        0% { background-position: -200% center; }
        100% { background-position: 200% center; }
    }
    
    .signal-value {
        font-family: 'Manrope', sans-serif;
        font-size: 44px;
        font-weight: 800;
        letter-spacing: 0;
    }
    
    .signal-value.momentum {
        color: var(--emerald);
        text-shadow: 0 0 30px rgba(9, 188, 138, 0.5);
    }
    
    .signal-value.tactical {
        color: var(--fog-blue);
        text-shadow: 0 0 30px rgba(116, 179, 206, 0.5);
    }
    
    .signal-value.neutral {
        color: var(--sage-mist);
        text-shadow: 0 0 30px rgba(80, 137, 145, 0.5);
    }
    
    /* === CHART === */
    .chart-wrapper {
        background: linear-gradient(135deg,
            rgba(15, 20, 25, 0.95) 0%,
            rgba(23, 42, 58, 0.4) 100%);
        border: 1px solid rgba(116, 179, 206, 0.12);
        border-radius: 20px;
        padding: 28px 24px;
        margin: 2rem 0 1.5rem 0;
        box-shadow: 
            0 8px 32px rgba(0, 0, 0, 0.3),
            inset 0 1px 0 rgba(116, 179, 206, 0.05);
    }
    
    /* === STATS === */
    .stats-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 14px;
        padding: 24px;
        background: linear-gradient(135deg,
            rgba(23, 42, 58, 0.3),
            rgba(15, 20, 25, 0.8));
        border: 1px solid rgba(116, 179, 206, 0.1);
        border-radius: 16px;
        margin-top: 1.5rem;
    }
    
    .stat-box {
        text-align: center;
        padding: 16px 12px;
        background: rgba(0, 67, 70, 0.15);
        border-radius: 12px;
        border: 1px solid rgba(9, 188, 138, 0.08);
        transition: all 0.3s ease;
    }
    
    .stat-box:hover {
        background: rgba(0, 67, 70, 0.25);
        border-color: rgba(9, 188, 138, 0.2);
        transform: translateY(-2px);
    }
    
    .stat-number {
        font-family: 'Manrope', sans-serif;
        font-size: 26px;
        font-weight: 700;
        color: rgba(255, 255, 255, 0.95);
        letter-spacing: -0.5px;
    }
    
    .stat-desc {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: rgba(116, 179, 206, 0.6);
        margin-top: 6px;
    }
    
    /* === RESPONSIVE === */
    @media (max-width: 1400px) {
        .metrics-container {
            grid-template-columns: repeat(3, 1fr);
        }
    }
    
    @media (max-width: 900px) {
        .metrics-container {
            grid-template-columns: repeat(2, 1fr);
        }
        .signal-card {
            grid-column: span 1;
        }
    }
    
    @media (max-width: 600px) {
        .main {
            padding: 1.5rem !important;
        }
        .header-container {
            flex-direction: column;
            align-items: flex-start;
            gap: 1rem;
        }
        .metrics-container {
            grid-template-columns: 1fr;
        }
        .stats-grid {
            grid-template-columns: repeat(2, 1fr);
        }
    }
    
    /* === ANIMATIONS === */
    @keyframes slide-up {
        from {
            opacity: 0;
            transform: translateY(24px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .metric-card, .chart-wrapper, .stats-grid {
        animation: slide-up 0.6s cubic-bezier(0.16, 1, 0.3, 1) backwards;
    }
    
    .metric-card:nth-child(1) { animation-delay: 0.05s; }
    .metric-card:nth-child(2) { animation-delay: 0.1s; }
    .metric-card:nth-child(3) { animation-delay: 0.15s; }
    .metric-card:nth-child(4) { animation-delay: 0.2s; }
    .metric-card:nth-child(5) { animation-delay: 0.25s; }
    .metric-card:nth-child(6) { animation-delay: 0.3s; }
    .chart-wrapper { animation-delay: 0.35s; }
    .stats-grid { animation-delay: 0.4s; }
    
    /* === SCROLLBAR === */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(23, 42, 58, 0.3);
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, var(--emerald), var(--sage-mist));
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, var(--fog-blue), var(--emerald));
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
    <div class="header-container">
        <div class="title-section">
            <div class="system-tag">ADAPTIVE QUANTITATIVE ENGINE V2.0</div>
            <h1 class="main-title">TWO-PHASE ADAPTIVE SYSTEM</h1>
        </div>
        <div class="status-bar">
            <div class="status-dot"></div>
            <span class="status-text">LIVE EXECUTION</span>
            <span class="timestamp">{last_update} UTC</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- METRICS ---
    st.markdown(f"""
    <div class="metrics-container">
        <div class="metric-card">
            <span class="metric-label">Net Profit</span>
            <div class="metric-value positive">{sys_ret:,.0f}%</div>
            <div class="metric-subtext">vs BTC {btc_ret:+,.0f}%</div>
        </div>
        <div class="metric-card">
            <span class="metric-label">Sharpe Ratio</span>
            <div class="metric-value neutral">{sys_shrp:.2f}</div>
            <div class="metric-subtext">Risk Adjusted</div>
        </div>
        <div class="metric-card">
            <span class="metric-label">Sortino Ratio</span>
            <div class="metric-value neutral">{sys_sort:.2f}</div>
            <div class="metric-subtext">Downside Protection</div>
        </div>
        <div class="metric-card">
            <span class="metric-label">Omega Ratio</span>
            <div class="metric-value neutral">{sys_omega:.2f}</div>
            <div class="metric-subtext">Win/Loss Magnitude</div>
        </div>
        <div class="metric-card">
            <span class="metric-label">Max Drawdown</span>
            <div class="metric-value negative">{sys_dd:.1f}%</div>
            <div class="metric-subtext">Peak to Valley</div>
        </div>
        <div class="metric-card signal-card">
            <span class="metric-label">Current Signal</span>
            <div class="signal-value {sig_class}">{raw_state}</div>
            <div class="metric-subtext">{sys_desc} PHASE ACTIVE</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- CHART ---
    st.markdown('<div class="chart-wrapper">', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # Gradient fill
    fig.add_trace(go.Scatter(
        x=dates, y=vals,
        fill='tozeroy',
        fillcolor='rgba(9, 188, 138, 0.08)',
        line=dict(width=0),
        showlegend=False,
        hoverinfo='skip'
    ))

    # Glow effect
    for i in range(1, 4):
        width = 2.5 + (i * 0.5)
        opacity = 0.12 - (i * 0.03)
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#09BC8A', width=width), 
            opacity=opacity, hoverinfo='skip', showlegend=False
        ))

    # Main line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#09BC8A', width=3),
        text=df['State'],
        hovertemplate='<b style="color:#09BC8A">%{y:.2f}x</b><br>'+
                      '<span style="color:#74B3CE">%{text}</span>'+
                      '<extra></extra>'
    ))

    # BTC
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='rgba(116, 179, 206, 0.25)', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#74B3CE">BTC %{y:.2f}x</span><extra></extra>'
    ))

    fig.update_layout(
        height=480,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=20, r=100, t=20, b=50),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            title=dict(
                text="",
                font=dict(family='Inter', size=10, color='rgba(116, 179, 206, 0.5)')
            ),
            showgrid=True,
            gridcolor='rgba(116, 179, 206, 0.06)',
            gridwidth=1,
            zeroline=False,
            color='rgba(116, 179, 206, 0.5)',
            tickfont=dict(family='Fira Code', size=9)
        ),
        yaxis=dict(
            title=dict(
                text="",
                font=dict(family='Inter', size=10, color='rgba(116, 179, 206, 0.5)')
            ),
            type='log',
            showgrid=True,
            gridcolor='rgba(116, 179, 206, 0.06)',
            gridwidth=1,
            zeroline=False,
            color='rgba(116, 179, 206, 0.5)',
            tickfont=dict(family='Fira Code', size=9),
            range=[np.log10(0.8), np.log10(vals.max() * 1.3)]
        )
    )
    
    # Labels
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_x, y=last_sys,
        text=f"<b>TPAS</b><br>{last_sys:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=12,
        font=dict(family="Manrope", size=13, color="#09BC8A"),
        align="left"
    )
    
    fig.add_annotation(
        x=last_x, y=last_btc,
        text=f"BTC<br>{last_btc:.1f}x",
        showarrow=False,
        xanchor="left",
        xshift=12,
        font=dict(family="Inter", size=11, color="rgba(116, 179, 206, 0.5)"),
        align="left"
    )
    
    fig.update_layout(
        hoverlabel=dict(
            bgcolor="rgba(15, 20, 25, 0.95)",
            bordercolor="rgba(9, 188, 138, 0.3)",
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
    <div class="stats-grid">
        <div class="stat-box">
            <div class="stat-number">{total_days:,}</div>
            <div class="stat-desc">Trading Days</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{annual_return:.1f}%</div>
            <div class="stat-desc">Annual Return</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{win_rate:.1f}%</div>
            <div class="stat-desc">Win Rate</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{df['System_Equity'].iloc[-1]:.1f}x</div>
            <div class="stat-desc">Total Multiple</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
else:
    st.error("⚠️ Data unavailable. Check connection to data source.")