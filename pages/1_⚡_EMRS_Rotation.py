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
    page_title="EMRS | COMMAND",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

inject_custom_css()

# --- HYPER-ADVANCED CSS THEME ---
st.markdown("""
<style>
    /* --- VARIABLES --- */
    :root {
        --bg-dark: #050505;
        --panel-bg: rgba(10, 12, 16, 0.85);
        --border-color: rgba(255, 255, 255, 0.1);
        --tech-cyan: #00F0FF;
        --tech-gold: #FFD700;
        --tech-red: #FF2A6D;
        --font-mono: 'JetBrains Mono', 'Courier New', monospace;
        --font-display: 'Space Grotesk', sans-serif;
    }

    /* --- GLOBAL ATMOSPHERE --- */
    .stApp {
        background-color: var(--bg-dark);
        background-image: 
            linear-gradient(rgba(0, 240, 255, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(0, 240, 255, 0.03) 1px, transparent 1px);
        background-size: 40px 40px;
        background-attachment: fixed;
    }
    
    /* Scanline Effect */
    .stApp::before {
        content: " ";
        display: block;
        position: fixed;
        top: 0; left: 0; bottom: 0; right: 0;
        background: linear-gradient(rgba(18, 16, 16, 0) 50%, rgba(0, 0, 0, 0.1) 50%), linear-gradient(90deg, rgba(255, 0, 0, 0.03), rgba(0, 255, 0, 0.01), rgba(0, 0, 255, 0.03));
        z-index: 9999;
        background-size: 100% 2px, 3px 100%;
        pointer-events: none;
    }

    /* --- LAYOUT GRID --- */
    .command-grid {
        display: grid;
        grid-template-columns: 280px 1fr 280px; /* Left Panel, Center, Right Panel */
        grid-template-rows: auto auto 1fr;
        gap: 15px;
        max-width: 1800px;
        margin: 0 auto;
        padding: 20px;
        height: 95vh;
    }

    /* --- HEADER --- */
    .header-bar {
        grid-column: 1 / -1;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid var(--tech-cyan);
        padding-bottom: 10px;
        margin-bottom: 10px;
        background: linear-gradient(90deg, rgba(0,240,255,0.1), transparent);
    }
    .sys-title {
        font-family: var(--font-display);
        font-size: 24px;
        font-weight: 700;
        color: #fff;
        letter-spacing: 2px;
    }
    .sys-status {
        font-family: var(--font-mono);
        font-size: 12px;
        color: var(--tech-cyan);
    }

    /* --- DATA PLATES (METRICS) --- */
    .data-plate {
        background: var(--panel-bg);
        border: 1px solid var(--border-color);
        padding: 15px;
        position: relative;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        clip-path: polygon(
            0 0, 
            100% 0, 
            100% calc(100% - 10px), 
            calc(100% - 10px) 100%, 
            0 100%
        );
    }
    .data-plate::before {
        content: '';
        position: absolute;
        top: 0; left: 0;
        width: 3px; height: 100%;
        background: var(--border-color);
    }
    .plate-label {
        font-family: var(--font-mono);
        font-size: 10px;
        color: #666;
        text-transform: uppercase;
        margin-bottom: 5px;
    }
    .plate-value {
        font-family: var(--font-mono);
        font-size: 24px;
        color: #fff;
        font-weight: 700;
    }
    .plate-sub {
        font-family: var(--font-mono);
        font-size: 10px;
        color: #888;
        text-align: right;
    }

    /* --- REACTOR CORE (SIGNAL) --- */
    .reactor-container {
        grid-column: 2 / 3;
        grid-row: 2 / 3;
        display: flex;
        justify-content: center;
        align-items: center;
        padding: 20px;
        background: radial-gradient(circle, rgba(0,0,0,0.8) 0%, transparent 70%);
        border: 1px solid rgba(255,255,255,0.05);
        position: relative;
    }
    
    /* Rotating Ring Animation */
    @keyframes spin { 100% { transform: rotate(360deg); } }
    .reactor-ring {
        position: absolute;
        width: 220px; height: 220px;
        border: 1px dashed rgba(255,255,255,0.1);
        border-radius: 50%;
        animation: spin 20s linear infinite;
    }
    
    .signal-core {
        text-align: center;
        z-index: 2;
    }
    .sig-text {
        font-family: var(--font-display);
        font-size: 64px;
        font-weight: 800;
        line-height: 1;
        text-shadow: 0 0 20px currentColor;
    }
    
    /* --- CHART HUD --- */
    .chart-hud {
        grid-column: 1 / -1;
        grid-row: 3 / 4;
        background: var(--panel-bg);
        border: 1px solid var(--border-color);
        position: relative;
        padding: 10px;
    }
    .hud-corner {
        position: absolute;
        width: 20px; height: 20px;
        border: 2px solid var(--tech-cyan);
        opacity: 0.5;
    }
    .tl { top: -1px; left: -1px; border-right: 0; border-bottom: 0; }
    .tr { top: -1px; right: -1px; border-left: 0; border-bottom: 0; }
    .bl { bottom: -1px; left: -1px; border-right: 0; border-top: 0; }
    .br { bottom: -1px; right: -1px; border-left: 0; border-top: 0; }

    /* --- COLOR UTILS --- */
    .cyan { color: var(--tech-cyan); }
    .gold { color: var(--tech-gold); }
    .white { color: #fff; }
    .red { color: var(--tech-red); }

</style>
""", unsafe_allow_html=True)

