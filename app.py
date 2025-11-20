import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS | AlphaNatt",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- ULTRAMODERN CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@300;400;800&display=swap');

    /* CORE THEME */
    .stApp { background-color: #000000; font-family: 'Inter', sans-serif; }
    #MainMenu, footer, header { visibility: hidden; }
    
    /* TYPOGRAPHY & GRADIENTS */
    .text-gradient-cyan {
        background: linear-gradient(135deg, #00F0FF 0%, #0066FF 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .text-gradient-pink {
        background: linear-gradient(135deg, #FF0080 0%, #FF4D4D 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .text-gradient-silver {
        background: linear-gradient(135deg, #FFF 0%, #888 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }

    /* HEADER */
    .main-header {
        font-family: 'JetBrains Mono', monospace;
        font-size: 14px; color: #555; letter-spacing: 4px; text-transform: uppercase;
        margin-bottom: 5px;
        border-bottom: 1px solid #111;
        padding-bottom: 10px;
    }
    .main-title {
        font-family: 'Inter', sans-serif; font-size: 64px; font-weight: 800;
        line-height: 1.1; margin-bottom: 10px; letter-spacing: -2px;
    }
    .live-badge {
        font-family: 'JetBrains Mono', monospace; font-size: 12px;
        color: #00F0FF; border: 1px solid rgba(0, 240, 255, 0.3);
        padding: 4px 10px; border-radius: 4px; display: inline-block;
        text-shadow: 0 0 10px rgba(0, 240, 255, 0.5);
        margin-bottom: 40px;
    }

    /* METRIC CARDS */
    .metric-container {
        display: grid; grid-template-columns: repeat(6, 1fr); gap: 15px; margin-bottom: 50px;
    }
    .metric-card {
        background: rgba(10, 10, 10, 0.6);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px; padding: 20px;
        backdrop-filter: blur(10px);
        transition: transform 0.2s ease;
    }
    .metric-card:hover { transform: translateY(-2px); border-color: #333; }
    
    .metric-label {
        font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #666; 
        text-transform: uppercase; margin-bottom: 8px; letter-spacing: 1px;
    }
    .metric-value {
        font-family: 'Inter', sans-serif; font-size: 28px; font-weight: 800; letter-spacing: -1px;
    }
    .metric-sub { font-size: 12px; color: #555; margin-top: 4px; font-weight: 400; }
    
    /* SIGNAL BADGE */
    .signal-box {
        height: 100%; display: flex; align-items: center; justify-content: center;
        background: linear-gradient(180deg, rgba(20,20,20,0.5) 0%, rgba(0,0,0,1) 100%);
        border: 1px solid #222; border-radius: 12px;
    }
    .badge-text {
        font-family: 'JetBrains Mono', monospace; font-size: 18px; font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)

# --- MATH & DATA ---
CSV_FILE = "backtest_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=3600)
def load_data():
    try:
        df = pd.read_csv(CSV_FILE, index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
        return df
    except: return pd.DataFrame()

def calc_advanced_metrics(s):
    if s.empty: return 0,0,0,0,0
    net_profit = (s.iloc[-1] - 1) * 100
    daily = s.pct_change().dropna()
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    neg_ret = daily[daily < 0]
    sortino = (daily.mean() / neg_ret.std()) * np.sqrt(365) if neg_ret.std() != 0 else 0
    dd = (s - s.cummax()) / s.cummax()
    max_dd = dd.min() * 100
    pos_sum = daily[daily > 0].sum()
    neg_sum = abs(daily[daily < 0].sum())
    omega = pos_sum / neg_sum if neg_sum != 0 else 0
    return net_profit, sharpe, sortino, omega, max_dd

# --- MAIN APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_advanced_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_advanced_metrics(df['BTC_Equity'])
    curr_state = df['State'].iloc[-1]
    
    # Signal Styling
    if curr_state in ["CASH", "WAIT", "WARMUP"]:
        sig_color = "#FFD700"
        sig_glow = "rgba(255, 215, 0, 0.4)"
    else:
        sig_color = "#00F0FF"
        sig_glow = "rgba(0, 240, 255, 0.4)"

    # 1. HEADER
    st.markdown('<div class="main-header">EMRS // SYSTEM DASHBOARD</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="main-title text-gradient-silver">Majors Rotation</div>
    <div class="live-badge">● SYSTEM ONLINE</div>
    """, unsafe_allow_html=True)

    # 2. METRICS GRID
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value text-gradient-cyan">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value text-gradient-silver">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adj.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value text-gradient-silver">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Adj.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value text-gradient-silver">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value text-gradient-pink">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="metric-card" style="padding:0; background:none; border:none;">
             <div class="signal-box" style="box-shadow: 0 0 20px {sig_glow}; border-color: {sig_color};">
                <div class="badge-text" style="color: {sig_color};">{curr_state}</div>
             </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHARTING
    fig = go.Figure()
    dates = df.index
    values = df['System_Equity']

    # A. Precision Glow (Tight & Intense)
    # 15 Layers, very small width increments for "Laser" look
    for i in range(1, 15):
        width = 1.5 + (i * 0.5) # Tighter increment
        opacity = 0.05          # Very subtle per layer
        fig.add_trace(go.Scatter(
            x=dates, y=values, mode='lines',
            line=dict(color='#00F0FF', width=width),
            opacity=opacity, hoverinfo='skip', showlegend=False
        ))

    # B. Core System Line
    fig.add_trace(go.Scatter(
        x=dates, y=values, mode='lines', name='System',
        line=dict(color='#FFFFFF', width=1.5), # White core for contrast
        hovertemplate='<b style="color:#00F0FF">System: %{y:.2f}x</b>'
    ))

    # C. BTC Line (Dark & Dotted)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span>'
    ))

    # D. Current State Marker
    fig.add_trace(go.Scatter(
        x=[dates[-1]], y=[values.iloc[-1]],
        mode='markers', marker=dict(color='#000', size=12, line=dict(width=2, color='#00F0FF')),
        hoverinfo='skip', showlegend=False
    ))

    # E. Layout Polish
    fig.update_layout(
        height=650,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=50, t=20, b=0), # Added right margin for labels
        hovermode="x unified",
        showlegend=False, # Hiding legend, using direct labels
        
        xaxis=dict(showgrid=False, zeroline=False, color='#333'),
        yaxis=dict(type='log', showgrid=False, zeroline=False, color='#333') # NO GRID
    )
    
    # F. DIRECT LABELS (Annotations)
    last_date = dates[-1]
    last_sys = values.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_date, y=np.log10(last_sys) if fig.layout.yaxis.type == 'log' else last_sys,
        xref="x", yref="y", text=" SYSTEM", 
        showarrow=False, xanchor="left", font=dict(family="JetBrains Mono", size=12, color="#00F0FF")
    )
    fig.add_annotation(
        x=last_date, y=np.log10(last_btc) if fig.layout.yaxis.type == 'log' else last_btc,
        xref="x", yref="y", text=" BTC", 
        showarrow=False, xanchor="left", font=dict(family="JetBrains Mono", size=12, color="#444")
    )

    st.plotly_chart(fig, use_container_width=True)