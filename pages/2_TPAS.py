import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="TPAS | Liquid Aether",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- LIQUID AETHER CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    
    /* === GLOBAL & BACKGROUND === */
    .stApp {
        background-color: #030712;
        font-family: 'Inter', sans-serif;
    }

    /* Atmospheric Glows (Fixed Background) */
    .glow-container {
        position: fixed;
        top: 0; left: 0; width: 100%; height: 100%;
        z-index: -1;
        pointer-events: none;
        overflow: hidden;
    }
    .glow-blob {
        position: absolute;
        border-radius: 50%;
        filter: blur(120px);
        opacity: 0.4;
    }
    .blob-1 { top: -20%; left: 10%; width: 600px; height: 600px; background: rgba(37, 99, 235, 0.15); animation: pulse 8s infinite alternate; }
    .blob-2 { bottom: -10%; right: 10%; width: 500px; height: 500px; background: rgba(147, 51, 234, 0.15); animation: pulse 12s infinite alternate; }
    .blob-3 { top: 40%; left: 40%; width: 300px; height: 300px; background: rgba(6, 182, 212, 0.05); }

    @keyframes pulse {
        0% { opacity: 0.3; transform: scale(1); }
        100% { opacity: 0.5; transform: scale(1.1); }
    }

    /* Hide specific Streamlit elements */
    .stDeployButton { display: none !important; }
    footer { display: none !important; }
    
    .block-container { padding-top: 1rem !important; max-width: 1400px !important; }

    /* === HEADER STYLES === */
    .header-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        width: 100%;
        padding-top: 1rem;
    }

    .main-title {
        font-size: 4rem;
        font-weight: 200;
        color: white;
        letter-spacing: -0.02em;
        line-height: 1;
        margin: 0;
        text-shadow: 0 0 20px rgba(255, 255, 255, 0.1);
    }
    .title-gradient {
        font-weight: 700;
        background: linear-gradient(to right, #67e8f9, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 25px rgba(34,211,238,0.6));
    }

    .lorem-text {
        text-align: left;
        color: #e2e8f0;
        font-size: 1rem;
        font-weight: 500;
        letter-spacing: 0.05em;
        margin-top: 0.5rem;
        width: 100%;
        opacity: 0.9;
        text-shadow: 0 0 10px rgba(226, 232, 240, 0.3);
    }

    /* Top Right Info Block */
    .top-right-info {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 6px;
    }
    
    /* Live Indicator */
    .live-indicator {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 0.1em;
        color: #22d3ee; /* Cyan-400 */
        text-transform: uppercase;
        background: rgba(34, 211, 238, 0.15);
        padding: 8px 16px;
        border-radius: 99px;
        border: 1px solid rgba(34, 211, 238, 0.4);
        box-shadow: 0 0 20px rgba(34, 211, 238, 0.4);
        text-shadow: 0 0 8px rgba(34, 211, 238, 0.8);
    }
    .ping-dot {
        position: relative;
        width: 8px;
        height: 8px;
        background: #22d3ee;
        border-radius: 50%;
        box-shadow: 0 0 10px #22d3ee;
    }
    .ping-dot::after {
        content: ''; position: absolute; inset: -4px; border-radius: 50%;
        background: #22d3ee; opacity: 0.4; animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;
    }
    @keyframes ping { 75%, 100% { transform: scale(2); opacity: 0; } }

    .update-text {
        font-size: 11px;
        font-weight: 600;
        color: #94a3b8;
        font-family: monospace;
        text-shadow: 0 0 5px rgba(148, 163, 184, 0.5);
    }

    /* === PILL METRICS === */
    .pill-container {
        display: flex;
        gap: 16px;
    }
    .floating-pill {
        flex: 1;
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 24px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        position: relative;
        overflow: hidden;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
    }
    
    .pill-glow-cyan {
        box-shadow: 0 0 40px -5px rgba(34, 211, 238, 0.2);
        border-color: rgba(34, 211, 238, 0.3);
    }

    .floating-pill::before {
        content: ''; position: absolute; inset: 0;
        background: linear-gradient(to right, rgba(6,182,212,0.15), rgba(168,85,247,0.15));
        opacity: 0; transition: opacity 0.5s; filter: blur(20px);
    }
    .floating-pill:hover::before { opacity: 1; }
    
    .pill-label { 
        font-size: 11px; font-weight: 800; color: #cbd5e1; 
        letter-spacing: 0.15em; text-transform: uppercase; margin-bottom: 6px; z-index: 1; 
        text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
    }
    .pill-value { 
        font-size: 2.2rem; font-weight: 600; color: white; z-index: 1; 
        text-shadow: 0 0 25px rgba(255, 255, 255, 0.6);
    }
    .pill-sub { 
        font-size: 11px; font-weight: 600; color: #94a3b8; z-index: 1; margin-top: 4px; 
        text-shadow: 0 0 8px rgba(148, 163, 184, 0.4);
    }

    /* === RATIOS === */
    .ratios-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        height: 100%;
        padding: 0 20px;
        border-left: 1px dashed rgba(255,255,255,0.2);
        border-right: 1px dashed rgba(255,255,255,0.2);
    }
    .ratio-item { text-align: center; }
    .ratio-val { 
        font-size: 1.6rem; font-weight: 600; color: white; display: block;
        text-shadow: 0 0 20px rgba(255, 255, 255, 0.5);
    }
    .ratio-lbl { 
        font-size: 11px; font-weight: 800; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.15em; 
        text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
    }

    /* === ALLOCATION === */
    .allocation-container {
        padding: 20px;
        border-radius: 24px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        background: rgba(255, 255, 255, 0.02);
        transition: all 0.3s ease;
    }
    
    .alloc-header { display: flex; justify-content: space-between; margin-bottom: 10px; }
    .alloc-title { 
        font-size: 11px; font-weight: 800; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.15em; 
        text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
    }
    .alloc-status { font-size: 11px; font-family: monospace; font-weight: 800; letter-spacing: 0.05em; }
    
    .alloc-bar-bg {
        height: 12px; width: 100%;
        background: rgba(15, 23, 42, 0.6);
        border-radius: 999px;
        position: relative;
        overflow: hidden;
        border: 1px solid rgba(255,255,255,0.1);
        box-shadow: inset 0 2px 4px rgba(0,0,0,0.3);
    }
    .alloc-legend { 
        display: flex; justify-content: space-between; margin-top: 8px; 
        font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
        text-shadow: 0 0 12px rgba(255, 255, 255, 0.3); 
    }
