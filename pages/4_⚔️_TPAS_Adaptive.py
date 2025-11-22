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

# --- LIGHT PINK THEME ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Sora:wght@400;500;600;700;800&display=swap');
    
    /* === PINK PALETTE === */
    :root {
        --primary-pink: #E91E8C;
        --soft-pink: #FF6B9D;
        --light-pink: #FFB4D1;
        --pale-pink: #FFE4F0;
        --bg-light: #FAFAFA;
        --bg-white: #FFFFFF;
        --text-dark: #2D2D2D;
        --text-medium: #6B6B6B;
        --text-light: #9B9B9B;
    }
    
    /* === GLOBAL === */
    .main { 
        background: var(--bg-light);
        padding: 2rem 3rem !important;
    }
    
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 2rem !important;
        max-width: 100% !important;
    }
    
    /* === TOP STATUS === */
    .top-status {
        display: flex;
        align-items: center;
        gap: 16px;
        margin-bottom: 1rem;
    }
    
    .live-badge {
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 600;
        color: var(--primary-pink);
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .live-dot {
        width: 8px;
        height: 8px;
        background: var(--primary-pink);
        border-radius: 50%;
        animation: pulse 2s ease-in-out infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    
    .last-updated {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        color: var(--text-light);
        letter-spacing: 0.3px;
    }
    
    /* === TITLE === */
    .main-title {
        font-family: 'Sora', sans-serif;
        font-size: clamp(36px, 4vw, 56px);
        font-weight: 400;
        line-height: 1.2;
        color: var(--text-dark);
        margin: 0 0 2rem 0;
    }
    
    .main-title .highlight {
        font-weight: 700;
        background: linear-gradient(135deg, var(--primary-pink), var(--soft-pink));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    /* === CHART SECTION === */
    .chart-container {
        background: var(--bg-white);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 2rem;
        box-shadow: 0 2px 12px rgba(233, 30, 140, 0.06);
        position: relative;
    }
    
    /* === METRICS GRID === */
    .metrics-row {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 20px;
        margin-bottom: 2rem;
    }
    
    .metric-box {
        background: var(--bg-white);
        border-radius: 12px;
        padding: 24px 20px;
        box-shadow: 0 2px 12px rgba(233, 30, 140, 0.06);
    }
    
    .metric-label {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 600;
        color: var(--text-medium);
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 12px;
    }
    
    .metric-value {
        font-family: 'Sora', sans-serif;
        font-size: 32px;
        font-weight: 600;
        line-height: 1;
        color: var(--text-dark);
    }
    
    .metric-subtext {
        font-family: 'Inter', sans-serif;
        font-size: 12px;
        color: var(--text-light);
        margin-top: 6px;
    }
    
    .metric-value.positive {
        color: var(--primary-pink);
    }
    
    .metric-value.negative {
        color: var(--text-medium);
    }
    
    /* === ALLOCATION SECTION === */
    .allocation-container {
        background: var(--bg-white);
        border-radius: 12px;
        padding: 24px;
        box-shadow: 0 2px 12px rgba(233, 30, 140, 0.06);
    }
    
    .allocation-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
    }
    
    .allocation-title {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 600;
        color: var(--text-medium);
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .risk-indicator {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        font-weight: 600;
        color: var(--primary-pink);
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .allocation-bar {
        width: 100%;
        height: 32px;
        background: linear-gradient(90deg, 
            var(--primary-pink) 0%,
            var(--soft-pink) 50%,
            var(--light-pink) 100%);
        border-radius: 8px;
        position: relative;
        overflow: hidden;
    }
    
    .allocation-label {
        position: absolute;
        left: 50%;
        top: 50%;
        transform: translate(-50%, -50%);
        font-family: 'Inter', sans-serif;
        font-size: 13px;
        font-weight: 600;
        color: white;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* === LEGEND === */
    .legend-container {
        position: absolute;
        top: 24px;
        right: 24px;
        display: flex;
        flex-direction: column;
        gap: 8px;
    }
    
    .legend-item {
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'Inter', sans-serif;
        font-size: 12px;
        color: var(--text-medium);
    }
    
    .legend-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
    }
    
    .legend-dot.system {
        background: var(--primary-pink);
    }
    
    .legend-dot.bitcoin {
        background: var(--light-pink);
    }
    
    .legend-performance {
        font-weight: 600;
        margin-left: 4px;
    }
    
    .legend-performance.positive {
        color: var(--primary-pink);
    }
    
    /* === RESPONSIVE === */
    @media (max-width: 1200px) {
        .metrics-row {
            grid-template-columns: repeat(3, 1fr);
        }
    }
    
    @media (max-width: 768px) {
        .main {
            padding: 1.5rem !important;
        }
        
        .metrics-row {
            grid-template-columns: 1fr;
        }
        
        .legend-container {
            position: static;
            flex-direction: row;
            margin-top: 16px;
        }
    }
    
    /* === ANIMATIONS === */
    @keyframes fadeIn {
        from {
            opacity: 0;
            transform: translateY(10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .metric-box, .chart-container, .allocation-container {
        animation: fadeIn 0.5s ease-out backwards;
    }
    
    .metric-box:nth-child(1) { animation-delay: 0.05s; }
    .metric-box:nth-child(2) { animation-delay: 0.1s; }
    .metric-box:nth-child(3) { animation-delay: 0.15s; }
    .metric-box:nth-child(4) { animation-delay: 0.2s; }
    .metric-box:nth-child(5) { animation-delay: 0.25s; }
    .chart-container { animation-delay: 0.1s; }
    .allocation-container { animation-delay: 0.3s; }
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
    except: 
        return pd.DataFrame()

def calc_metrics(s):
    if s.empty: 
        return 0, 0, 0, 0, 0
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
        current_position = "CASH"
    elif "MDS" in str(raw_state):
        # Extract asset from MDS state (e.g., "MDS_BTC" -> "BTC")
        current_position = str(raw_state).replace("MDS_", "").replace("MRS_", "")
    else:
        current_position = str(raw_state)
    
    try:
        last_update = df.index[-1].strftime('%Y-%m-%d %H:%M')
    except:
        last_update = str(df.index[-1])[:16]
    
    # Calculate YTD return
    ytd_start = df.index[0]
    ytd_return = sys_ret  # Using net return for Year to Date

    # --- TOP STATUS ---
    st.markdown(f"""
    <div class="top-status">
        <div class="live-badge">
            <div class="live-dot"></div>
            <span>LIVE SYSTEM</span>
        </div>
        <div class="last-updated">Last Updated: {last_update} UTC</div>
    </div>
    """, unsafe_allow_html=True)

    # --- TITLE ---
    st.markdown("""
    <h1 class="main-title">Two Phase <span class="highlight">Adaptive</span></h1>
    """, unsafe_allow_html=True)

    # --- CHART ---
    st.markdown('<div class="chart-container">', unsafe_allow_html=True)
    
    # Add legend in top right
    st.markdown(f"""
    <div class="legend-container">
        <div class="legend-item">
            <div class="legend-dot system"></div>
            <span>System <span class="legend-performance positive">+{sys_ret:.1f}%</span></span>
        </div>
        <div class="legend-item">
            <div class="legend-dot bitcoin"></div>
            <span>Bitcoin <span class="legend-performance positive">+{btc_ret:.1f}%</span></span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']
    btc_vals = df['BTC_Equity']

    # System line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, 
        mode='lines',
        name='System',
        line=dict(color='#E91E8C', width=2.5),
        hovertemplate='<b>System</b><br>%{y:.2f}x<extra></extra>'
    ))

    # Bitcoin line
    fig.add_trace(go.Scatter(
        x=dates, y=btc_vals,
        mode='lines',
        name='Bitcoin',
        line=dict(color='#FFB4D1', width=2),
        hovertemplate='<b>Bitcoin</b><br>%{y:.2f}x<extra></extra>'
    ))
    
    # Pulsing dot at latest system point
    fig.add_trace(go.Scatter(
        x=[dates[-1]],
        y=[vals.iloc[-1]],
        mode='markers',
        name='Current',
        marker=dict(
            color='#E91E8C',
            size=10,
            line=dict(color='white', width=2)
        ),
        hoverinfo='skip',
        showlegend=False
    ))

    fig.update_layout(
        height=400,
        template="plotly_white",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(233, 30, 140, 0.08)',
            gridwidth=1,
            zeroline=False,
            color='#9B9B9B',
            tickfont=dict(family='Inter', size=10)
        ),
        yaxis=dict(
            type='log',
            showgrid=True,
            gridcolor='rgba(233, 30, 140, 0.08)',
            gridwidth=1,
            zeroline=False,
            color='#9B9B9B',
            tickfont=dict(family='Inter', size=10),
            range=[np.log10(0.8), np.log10(max(vals.max(), btc_vals.max()) * 1.2)]
        )
    )
    
    fig.update_layout(
        hoverlabel=dict(
            bgcolor="white",
            bordercolor="#E91E8C",
            font_family="Inter",
            font_size=11
        )
    )
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

    # --- METRICS ROW ---
    st.markdown(f"""
    <div class="metrics-row">
        <div class="metric-box">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value positive">+{sys_ret:.1f}%</div>
            <div class="metric-subtext">Year to Date</div>
        </div>
        <div class="metric-box">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value negative">{sys_dd:.1f}%</div>
            <div class="metric-subtext">Conservative</div>
        </div>
        <div class="metric-box">
            <div class="metric-label">Omega</div>
            <div class="metric-value">{sys_omega:.2f}</div>
        </div>
        <div class="metric-box">
            <div class="metric-label">Sortino</div>
            <div class="metric-value">{sys_sort:.2f}</div>
        </div>
        <div class="metric-box">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value">{sys_shrp:.2f}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- ALLOCATION ---
    st.markdown(f"""
    <div class="allocation-container">
        <div class="allocation-header">
            <div class="allocation-title">Current Allocation</div>
            <div class="risk-indicator">Risk ON</div>
        </div>
        <div class="allocation-bar">
            <div class="allocation-label">{current_position} 100%</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
else:
    st.error("⚠️ Data unavailable. Check connection to data source.")