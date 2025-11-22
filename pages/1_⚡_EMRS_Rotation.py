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

# --- CSS FOR ALIGNMENT & AESTHETICS ---
st.markdown("""
<style>
    /* FORCE CARDS TO BE IDENTICAL */
    .metric-card {
        background: transparent;
        padding: 15px 0;
        border-bottom: 1px solid #222;
        position: relative;
        height: 100px; /* Fixed height for perfect alignment */
        display: flex;
        flex-direction: column;
        justify-content: space-between; /* Push label top, sub bottom */
    }
    .metric-card::after {
        content: ''; position: absolute; bottom: -1px; left: 0; width: 0%; height: 1px;
        background: linear-gradient(90deg, #FF0080, #00F0FF);
        transition: width 0.5s ease;
    }
    .metric-card:hover::after { width: 100%; }
    
    .metric-label {
        font-family: 'Space Grotesk', sans-serif; font-size: 11px; color: #555; 
        text-transform: uppercase; letter-spacing: 2px; margin: 0;
    }
    .metric-value { 
        font-family: 'Space Grotesk', sans-serif; 
        font-size: 38px; font-weight: 500; /* Slightly smaller to fit */
        letter-spacing: -1px; line-height: 1.1;
        margin: 5px 0;
    }
    .metric-sub { 
        font-family: 'Inter', sans-serif; font-size: 12px; color: #444; 
        margin: 0;
    }
    
    /* SIGNAL COLORS & GLOWS */
    .sig-active { 
        color: #00F0FF; 
        text-shadow: 0 0 30px rgba(0, 240, 255, 0.6);
        background: linear-gradient(to bottom, #00F0FF, #0080FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .sig-cash { 
        color: #FFFFFF; 
        text-shadow: 0 0 30px rgba(255, 255, 255, 0.6);
        background: linear-gradient(to bottom, #FFFFFF, #AAAAAA);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .sig-gold { 
        color: #FFD700; 
        text-shadow: 0 0 30px rgba(255, 215, 0, 0.6);
        background: linear-gradient(to bottom, #FFD700, #FFAA00);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    /* GLASSMORPHISM CONTAINER */
    .signal-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        margin-top: 50px;
        margin-bottom: 30px;
        text-align: center;
        
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 20px;
        padding: 40px 80px;
        width: fit-content;
        margin-left: auto;
        margin-right: auto;
        
        box-shadow: 0 0 40px rgba(0,0,0,0.5);
        transition: all 0.5s ease;
        position: relative;
        overflow: hidden;
    }
    
    /* DYNAMIC GLOW ANIMATION */
    @keyframes pulse-glow {
        0% { box-shadow: 0 0 20px var(--glow-color), inset 0 0 20px var(--glow-color); }
        50% { box-shadow: 0 0 40px var(--glow-color), inset 0 0 40px var(--glow-color); }
        100% { box-shadow: 0 0 20px var(--glow-color), inset 0 0 20px var(--glow-color); }
    }
    
    .signal-container.glow-active { --glow-color: rgba(0, 240, 255, 0.15); animation: pulse-glow 3s infinite; border-color: rgba(0, 240, 255, 0.3); }
    .signal-container.glow-cash { --glow-color: rgba(255, 255, 255, 0.15); animation: pulse-glow 3s infinite; border-color: rgba(255, 255, 255, 0.3); }
    .signal-container.glow-gold { --glow-color: rgba(255, 215, 0, 0.15); animation: pulse-glow 3s infinite; border-color: rgba(255, 215, 0, 0.3); }

    .signal-label {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 12px;
        color: #888;
        letter-spacing: 6px;
        text-transform: uppercase;
        margin-bottom: 15px;
        opacity: 0.8;
    }
    .signal-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 90px;
        font-weight: 800;
        letter-spacing: -3px;
        line-height: 1;
        padding: 0 20px;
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
    
    # Determine Signal Class & Glow
    if curr_state == "GOLD":
        sig_class = "sig-gold"
        glow_class = "glow-gold"
    elif curr_state in ["CASH", "WAIT"]:
        sig_class = "sig-cash"
        glow_class = "glow-cash"
    else:
        sig_class = "sig-active"
        glow_class = "glow-active"

    # HEADER
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">QUANTITATIVE STRATEGY</div>
            <div class="main-title grad-palette-text">EXTENDED MAJORS ROTATION</div>
        </div>
        <div style="text-align:right;">
            <div class="live-pill"><div class="live-dot"></div> LIVE EXECUTION</div>
            <div style="font-family:'Space Grotesk'; font-size:10px; color:#444; margin-top:5px;">UPDATED: {last_update}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # METRICS (NOW PERFECTLY ALIGNED)
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value grad-cyan-text">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value text-silver">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adjusted</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value text-silver">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Prot.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value text-silver">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value grad-pink-text">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
    </div>
    
    <!-- CENTERED PREMIUM SIGNAL DISPLAY -->
    <div class="signal-container {glow_class}">
        <div class="signal-label">CURRENT SIGNAL</div>
        <div class="signal-value {sig_class}">{curr_state}</div>
    </div>
    """, unsafe_allow_html=True)

    # CHART
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # GLOW LAYERS
    for i in range(1, 15):
        width = 2 + (i * 0.5)
        opacity = 0.08 - (i * 0.005)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#7F00FF', width=width), 
            opacity=opacity, hoverinfo='skip'
        ))

    # CORE SYSTEM LINE
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2.5),
        text=df['State'],
        hovertemplate='<b>System: %{y:.2f}x</b><br><span style="color:#888">Signal:</span> <span style="color:#fff; font-family: monospace">%{text}</span><extra></extra>'
    ))

    # BTC LINE
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    # LAYOUT
    fig.update_layout(
        height=700, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        hovermode="x unified", showlegend=False,
        
        xaxis=dict(title=dict(text="TIME (YEARS)", font=dict(family='Space Grotesk', size=10, color='#333')), showgrid=False, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12)),
        yaxis=dict(title=dict(text="LOG EQUITY", font=dict(family='Space Grotesk', size=10, color='#333')), type='log', showgrid=True, gridcolor='#111', gridwidth=1, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12), tickvals=[1, 10, 100, 1000], ticktext=["1x", "10x", "100x", "1000x"])
    )
    
    # LABELS
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(x=last_x, y=np.log10(last_sys), xref="x", yref="y", text=" SYSTEM", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=14, color="#00F0FF"))
    fig.add_annotation(x=last_x, y=np.log10(last_btc), xref="x", yref="y", text=" BTC", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=12, color="#444"))
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)