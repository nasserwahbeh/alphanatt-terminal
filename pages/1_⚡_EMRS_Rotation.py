import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os
import textwrap

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS | COCKPIT",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

inject_custom_css()

# --- CINEMATIC CSS THEME ---
st.markdown(textwrap.dedent("""
<style>
    /* --- VARIABLES --- */
    :root {
        --bg-dark: #000000;
        --glass-panel: rgba(20, 20, 20, 0.6);
        --border-edge: 1px solid rgba(255, 255, 255, 0.08);
        --neon-cyan: #00F0FF;
        --neon-gold: #FFD700;
        --neon-red: #FF0055;
        --font-mono: 'JetBrains Mono', monospace;
        --font-display: 'Space Grotesk', sans-serif;
    }

    /* --- GLOBAL ATMOSPHERE --- */
    .stApp {
        background-color: var(--bg-dark);
        background-image: radial-gradient(circle at 50% -20%, rgba(0, 240, 255, 0.05), transparent 60%);
    }
    
    /* Remove default padding */
    .main .block-container {
        padding-top: 1rem;
        padding-left: 1rem;
        padding-right: 1rem;
        max-width: 100%;
    }

    /* --- COCKPIT STRIP (TOP) --- */
    .cockpit-strip {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: var(--glass-panel);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-bottom: 1px solid rgba(255,255,255,0.1);
        padding: 15px 30px;
        border-radius: 0 0 20px 20px;
        margin-bottom: 20px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        position: relative;
        overflow: hidden;
    }
    
    /* Neon Line at bottom of strip */
    .cockpit-strip::after {
        content: '';
        position: absolute;
        bottom: 0; left: 0; width: 100%; height: 1px;
        background: linear-gradient(90deg, transparent, var(--neon-cyan), transparent);
        opacity: 0.5;
    }

    /* --- MODULES --- */
    .module-group {
        display: flex;
        gap: 40px;
    }
    
    .metric-module {
        display: flex;
        flex-direction: column;
    }
    .mod-label {
        font-family: var(--font-mono);
        font-size: 9px;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 2px;
    }
    .mod-value {
        font-family: var(--font-mono);
        font-size: 24px;
        color: #eee;
        font-weight: 500;
        line-height: 1;
    }
    .mod-sub {
        font-family: var(--font-mono);
        font-size: 9px;
        color: #444;
        margin-top: 2px;
    }

    /* --- SIGNAL CORE (CENTER) --- */
    .signal-core {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        position: absolute;
        left: 50%;
        transform: translateX(-50%);
        text-align: center;
    }
    .sig-label {
        font-family: var(--font-display);
        font-size: 10px;
        letter-spacing: 6px;
        color: #888;
        margin-bottom: 5px;
        opacity: 0.8;
    }
    .sig-value {
        font-family: var(--font-display);
        font-size: 56px;
        font-weight: 800;
        line-height: 0.9;
        letter-spacing: -2px;
        text-shadow: 0 0 30px currentColor;
    }
    
    /* --- IMMERSIVE CHART CONTAINER --- */
    .chart-container {
        width: 100%;
        height: 75vh;
        position: relative;
        border: var(--border-edge);
        border-radius: 10px;
        background: rgba(10,10,10,0.3);
        overflow: hidden;
    }
    
    /* Grid Overlay on Chart */
    .chart-container::before {
        content: '';
        position: absolute;
        top: 0; left: 0; width: 100%; height: 100%;
        background-image: 
            linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px);
        background-size: 100px 100px;
        pointer-events: none;
        z-index: 1;
    }

    /* --- UTILS --- */
    .cyan { color: var(--neon-cyan); }
    .gold { color: var(--neon-gold); }
    .red { color: var(--neon-red); }
    .white { color: #fff; }

</style>
"""), unsafe_allow_html=True)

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
    
    # Determine Styles
    if curr_state == "GOLD":
        sig_color = "gold"
    elif curr_state in ["CASH", "WAIT"]:
        sig_color = "white"
    else:
        sig_color = "cyan"

    # --- COCKPIT STRIP ---
    st.markdown(textwrap.dedent(f"""
    <div class="cockpit-strip">
        <!-- LEFT WING -->
        <div class="module-group">
            <div class="metric-module">
                <div class="mod-label">NET PROFIT</div>
                <div class="mod-value cyan">{sys_ret:,.0f}%</div>
                <div class="mod-sub">BTC: {btc_ret:,.0f}%</div>
            </div>
            <div class="metric-module">
                <div class="mod-label">SHARPE</div>
                <div class="mod-value">{sys_shrp:.2f}</div>
                <div class="mod-sub">RISK ADJ</div>
            </div>
        </div>

        <!-- CENTER CORE -->
        <div class="signal-core">
            <div class="sig-label">ACTIVE SIGNAL</div>
            <div class="sig-value {sig_color}">{curr_state}</div>
        </div>

        <!-- RIGHT WING -->
        <div class="module-group" style="text-align:right;">
            <div class="metric-module">
                <div class="mod-label">MAX DRAWDOWN</div>
                <div class="mod-value red">{sys_dd:.1f}%</div>
                <div class="mod-sub">PEAK-VALLEY</div>
            </div>
            <div class="metric-module">
                <div class="mod-label">OMEGA</div>
                <div class="mod-value">{sys_omega:.2f}</div>
                <div class="mod-sub">WIN/LOSS</div>
            </div>
        </div>
    </div>
    """), unsafe_allow_html=True)

    # --- IMMERSIVE CHART ---
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    fig.update_layout(
        height=700, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=0, t=0, b=0),
        hovermode="x unified", showlegend=False,
        xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.03)', zeroline=False, color='#444'),
        yaxis=dict(type='log', showgrid=True, gridcolor='rgba(255,255,255,0.03)', zeroline=False, color='#444', side='right')
    )

    # System Line (Bright)
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2),
        text=df['State'],
        hovertemplate='<span style="font-family:monospace">SYS: %{y:.2f}x</span><extra></extra>'
    ))
    
    # BTC Line (Faint)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1),
        hovertemplate='<span style="font-family:monospace; color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)