</style>

<!-- Background Blobs -->
<div class="glow-container">
    <div class="glow-blob blob-1"></div>
    <div class="glow-blob blob-2"></div>
    <div class="glow-blob blob-3"></div>
</div>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=60)
def load_data(file_path):
    try:
        if not os.path.exists(os.path.join(os.path.dirname(__file__), '..', file_path)):
            return pd.DataFrame() 
            
        df = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', file_path), index_col="Date", parse_dates=True)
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

# --- MAIN APP LOGIC ---
df = load_data(CSV_FILE)

if df.empty:
    dates = pd.date_range(start="2023-01-01", periods=100)
    sys_vals = pd.Series(np.linspace(1, 1.84, 100) + np.random.normal(0, 0.02, 100))
    btc_vals = pd.Series(np.linspace(1, 1.42, 100) + np.random.normal(0, 0.05, 100))
    
    # Mock States
    states = pd.Series(["BTC"] * 100)
    states.iloc[20:40] = "CASH"
    states.iloc[70:80] = "CASH"
    
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = 84.3, 2.85, 3.12, 2.45, -12.4
    btc_ret = 42.1
    current_position = "BTC_LONG"
    last_update = "2023-12-15 14:30"
else:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    dates = df.index
    sys_vals = df['System_Equity']
    btc_vals = df['BTC_Equity']
    
    # Get states from dataframe
    states = df['State']
    
    raw_state = df['State'].iloc[-1]
    if pd.isna(raw_state) or raw_state is None:
        current_position = "CASH"
    else:
        current_position = str(raw_state).replace("MDS_", "").replace("MRS_", "")
    
    try:
        last_update = df.index[-1].strftime('%Y-%m-%d %H:%M')
    except:
        last_update = str(df.index[-1])[:16]

# --- DYNAMIC ALLOCATION LOGIC ---
pos_upper = current_position.upper()