# --- DATA ---
CSV_FILE = "backtest_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=60)
def load_data():
    try:
        # Load from parent directory
        df = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', CSV_FILE), index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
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

# --- APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    curr_state = df['State'].iloc[-1]
    last_update = df.index[-1].strftime('%Y-%m-%d %H:%M')
    
    # Determine Styles
    if curr_state == "GOLD":
        sig_color = "gold"
        sig_glow = "rgba(255, 215, 0, 0.5)"
    elif curr_state in ["CASH", "WAIT"]:
        sig_color = "white"
        sig_glow = "rgba(255, 255, 255, 0.5)"
    else:
        sig_color = "cyan"
        sig_glow = "rgba(0, 240, 255, 0.5)"

    # --- COMMAND CENTER LAYOUT ---
    st.markdown('<div class="command-grid">', unsafe_allow_html=True)

    # 1. HEADER
    st.markdown(f"""
    <div class="header-bar">
        <div class="sys-title">EMRS // TACTICAL COMMAND</div>
        <div class="sys-status">
            SYSTEM STATUS: <span style="color:#0f0">NOMINAL</span> | 
            LAST SYNC: {last_update} | 
            MODE: <span style="color:var(--tech-cyan)">LIVE</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2. LEFT PANEL (METRICS A)
    st.markdown(f"""
    <div style="grid-column: 1/2; grid-row: 2/3; display:flex; flex-direction:column; gap:10px;">
        <div class="data-plate" style="border-left: 3px solid var(--tech-cyan);">
            <div class="plate-label">NET PROFIT</div>
            <div class="plate-value cyan">{sys_ret:,.0f}%</div>
            <div class="plate-sub">BTC: {btc_ret:,.0f}%</div>
        </div>
        <div class="data-plate">
            <div class="plate-label">SHARPE RATIO</div>
            <div class="plate-value">{sys_shrp:.2f}</div>
            <div class="plate-sub">RISK ADJ</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CENTER PANEL (REACTOR CORE SIGNAL)
    st.markdown(f"""
    <div class="reactor-container">
        <div class="reactor-ring" style="border-color:{sig_glow}"></div>
        <div class="signal-core">
            <div style="font-family:var(--font-mono); font-size:10px; letter-spacing:4px; margin-bottom:10px; color:#888;">ACTIVE SIGNAL</div>
            <div class="sig-text {sig_color}">{curr_state}</div>
            <div style="font-family:var(--font-mono); font-size:10px; color:{sig_glow}; margin-top:10px;">CONFIDENCE: HIGH</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4. RIGHT PANEL (METRICS B)
    st.markdown(f"""
    <div style="grid-column: 3/4; grid-row: 2/3; display:flex; flex-direction:column; gap:10px;">
        <div class="data-plate" style="border-left: 3px solid var(--tech-red);">
            <div class="plate-label">MAX DRAWDOWN</div>
            <div class="plate-value red">{sys_dd:.1f}%</div>
            <div class="plate-sub">PEAK-VALLEY</div>
        </div>
        <div class="data-plate">
            <div class="plate-label">OMEGA RATIO</div>
            <div class="plate-value">{sys_omega:.2f}</div>
            <div class="plate-sub">WIN/LOSS</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 5. BOTTOM PANEL (CHART HUD)
    st.markdown('<div class="chart-hud">', unsafe_allow_html=True)
    st.markdown('<div class="hud-corner tl"></div><div class="hud-corner tr"></div><div class="hud-corner bl"></div><div class="hud-corner br"></div>', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # Grid Lines (Technical Look)
    fig.update_layout(
        height=500, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=10, t=10, b=10),
        hovermode="x unified", showlegend=False,
        xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)', zeroline=False, color='#666'),
        yaxis=dict(type='log', showgrid=True, gridcolor='rgba(255,255,255,0.05)', zeroline=False, color='#666')
    )

    # System Line (Glowing)
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2),
        text=df['State'],
        hovertemplate='<span style="font-family:monospace">SYS: %{y:.2f}x | SIG: %{text}</span><extra></extra>'
    ))
    
    # BTC Line (Subtle)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1),
        hovertemplate='<span style="font-family:monospace; color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True) # Close chart-hud

    st.markdown('</div>', unsafe_allow_html=True) # Close command-grid