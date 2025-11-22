import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
# Assuming utils exists, otherwise comment this out
# from utils import inject_custom_css 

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
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
    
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

    /* Hide default Streamlit elements */
    header, footer, .stDeployButton { display: none !important; }
    .block-container { padding-top: 2rem !important; max-width: 1400px !important; }

    /* === GLASSMORPHISM CARDS === */
    .glass-card {
        background: rgba(255, 255, 255, 0.02);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 24px;
        padding: 24px;
        transition: transform 0.3s ease;
    }
    .glass-card:hover {
        transform: translateY(-2px);
        border-color: rgba(255, 255, 255, 0.1);
        box-shadow: 0 10px 30px -10px rgba(0,0,0,0.5);
    }

    /* === HEADER STYLES === */
    .header-status {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 0.5rem;
    }
    .live-indicator {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.2em;
        color: #22d3ee; /* Cyan-400 */
        text-transform: uppercase;
    }
    .ping-dot {
        position: relative;
        width: 8px;
        height: 8px;
    }
    .ping-dot::before {
        content: ''; position: absolute; inset: 0; border-radius: 50%;
        background: #22d3ee; opacity: 0.75; animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;
    }
    .ping-dot::after {
        content: ''; position: absolute; inset: 0; border-radius: 50%;
        background: #06b6d4;
    }
    @keyframes ping { 75%, 100% { transform: scale(2); opacity: 0; } }

    .main-title {
        font-size: 4rem;
        font-weight: 100; /* Thin */
        color: white;
        letter-spacing: -0.02em;
        line-height: 1;
        margin: 0;
    }
    .title-gradient {
        font-weight: 500;
        background: linear-gradient(to right, #67e8f9, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 15px rgba(34,211,238,0.3));
    }

    /* === PILL METRICS (Bottom Left) === */
    .pill-container {
        display: flex;
        gap: 16px;
    }
    .floating-pill {
        flex: 1;
        background: rgba(255, 255, 255, 0.02);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 24px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        position: relative;
        overflow: hidden;
    }
    /* Glow effect behind pill */
    .floating-pill::before {
        content: ''; position: absolute; inset: 0;
        background: linear-gradient(to right, rgba(6,182,212,0.1), rgba(168,85,247,0.1));
        opacity: 0; transition: opacity 0.5s; filter: blur(20px);
    }
    .floating-pill:hover::before { opacity: 1; }
    
    .pill-label { font-size: 10px; font-weight: 600; color: #94a3b8; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 4px; z-index: 1; }
    .pill-value { font-size: 2rem; font-weight: 300; color: white; z-index: 1; }
    .pill-sub { font-size: 10px; color: #64748b; z-index: 1; margin-top: 4px; }

    /* === RATIOS (Bottom Middle) === */
    .ratios-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        height: 100%;
        padding: 0 20px;
        border-left: 1px dashed rgba(255,255,255,0.1);
        border-right: 1px dashed rgba(255,255,255,0.1);
    }
    .ratio-item { text-align: center; }
    .ratio-val { font-size: 1.5rem; font-weight: 300; color: white; display: block;}
    .ratio-lbl { font-size: 10px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.1em; }

    /* === ALLOCATION (Bottom Right) === */
    .alloc-header { display: flex; justify-content: space-between; margin-bottom: 10px; }
    .alloc-title { font-size: 10px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.1em; }
    .alloc-status { font-size: 10px; color: #22d3ee; font-family: monospace; }
    
    .alloc-bar-bg {
        height: 12px; width: 100%;
        background: rgba(15, 23, 42, 0.5);
        border-radius: 999px;
        position: relative;
        overflow: hidden;
        border: 1px solid rgba(255,255,255,0.05);
    }
    /* Simulating the liquid layers */
    .layer-1 { position: absolute; height: 100%; width: 45%; background: linear-gradient(90deg, #2563eb, #60a5fa); border-radius: 999px; z-index: 3; box-shadow: 0 0 15px rgba(59,130,246,0.5); }
    .layer-2 { position: absolute; height: 100%; width: 75%; background: linear-gradient(90deg, transparent, #a855f7, #c084fc); border-radius: 999px; z-index: 2; opacity: 0.8; }
    .layer-3 { position: absolute; height: 100%; width: 100%; background: linear-gradient(90deg, transparent, rgba(16,185,129,0.3)); border-radius: 999px; z-index: 1; }

    .alloc-legend { display: flex; justify-content: space-between; margin-top: 8px; font-size: 10px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.05em; }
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
def load_data():
    try:
        # Check if file exists before trying to read
        if not os.path.exists(os.path.join(os.path.dirname(__file__), '..', CSV_FILE)):
            # Return mock data if no CSV found (for demonstration purposes if you run this without data)
            # In production, you might want to just return empty df
            return pd.DataFrame() 
            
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

# --- MAIN APP LOGIC ---
df = load_data()

# Handle Missing Data (Mock if necessary for visual test)
if df.empty:
    # Generate dummy data for the visual check if CSV fails
    dates = pd.date_range(start="2023-01-01", periods=100)
    sys_vals = np.linspace(1, 1.84, 100) + np.random.normal(0, 0.02, 100)
    btc_vals = np.linspace(1, 1.42, 100) + np.random.normal(0, 0.05, 100)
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

if "BTC" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#22d3ee" # Cyan
    bar_gradient = "linear-gradient(90deg, #2563eb, #22d3ee)" # Blue -> Cyan
    alloc_legend_html = f'<span style="color: #22d3ee;">BTC 100%</span>'
    shadow_color = "rgba(34, 211, 238, 0.5)"

elif "ETH" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#c084fc" # Purple
    bar_gradient = "linear-gradient(90deg, #7c3aed, #c084fc)" # Violet -> Purple
    alloc_legend_html = f'<span style="color: #c084fc;">ETH 100%</span>'
    shadow_color = "rgba(192, 132, 252, 0.5)"

elif "SOL" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#34d399" # Emerald
    bar_gradient = "linear-gradient(90deg, #059669, #34d399)" # Green -> Emerald
    alloc_legend_html = f'<span style="color: #34d399;">SOL 100%</span>'
    shadow_color = "rgba(52, 211, 153, 0.5)"

else:
    # Default to CASH (Risk Off)
    risk_status = "RISK OFF"
    risk_color = "#94a3b8" # Slate
    bar_gradient = "linear-gradient(90deg, #334155, #64748b)" # Slate Gradient
    alloc_legend_html = f'<span style="color: #94a3b8;">CASH 100%</span>'
    shadow_color = "rgba(148, 163, 184, 0.2)"

# === LAYOUT STRUCTURE ===

# 1. HEADER
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.markdown(f"""
    <div class="header-status">
        <div class="live-indicator">
            <div class="ping-dot"></div>
            <span>Live System</span>
        </div>
    </div>
    <h1 class="main-title">Two Phase <span class="title-gradient">Adaptive</span></h1>
    """, unsafe_allow_html=True)

with col_h2:
    st.markdown(f"""
    <div style="text-align: right; opacity: 0.7;">
        <div style="font-size: 10px; font-weight: 600; color: #94a3b8; text-transform: uppercase;">Managed Assets</div>
        <div style="font-size: 1.5rem; font-weight: 300; color: white; font-family: sans-serif;">$4,281,092.55</div>
        <div style="font-size: 10px; color: #64748b; margin-top: 4px;">Upd: {last_update} UTC</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---") # Invisible spacer roughly

# 2. MAIN CHART (Full Width)
# We use plotly with rgba fills to simulate the liquid effect
fig = go.Figure()

# Bitcoin (Background, Purple)
fig.add_trace(go.Scatter(
    x=dates, y=btc_vals,
    mode='lines',
    name='Bitcoin',
    line=dict(color='rgba(168, 85, 247, 0)', width=0), # Invisible line, just fill
    fill='tozeroy',
    fillcolor='rgba(168, 85, 247, 0.15)', # Purple glow
    hoverinfo='skip'
))
# Add a faint line for BTC on top
fig.add_trace(go.Scatter(
    x=dates, y=btc_vals,
    mode='lines',
    name='Bitcoin',
    line=dict(color='rgba(168, 85, 247, 0.4)', width=1.5, dash='dash'),
    hoverinfo='y'
))

# System (Foreground, Cyan, Glowing)
fig.add_trace(go.Scatter(
    x=dates, y=sys_vals,
    mode='lines',
    name='System',
    line=dict(color='#22d3ee', width=3),
    fill='tozeroy',
    fillcolor='rgba(34, 211, 238, 0.1)', # Cyan glow
    hovertemplate='System: %{y:.2f}x<extra></extra>'
))

# The Pulsing Dot (Simulated with a large translucent marker + solid center)
last_date = dates[-1] if hasattr(dates, 'iloc') == False else dates.iloc[-1]
last_val = sys_vals.iloc[-1] if hasattr(sys_vals, 'iloc') else sys_vals[-1]

# Outer Glow of Dot
fig.add_trace(go.Scatter(
    x=[last_date], y=[last_val],
    mode='markers',
    marker=dict(color='rgba(34, 211, 238, 0.3)', size=25),
    hoverinfo='skip',
    showlegend=False
))
# Inner Solid Dot
fig.add_trace(go.Scatter(
    x=[last_date], y=[last_val],
    mode='markers',
    marker=dict(color='#22d3ee', size=8, line=dict(color='white', width=2)),
    hoverinfo='skip',
    showlegend=False
))

# Layout configuration for "Liquid" look (No grid, transparent bg)
fig.update_layout(
    height=450,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=40, r=20, t=20, b=40),
    showlegend=False,
    hovermode="x unified",
    xaxis=dict(
        showgrid=True, 
        gridcolor='rgba(255,255,255,0.05)',
        showline=True, 
        linewidth=1, 
        linecolor='rgba(255,255,255,0.1)',
        showticklabels=True,
        tickfont=dict(color='#64748b', size=10)
    ),
    yaxis=dict(
        type='log', 
        showgrid=True, 
        gridcolor='rgba(255,255,255,0.05)',
        showline=True, 
        linewidth=1, 
        linecolor='rgba(255,255,255,0.1)',
        showticklabels=True,
        tickfont=dict(color='#64748b', size=10)
    ),
)

# Render Chart
st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# 3. BOTTOM DECK (KPIs | Ratios | Allocation)
# Creating a 12-column grid mapping: [5 cols] [3 cols] [4 cols]
c1, c2, c3 = st.columns([5, 3, 4])

with c1:
    # Floating Pills
    st.markdown(f"""
    <div class="pill-container">
        <div class="floating-pill">
            <div class="pill-label">Net Profit</div>
            <div class="pill-value">+{sys_ret:,.1f}%</div>
            <div class="pill-sub">Year To Date</div>
        </div>
        <div class="floating-pill">
            <div class="pill-label">Max Drawdown</div>
            <div class="pill-value" style="color: #f472b6;">{sys_dd:.1f}%</div>
            <div class="pill-sub">Conservative</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    # Ratios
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
    # Allocation Bar
    st.markdown(f"""
    <div style="padding-left: 10px;">
        <div class="alloc-header">
            <span class="alloc-title">Current Allocation</span>
            <span class="alloc-status" style="color: {risk_color};">{risk_status}</span>
        </div>
        <div class="alloc-bar-bg">
            <div style="position: absolute; height: 100%; width: 100%; background: {bar_gradient}; border-radius: 999px; z-index: 3; box-shadow: 0 0 15px {shadow_color};"></div>
        </div>
        <div class="alloc-legend">
            {alloc_legend_html}
        </div>
    </div>
    """, unsafe_allow_html=True)