# Default Styles
risk_status = "RISK OFF"
risk_color = "#94a3b8" 
bar_gradient = "linear-gradient(90deg, #334155, #64748b)"
alloc_legend_html = f'<span style="color: #94a3b8;">CASH 100%</span>'
shadow_color = "rgba(148, 163, 184, 0.2)"
alloc_box_shadow = "0 0 25px rgba(148, 163, 184, 0.15)" 

if "BTC" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#22d3ee" 
    bar_gradient = "linear-gradient(90deg, #2563eb, #22d3ee)"
    alloc_legend_html = f'<span style="color: #22d3ee;">BTC 100%</span>'
    shadow_color = "rgba(34, 211, 238, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(34, 211, 238, 0.25), inset 0 0 20px rgba(34, 211, 238, 0.1)"

elif "ETH" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#c084fc" 
    bar_gradient = "linear-gradient(90deg, #7c3aed, #c084fc)"
    alloc_legend_html = f'<span style="color: #c084fc;">ETH 100%</span>'
    shadow_color = "rgba(192, 132, 252, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(192, 132, 252, 0.25), inset 0 0 20px rgba(192, 132, 252, 0.1)"

elif "SOL" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#34d399" 
    bar_gradient = "linear-gradient(90deg, #059669, #34d399)"
    alloc_legend_html = f'<span style="color: #34d399;">SOL 100%</span>'
    shadow_color = "rgba(52, 211, 153, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(52, 211, 153, 0.25), inset 0 0 20px rgba(52, 211, 153, 0.1)"

# === LAYOUT STRUCTURE ===

# 1. HEADER
st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Two-Phase</span> Adaptive System</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Live Model</span>
            </div>
            <div class="update-text">Upd: {last_update} UTC</div>
        </div>
    </div>
    <div class="lorem-text">lorem ipsum lorem ipsum lorem ipsum lorem ipsum lorem ipsum</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---") 

# 2. MAIN CHART
fig = go.Figure()

# Bitcoin (Background)
fig.add_trace(go.Scatter(
    x=dates, y=btc_vals,
    mode='lines',
    name='Bitcoin',
    line=dict(color='rgba(168, 85, 247, 0.5)', width=1.5, dash='dash'),
    hovertemplate='BTC: %{y:.2f}<extra></extra>'
))

# System - Base (White Line, always visible for Cash periods)
fig.add_trace(go.Scatter(
    x=dates, y=sys_vals,
    mode='lines',
    name='System', # Re-added name for tooltips, but keep legend hidden
    line=dict(color='#ffffff', width=2),
    showlegend=False, 
    hoverinfo='skip' 
))

# System - Risk On Overlay (Blue Line)
is_risk_on = ~states.astype(str).str.contains("CASH|WAIT", case=False, na=False)
sys_risk_on = sys_vals.copy()
sys_risk_on[~is_risk_on] = np.nan

fig.add_trace(go.Scatter(
    x=dates, y=sys_risk_on,
    mode='lines',
    name='System',
    line=dict(color='#22d3ee', width=2),
    hovertemplate='System: %{y:.2f}<extra></extra>'
))

# --- GLOW EFFECT GENERATION (Improved) ---
# We will generate two sets of glow bands:
# 1. White Glow (Base): Uses the full `sys_vals` data. 
# 2. Cyan Glow (Risk On): Uses `sys_risk_on` data. 
# To prevent the "weird line", we ensure the Cyan glow fills against ITSELF (previous Cyan band),
# not against the White glow or a zero baseline.

glow_steps = 12
glow_step_size = 0.05 # Increased spread to 5% for better visibility on log scale

# --- WHITE GLOW (Underlay, always there) ---
# Anchor for White Glow (Lowest Band)
white_bottom = sys_vals * (1 - (glow_steps * glow_step_size))
fig.add_trace(go.Scatter(x=dates, y=white_bottom, mode='lines', line=dict(width=0), hoverinfo='skip', showlegend=False))

# Build White Glow Upwards
for i in range(glow_steps - 1, -1, -1):
    fill_alpha = 0.05 * (1 - (i / glow_steps)) # Faint white glow
    y_data = sys_vals * (1 - (i * glow_step_size))
    
    fig.add_trace(go.Scatter(
        x=dates, y=y_data,
        mode='lines',
        line=dict(width=0),
        fill='tonexty', 
        fillcolor=f'rgba(255, 255, 255, {fill_alpha:.3f})',
        hoverinfo='skip',
        showlegend=False
    ))

