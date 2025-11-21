import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os
import time

# ==========================================
# 1. PAGE CONFIG & ULTRAMODERN STYLING
# ==========================================
st.set_page_config(page_title="TPAS | AlphaNatt", page_icon="⚔️", layout="wide", initial_sidebar_state="collapsed")

# Injecting the "AlphaNatt" Brand DNA directly
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;700&display=swap');
    
    /* GLOBAL */
    .stApp { background-color: #050505; font-family: 'Space Grotesk', sans-serif; }
    h1, h2, h3, h4, h5, h6, p, div { font-family: 'Space Grotesk', sans-serif; }
    
    /* HEADER */
    .header-container { display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px; padding-bottom: 20px; border-bottom: 1px solid #222; }
    .sub-title { font-size: 12px; color: #666; letter-spacing: 3px; text-transform: uppercase; margin-bottom: 5px; }
    .main-title { font-size: 42px; font-weight: 700; line-height: 1; letter-spacing: -1px; }
    
    /* LIVE INDICATOR */
    .live-pill { display: flex; align-items: center; background: rgba(20, 255, 0, 0.1); border: 1px solid rgba(20, 255, 0, 0.3); padding: 5px 12px; border-radius: 20px; font-size: 11px; color: #4ade80; letter-spacing: 1px; }
    .live-dot { width: 6px; height: 6px; background: #4ade80; border-radius: 50%; margin-right: 8px; box-shadow: 0 0 10px #4ade80; animation: blink 2s infinite; }
    
    /* GRADIENTS */
    .grad-palette-text { background: linear-gradient(to right, #fff, #888); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .grad-cyan-text { background: linear-gradient(to right, #00F0FF, #0099FF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; text-shadow: 0 0 30px rgba(0, 240, 255, 0.3); }
    .grad-pink-text { background: linear-gradient(to right, #FF0080, #BD00FF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .text-silver { color: #e0e0e0; text-shadow: 0 0 15px rgba(255,255,255,0.2); }
    
    /* SIGNAL GLOWS */
    .sig-mds { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.6); font-weight: bold; }
    .sig-mrs { color: #BD00FF; text-shadow: 0 0 20px rgba(189, 0, 255, 0.6); font-weight: bold; }
    .sig-cash { color: #FFD700; text-shadow: 0 0 20px rgba(255, 215, 0, 0.6); font-weight: bold; }
    
    /* METRIC CARDS */
    .metric-container { display: grid; grid-template-columns: repeat(6, 1fr); gap: 15px; margin-bottom: 40px; }
    .metric-card { background: linear-gradient(145deg, #0a0a0a, #111); border: 1px solid #222; border-radius: 12px; padding: 20px 15px; display: flex; flex-direction: column; justify-content: space-between; height: 110px; transition: transform 0.2s; }
    .metric-card:hover { border-color: #333; transform: translateY(-2px); }
    .metric-label { font-size: 10px; color: #555; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 5px; }
    .metric-value { font-size: 26px; font-weight: 600; letter-spacing: -0.5px; margin-bottom: 2px; }
    .metric-sub { font-size: 11px; color: #444; font-family: monospace; }
    
    @keyframes blink { 0% { opacity: 1; } 50% { opacity: 0.4; } 100% { opacity: 1; } }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. LOGIC (CACHED & ROBUST)
# ==========================================
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=0)
def load_data(file_path):
    try:
        # Check mod time to break cache on file update
        if not os.path.exists(file_path): return pd.DataFrame()
        
        df = pd.read_csv(file_path, index_col="Date", parse_dates=True)
        df = df.sort_index()
        df = df[df.index >= TRADING_START_DATE]
        
        if not df.empty:
            # Rebase to 1.0 safely
            start_sys = df['System_Equity'].iloc[0]
            start_btc = df['BTC_Equity'].iloc[0]
            if start_sys > 0.000001: df['System_Equity'] = df['System_Equity'] / start_sys
            if start_btc > 0.000001: df['BTC_Equity'] = df['BTC_Equity'] / start_btc
                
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
    pos_sum, neg_sum = daily[daily>0].sum(), abs(daily[daily<0].sum())
    omega = pos_sum/neg_sum if neg_sum!=0 else 0
    return net, sharpe, sortino, omega, mdd

# ==========================================
# 3. EXECUTION & RENDER
# ==========================================
csv_path = os.path.join(os.path.dirname(__file__), '..', CSV_FILE)
if not os.path.exists(csv_path): csv_path = CSV_FILE # Fallback for same-folder

# Trigger re-run if file changes
last_mod = os.path.getmtime(csv_path) if os.path.exists(csv_path) else 0
df = load_data(csv_path)

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    raw_state = df['State'].iloc[-1]
    if "MDS" in raw_state: sys_desc, sig_style = "MOMENTUM", "sig-mds"
    elif "MRS" in raw_state: sys_desc, sig_style = "TACTICAL", "sig-mrs"
    else: sys_desc, sig_style = "NEUTRAL", "sig-cash"
        
    last_update = df.index[-1].strftime('%Y-%m-%d')

    # --- HEADER RENDER ---
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">ADAPTIVE QUANTITATIVE SYSTEM</div>
            <div class="main-title grad-palette-text">TPAS ENGINE</div>
        </div>
        <div class="live-pill">
            <div class="live-dot"></div> LIVE EXECUTION 
            <span style="color:#666; margin-left:10px; font-family:monospace;">{last_update}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- METRICS RENDER (GRID) ---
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
            <div class="metric-sub">Downside Vol</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value text-silver">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Ratio</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value grad-pink-text">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="metric-card" style="border-color: #222;">
            <div class="metric-label">Active State</div>
            <div class="metric-value {sig_style}" style="font-size:22px;">{raw_state}</div>
            <div class="metric-sub">{sys_desc}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- PLOTLY RENDER ---
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']
    
    # The "Simulation Lines" - Faded background aesthetics
    # (Mathematically irrelevant, visually creates depth)
    for i in range(1, 8):
        fig.add_trace(go.Scatter(
            x=dates, y=vals * (1 - (i * 0.08)), 
            mode='lines', 
            line=dict(color='#BD00FF', width=1), 
            opacity=0.05, 
            hoverinfo='skip'
        ))

    # Main System Line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, 
        mode='lines', 
        name='TPAS', 
        line=dict(color='#00F0FF', width=3, shape='spline'), # Neon Cyan
        text=df['State'], 
        hovertemplate='<b style="color:#00F0FF">TPAS: %{y:.2f}x</b><br>State: %{text}<extra></extra>'
    ))
    
    # Benchmark Line
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], 
        mode='lines', 
        name='BTC', 
        line=dict(color='#444', width=1.5, dash='dot'), 
        hovertemplate='BTC: %{y:.2f}x<extra></extra>'
    ))

    fig.update_layout(
        height=650,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Space Grotesk", color="#666"),
        margin=dict(l=0, r=50, t=30, b=40),
        hovermode="x unified",
        showlegend=False,
        xaxis=dict(showgrid=False, color='#444'),
        yaxis=dict(type='log', gridcolor='#1a1a1a', side='right', color='#444', tickprefix="x")
    )
    
    # Annotations for the "High Tech" feel
    fig.add_annotation(x=dates[-1], y=np.log10(vals.iloc[-1]), text=" TPAS", xshift=10, font=dict(color="#00F0FF", size=14, family="Space Grotesk"), showarrow=False, xanchor="left")
    fig.add_annotation(x=dates[-1], y=np.log10(df['BTC_Equity'].iloc[-1]), text=" BTC", xshift=10, font=dict(color="#444", size=12, family="Space Grotesk"), showarrow=False, xanchor="left")

    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("SYSTEM OFFLINE. DATA MISSING.")