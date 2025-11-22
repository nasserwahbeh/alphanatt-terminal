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
    page_title="EMRS | AlphaNatt",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_custom_css()

# --- ULTRAMODERN CSS THEME ---
st.markdown("""
<style>
    /* --- VARIABLES --- */
    :root {
        --glass-bg: rgba(15, 20, 35, 0.65);
        --glass-border: 1px solid rgba(255, 255, 255, 0.08);
        --neon-cyan: #00F0FF;
        --neon-gold: #FFD700;
        --neon-pink: #FF0080;
        --text-primary: #E0E0E0;
        --text-secondary: #9090A0;
        --font-display: 'Space Grotesk', sans-serif;
        --font-body: 'Inter', sans-serif;
    }

    /* --- GLOBAL ANIMATED BACKGROUND --- */
    .stApp {
        background: radial-gradient(circle at 50% 0%, #1a1a2e 0%, #000000 100%);
        background-attachment: fixed;
    }
    
    /* --- ANIMATIONS --- */
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    @keyframes pulse-glow {
        0% { box-shadow: 0 0 15px var(--glow-color); }
        50% { box-shadow: 0 0 30px var(--glow-color); }
        100% { box-shadow: 0 0 15px var(--glow-color); }
    }

    /* --- LAYOUT CONTAINERS --- */
    .dashboard-container {
        max_width: 1600px;
        margin: 0 auto;
        padding: 20px;
        animation: fadeInUp 0.8s ease-out;
    }

    /* --- HEADER --- */
    .header-section {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        margin-bottom: 40px;
        padding-bottom: 20px;
        border-bottom: 1px solid rgba(255,255,255,0.1);
    }
    .main-title {
        font-family: var(--font-display);
        font-size: 48px;
        font-weight: 700;
        letter-spacing: -2px;
        background: linear-gradient(90deg, #fff, #aaa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1;
    }
    .sub-title {
        font-family: var(--font-display);
        font-size: 12px;
        letter-spacing: 4px;
        color: var(--neon-cyan);
        margin-bottom: 5px;
        text-transform: uppercase;
    }

    /* --- METRICS GRID --- */
    .metrics-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 20px;
        margin-bottom: 40px;
    }
    
    .glass-card {
        background: var(--glass-bg);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: var(--glass-border);
        border-radius: 16px;
        padding: 20px;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }
    .glass-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        border-color: rgba(255,255,255,0.2);
    }
    
    .metric-label {
        font-family: var(--font-display);
        font-size: 11px;
        color: var(--text-secondary);
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 5px;
    }
    .metric-value {
        font-family: var(--font-display);
        font-size: 28px;
        font-weight: 600;
        color: var(--text-primary);
        letter-spacing: -1px;
    }
    .metric-sub {
        font-family: var(--font-body);
        font-size: 11px;
        color: #666;
        margin-top: 5px;
    }

    /* --- SIGNAL CONTAINER --- */
    .signal-wrapper {
        display: flex;
        justify-content: center;
        margin-bottom: 40px;
    }
    .signal-glass {
        background: rgba(0,0,0,0.4);
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 24px;
        padding: 30px 80px;
        text-align: center;
        position: relative;
        overflow: hidden;
        transition: all 0.5s ease;
    }
    
    /* Dynamic Glows */
    .glow-gold { --glow-color: rgba(255, 215, 0, 0.2); animation: pulse-glow 3s infinite; border-color: rgba(255, 215, 0, 0.4); }
    .glow-cash { --glow-color: rgba(255, 255, 255, 0.15); animation: pulse-glow 3s infinite; border-color: rgba(255, 255, 255, 0.4); }
    .glow-active { --glow-color: rgba(0, 240, 255, 0.2); animation: pulse-glow 3s infinite; border-color: rgba(0, 240, 255, 0.4); }

    .sig-val {
        font-family: var(--font-display);
        font-size: 72px;
        font-weight: 800;
        letter-spacing: -2px;
        line-height: 1;
        background: linear-gradient(180deg, #fff, #888);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .sig-val.gold { background: linear-gradient(180deg, #FFD700, #FFAA00); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .sig-val.active { background: linear-gradient(180deg, #00F0FF, #0080FF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    
    /* --- CHART CONTAINER --- */
    .chart-glass {
        background: var(--glass-bg);
        backdrop-filter: blur(10px);
        border: var(--glass-border);
        border-radius: 20px;
        padding: 20px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.3);
    }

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
    last_update = df.index[-1].strftime('%Y-%m-%d')
    
    # Determine Styles
    if curr_state == "GOLD":
        glow_class = "glow-gold"
        text_class = "gold"
    elif curr_state in ["CASH", "WAIT"]:
        glow_class = "glow-cash"
        text_class = "" # Default white gradient
    else:
        glow_class = "glow-active"
        text_class = "active"

    # --- DASHBOARD LAYOUT ---
    st.markdown('<div class="dashboard-container">', unsafe_allow_html=True)

    # 1. HEADER
    st.markdown(f"""
    <div class="header-section">
        <div>
            <div class="sub-title">QUANTITATIVE STRATEGY</div>
            <div class="main-title">EXTENDED MAJORS ROTATION</div>
        </div>
        <div style="text-align:right;">
            <div class="live-pill" style="border:1px solid #333; padding:5px 10px; border-radius:20px; font-size:10px; color:#888; letter-spacing:1px;">
                <span style="color:#0f0;">●</span> LIVE EXECUTION
            </div>
            <div style="font-family:'Space Grotesk'; font-size:10px; color:#555; margin-top:5px;">UPDATED: {last_update}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2. METRICS GRID
    st.markdown(f"""
    <div class="metrics-grid">
        <div class="glass-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value" style="color:#00F0FF;">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="glass-card">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adjusted</div>
        </div>
        <div class="glass-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Prot.</div>
        </div>
        <div class="glass-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>
        <div class="glass-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value" style="color:#FF0080;">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. SIGNAL DISPLAY
    st.markdown(f"""
    <div class="signal-wrapper">
        <div class="signal-glass {glow_class}">
            <div class="metric-label" style="margin-bottom:10px; opacity:0.7;">CURRENT SIGNAL</div>
            <div class="sig-val {text_class}">{curr_state}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4. CHART
    st.markdown('<div class="chart-glass">', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # Glow Lines
    for i in range(1, 10):
        width = 1 + (i * 0.5)
        opacity = 0.05 - (i * 0.005)
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#5e35b1', width=width), 
            opacity=opacity, hoverinfo='skip'
        ))

    # Main Line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2),
        text=df['State'],
        hovertemplate='<b>System: %{y:.2f}x</b><br><span style="color:#888">Signal:</span> %{text}<extra></extra>'
    ))

    # BTC Line
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#444', width=1, dash='dot'),
        hovertemplate='BTC: %{y:.2f}x<extra></extra>'
    ))

    fig.update_layout(
        height=600, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=0, t=20, b=20),
        hovermode="x unified", showlegend=False,
        xaxis=dict(showgrid=False, zeroline=False, color='#555'),
        yaxis=dict(type='log', showgrid=True, gridcolor='rgba(255,255,255,0.05)', zeroline=False, color='#555')
    )
    
    # Annotations
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    fig.add_annotation(x=last_x, y=np.log10(last_sys), xref="x", yref="y", text=" SYSTEM", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=12, color="#00F0FF"))

    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown('</div></div>', unsafe_allow_html=True) # Close chart-glass and dashboard-container