# --- CYAN GLOW (Overlay, Risk On Only) ---
# To work correctly without "weird lines", we need a separate anchor for Cyan.
# Cyan Anchor (Lowest Band, Masked)
cyan_bottom = sys_risk_on * (1 - (glow_steps * glow_step_size))
fig.add_trace(go.Scatter(x=dates, y=cyan_bottom, mode='lines', line=dict(width=0), hoverinfo='skip', showlegend=False))

# Build Cyan Glow Upwards (Filling to previous Cyan band)
for i in range(glow_steps - 1, -1, -1):
    fill_alpha = 0.15 * (1 - (i / glow_steps)) # Stronger cyan glow
    y_data = sys_risk_on * (1 - (i * glow_step_size))
    
    fig.add_trace(go.Scatter(
        x=dates, y=y_data,
        mode='lines',
        line=dict(width=0),
        fill='tonexty', # Fills to the previous CYAN trace
        fillcolor=f'rgba(34, 211, 238, {fill_alpha:.3f})',
        hoverinfo='skip',
        showlegend=False
    ))

fig.update_layout(
    height=450,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=40, r=20, t=20, b=40),
    showlegend=True,
    legend=dict(
        yanchor="top",
        y=0.99,
        xanchor="left",
        x=0.01,
        bgcolor="rgba(0,0,0,0)",
        font=dict(color='#cbd5e1', size=12, family="Inter")
    ),
    hovermode="x unified",
    xaxis=dict(
        title=dict(text="Date", font=dict(color='#e2e8f0', size=12, family="Inter")),
        showgrid=True, 
        gridcolor='rgba(255,255,255,0.08)',
        showline=True, 
        linewidth=1, 
        linecolor='rgba(255,255,255,0.2)',
        showticklabels=True,
        tickfont=dict(color='#cbd5e1', size=11, family="Inter")
    ),
    yaxis=dict(
        title=dict(text="Equity (Log)", font=dict(color='#e2e8f0', size=12, family="Inter")),
        type='log',
        dtick=1, # AUTOSCALING KEY: Forces ticks at powers of 10 (1, 10, 100, 1000...)
        showgrid=True, 
        gridcolor='rgba(255,255,255,0.08)',
        showline=True, 
        linewidth=1, 
        linecolor='rgba(255,255,255,0.2)',
        showticklabels=True,
        tickfont=dict(color='#cbd5e1', size=11, family="Inter")
    ),
)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# 3. BOTTOM DECK
c1, c2, c3 = st.columns([5, 3, 4])

with c1:
    st.markdown(f"""
    <div class="pill-container">
        <div class="floating-pill pill-glow-cyan">
            <div class="pill-label">Net Profit</div>
            <div class="pill-value">+{sys_ret:,.1f}%</div>
            <div class="pill-sub">To Date</div>
        </div>
        <div class="floating-pill">
            <div class="pill-label">Max Drawdown</div>
            <div class="pill-value" style="color: #f472b6; text-shadow: 0 0 25px rgba(244, 114, 182, 0.5);">{sys_dd:.1f}%</div>
            <div class="pill-sub">Conservative</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="ratios-container">
        <div class="ratio-item">
            <span class="ratio-val">{sys_omega:.2f}</span>
            <span class="ratio-lbl">Omega</span>
        </div>
        <div class="ratio-item">
            <span class="ratio-val">{sys_sort:.2f}</span>
            <span class="ratio-lbl">Sortino</span>
        </div>
        <div class="ratio-item">
            <span class="ratio-val">{sys_shrp:.2f}</span>
            <span class="ratio-lbl">Sharpe</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="allocation-container" style="box-shadow: {alloc_box_shadow};">
        <div class="alloc-header">
            <span class="alloc-title">Current Allocation</span>
            <span class="alloc-status" style="color: {risk_color}; text-shadow: 0 0 15px {risk_color};">{risk_status}</span>
        </div>
        <div class="alloc-bar-bg">
            <div style="position: absolute; height: 100%; width: 100%; background: {bar_gradient}; border-radius: 999px; z-index: 3; box-shadow: 0 0 20px {shadow_color};"></div>
        </div>
        <div class="alloc-legend">
            {alloc_legend_html}
        </div>
    </div>
    """, unsafe_allow_html=True)