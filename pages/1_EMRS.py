import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import requests
from io import StringIO
import sys
import os
import time
from datetime import datetime, timezone

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS | AlphaNatt",
    page_icon=" ",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- GITHUB CONFIG (PRIVATE REPO) ---
GITHUB_RAW_URL = "https://raw.githubusercontent.com/nasserwahbeh/alphanatt-terminal/main/backtest_results.csv"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

# --- SIDEBAR SETTINGS ---
with st.sidebar:
    st.header("⚙️ Settings")
    auto_refresh = st.toggle("🔴 Live Updates", value=False, help="Automatically refresh data")
    refresh_rate = st.slider("Refresh Interval (h)", 1, 24, 24)
    cache_ttl = st.slider("Cache TTL (h)", 1, 24, 24, help="How long to cache data before fetching fresh")
    
    if st.button("🔄 Force Refresh"):
        st.cache_data.clear()
        st.rerun()
    
    st.markdown("---")
    st.caption("Data fetched directly from GitHub")

# --- INJECT THEME ---
inject_custom_css()

# --- PAGE-SPECIFIC CSS ---
st.markdown("""
<style>
    .pill-container { display: flex; gap: 16px; }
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
    
    .pending-badge {
        display: inline-block;
        background: rgba(251, 191, 36, 0.2);
        color: #fbbf24;
        font-size: 9px;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
        margin-left: 8px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        border: 1px solid rgba(251, 191, 36, 0.3);
    }
</style>
""", unsafe_allow_html=True)


# --- DATA LOADING ---
TRADING_START_DATE = "2020-01-01"

def fetch_csv_from_github(url: str, token: str = None) -> pd.DataFrame:
    try:
        headers = {}
        if token:
            headers["Authorization"] = f"token {token}"
        cache_buster = f"?t={int(time.time())}"
        response = requests.get(url + cache_buster, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Try to read with first column as index (most common case)
        try:
            df = pd.read_csv(StringIO(response.text), index_col=0, parse_dates=True)
            return df
        except Exception:
            pass
        
        # Fallback: read without index, then find date column
        df = pd.read_csv(StringIO(response.text))
        
        # Try to find the date column
        date_col = None
        for col in ['Date', 'date', 'Timestamp', 'timestamp', 'time']:
            if col in df.columns:
                date_col = col
                break
        
        if date_col is None:
            # Use first column
            date_col = df.columns[0]
        
        df[date_col] = pd.to_datetime(df[date_col])
        df.set_index(date_col, inplace=True)
        
        return df
    except Exception as e:
        st.error(f"Failed to fetch data: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_data(url: str, token: str = None, _cache_key: int = 0) -> pd.DataFrame:
    df = fetch_csv_from_github(url, token)
    if df.empty:
        return df
    df = df[df.index >= TRADING_START_DATE]
    if not df.empty:
        start_sys = df['System_Equity'].iloc[0]
        start_btc = df['BTC_Equity'].iloc[0]
        if start_sys > 0.000001:
            df['System_Equity'] = df['System_Equity'] / start_sys
        if start_btc > 0.000001:
            df['BTC_Equity'] = df['BTC_Equity'] / start_btc
    return df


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


def detect_pending_state(df):
    """
    Detect if the last row is a pending state (bar open, equity not yet realized).
    Returns True if last two rows have identical equity values.
    """
    if len(df) < 2:
        return False
    
    last_eq = df['System_Equity'].iloc[-1]
    prev_eq = df['System_Equity'].iloc[-2]
    
    # If equity is exactly the same, today's return hasn't been applied yet
    return abs(last_eq - prev_eq) < 1e-10


# --- MAIN APP LOGIC ---
if not GITHUB_TOKEN:
    st.error("⚠️ Missing `GITHUB_TOKEN` in Streamlit secrets.")
    st.stop()

cache_key = int(time.time() // (cache_ttl*3600))
df = load_data(GITHUB_RAW_URL, GITHUB_TOKEN, _cache_key=cache_key)

# Crypto states for classification
CRYPTO_STATES = {'BTC', 'ETH', 'SOL', 'XRP', 'BNB', 'DOGE', 'ADA', 'LINK', 'HYPE', 'SUI'}

if df.empty:
    st.warning("⚠️ Could not fetch data from GitHub.")
    st.stop()
else:
    # Detect if today's data is pending
    is_pending = detect_pending_state(df)
    
    # For metrics calculation, exclude pending row if present
    df_confirmed = df.iloc[:-1] if is_pending else df
    
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df_confirmed['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df_confirmed['BTC_Equity'])
    
    dates = df.index
    sys_vals = df['System_Equity']
    btc_vals = df['BTC_Equity']
    states = df['State']
    
    # Current allocation = TODAY's signal (last row, even if pending)
    raw_state = df['State'].iloc[-1]
    if pd.isna(raw_state) or raw_state is None:
        current_position = "CASH"
    else:
        current_position = str(raw_state).replace("MDS_", "").replace("MRS_", "")
    
    try:
        last_update = df.index[-1].strftime('%Y-%m-%d')
    except:
        last_update = str(df.index[-1])[:10]


# --- DYNAMIC ALLOCATION LOGIC ---
pos_upper = str(current_position).upper()

risk_status = "RISK OFF"
risk_color = "#94a3b8" 
bar_gradient = "linear-gradient(90deg, #334155, #64748b)"
alloc_legend_html = f'<span style="color: #94a3b8;">CASH 100%</span>'
shadow_color = "rgba(148, 163, 184, 0.2)"
alloc_box_shadow = "0 0 25px rgba(148, 163, 184, 0.15)" 

if "GOLD" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#FFD700"
    bar_gradient = "linear-gradient(90deg, #FDB931, #FFD700)"
    alloc_legend_html = f'<span style="color: #FFD700;">GOLD 100%</span>'
    shadow_color = "rgba(255, 215, 0, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(255, 215, 0, 0.25), inset 0 0 20px rgba(255, 215, 0, 0.1)"
elif "CASH" in pos_upper or "WAIT" in pos_upper or "WARMUP" in pos_upper:
    pass  # Already set to default
else:
    risk_status = "RISK ON"
    risk_color = "#22d3ee"
    bar_gradient = "linear-gradient(90deg, #0099FF, #00F0FF)"
    alloc_legend_html = f'<span style="color: #00F0FF;">{pos_upper} 100%</span>'
    shadow_color = "rgba(0, 240, 255, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(0, 240, 255, 0.25), inset 0 0 20px rgba(0, 240, 255, 0.1)"


# === LAYOUT ===
fetch_time = datetime.now(timezone.utc).strftime('%H:%M UTC')
pending_badge = '<span class="pending-badge">LIVE</span>' if is_pending else ""

st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Extended Majors</span> Rotation System</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Live Model</span>
            </div>
            <div class="update-text">Data: {last_update}{pending_badge} | Fetched: {fetch_time}</div>
        </div>
    </div>
    <div class="lorem-text">
    A sophisticated cryptocurrency rotation system that dynamically allocates capital to the strongest trending major cryptocurrencies (and gold) using multi-layered 
    relative strength analysis and adaptive filtering techniques. Model optimized for robustness using Optuna ; Cross-validated for out-of-sample performance.
</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---") 

# === MAIN CHART ===
fig = go.Figure()

# Bitcoin (Background)
fig.add_trace(go.Scatter(
    x=dates, y=btc_vals,
    mode='lines',
    name='Bitcoin',
    line=dict(color='rgba(168, 85, 247, 0.5)', width=1.5, dash='dash'),
    hovertemplate='BTC: %{y:.2f}<extra></extra>'
))

# =============================================================================
# BUILD COLOR-CODED SEGMENT TRACES
# Segment from X-1 to X is colored based on state[X] (what we hold ON day X)
# =============================================================================

def classify_state(state_str):
    """Classify state into: 'crypto', 'gold', or 'cash'"""
    if pd.isna(state_str):
        return 'cash'
    s = str(state_str).upper().replace("MDS_", "").replace("MRS_", "")
    if s in CRYPTO_STATES:
        return 'crypto'
    elif 'GOLD' in s:
        return 'gold'
    else:
        return 'cash'

# Build arrays for each color with breaks (None) where needed
crypto_x, crypto_y = [], []
gold_x, gold_y = [], []
pending_x, pending_y = [], []  # For the pending segment (dashed)
hover_texts = []

dates_list = dates.tolist()
sys_list = sys_vals.tolist()
states_list = states.tolist()

for i in range(1, len(dates_list)):
    state_type = classify_state(states_list[i])
    x_prev, x_curr = dates_list[i-1], dates_list[i]
    y_prev, y_curr = sys_list[i-1], sys_list[i]
    
    # Check if this is the pending segment (last segment when is_pending=True)
    is_pending_segment = is_pending and (i == len(dates_list) - 1)
    
    if is_pending_segment:
        # Store pending segment separately for dashed line treatment
        pending_x = [x_prev, x_curr]
        pending_y = [y_prev, y_curr]
        continue  # Don't add to regular segments
    
    if state_type == 'crypto':
        if len(crypto_x) > 0 and crypto_x[-1] != x_prev:
            crypto_x.append(None)
            crypto_y.append(None)
        crypto_x.extend([x_prev, x_curr])
        crypto_y.extend([y_prev, y_curr])
    
    elif state_type == 'gold':
        if len(gold_x) > 0 and gold_x[-1] != x_prev:
            gold_x.append(None)
            gold_y.append(None)
        gold_x.extend([x_prev, x_curr])
        gold_y.extend([y_prev, y_curr])

# --- GLOW EFFECTS ---
glow_steps = 10
glow_step_size = 0.01

# White glow (base - all segments except pending)
confirmed_dates = dates[:-1] if is_pending else dates
confirmed_vals = sys_vals[:-1] if is_pending else sys_vals

for g in range(glow_steps):
    alpha = 0.3 * (1 - (g / glow_steps))
    offset_vals = confirmed_vals * (1 - (g * glow_step_size))
    fig.add_trace(go.Scatter(
        x=confirmed_dates, y=offset_vals, mode='lines',
        line=dict(width=1, color=f'rgba(255, 255, 255, {alpha:.3f})'),
        hoverinfo='skip', showlegend=False
    ))

# Crypto glow (cyan)
if crypto_x:
    for g in range(glow_steps):
        alpha = 0.3 * (1 - (g / glow_steps))
        offset_y = [None if v is None else v * (1 - (g * glow_step_size)) for v in crypto_y]
        fig.add_trace(go.Scatter(
            x=crypto_x, y=offset_y, mode='lines',
            line=dict(width=1, color=f'rgba(34, 211, 238, {alpha:.3f})'),
            hoverinfo='skip', showlegend=False
        ))

# Gold glow
if gold_x:
    for g in range(glow_steps):
        alpha = 0.2 * (1 - (g / glow_steps))
        offset_y = [None if v is None else v * (1 - (g * glow_step_size)) for v in gold_y]
        fig.add_trace(go.Scatter(
            x=gold_x, y=offset_y, mode='lines',
            line=dict(width=1, color=f'rgba(255, 215, 0, {alpha:.3f})'),
            hoverinfo='skip', showlegend=False
        ))

# --- MAIN LINES ---

# System Base (White) - with hover showing state
hover_data = []
for i in range(len(dates_list)):
    state_str = str(states_list[i]).replace("MDS_", "").replace("MRS_", "") if not pd.isna(states_list[i]) else "WARMUP"
    if is_pending and i == len(dates_list) - 1:
        state_str += " (LIVE)"
    hover_data.append(state_str)

# Main confirmed line
fig.add_trace(go.Scatter(
    x=confirmed_dates, y=confirmed_vals,
    mode='lines',
    name='System', 
    line=dict(color='#ffffff', width=1.5),
    showlegend=True, 
    customdata=hover_data[:-1] if is_pending else hover_data,
    hovertemplate="<b>System: %{y:.2f}</b><br>Holding: %{customdata}<extra></extra>"
))

# Pending segment (dashed line)
if is_pending and pending_x:
    fig.add_trace(go.Scatter(
        x=pending_x, y=pending_y,
        mode='lines',
        name='Pending',
        line=dict(color='rgba(255, 255, 255, 0.5)', width=1.5, dash='dot'),
        showlegend=False,
        hovertemplate=f"<b>System: %{{y:.2f}}</b><br>Holding: {current_position} (LIVE)<extra></extra>"
    ))

# Crypto Overlay (Cyan)
if crypto_x:
    fig.add_trace(go.Scatter(
        x=crypto_x, y=crypto_y,
        mode='lines',
        name='Crypto', 
        line=dict(color='#22d3ee', width=1.5),
        showlegend=False,
        hoverinfo='skip'
    ))

# Gold Overlay
if gold_x:
    fig.add_trace(go.Scatter(
        x=gold_x, y=gold_y,
        mode='lines',
        name='Gold', 
        line=dict(color='#FFD700', width=1.5),
        showlegend=False,
        hoverinfo='skip'
    ))

fig.update_layout(
    height=450,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=40, r=20, t=20, b=40),
    showlegend=True,
    legend=dict(
        yanchor="top", y=0.99, xanchor="left", x=0.01,
        bgcolor="rgba(0,0,0,0)",
        font=dict(color='#cbd5e1', size=12, family="Inter")
    ),
    hovermode="x unified",
    xaxis=dict(
        title=dict(text="Date", font=dict(color='#e2e8f0', size=12, family="Inter")),
        showgrid=True, gridcolor='rgba(255,255,255,0.08)',
        showline=True, linewidth=1, linecolor='rgba(255,255,255,0.2)',
        tickfont=dict(color='#cbd5e1', size=11, family="Inter")
    ),
    yaxis=dict(
        title=dict(text="Equity (Log)", font=dict(color='#e2e8f0', size=12, family="Inter")),
        type='log', dtick=1,
        showgrid=True, gridcolor='rgba(255,255,255,0.08)',
        showline=True, linewidth=1, linecolor='rgba(255,255,255,0.2)',
        tickfont=dict(color='#cbd5e1', size=11, family="Inter")
    ),
    annotations=[
        dict(
            text="AlphaNatt",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=90, color='rgba(255, 255, 255, 0.06)', family="Inter, sans-serif"),
        )
    ]
)

st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})


# === BOTTOM DECK ===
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

# Allocation box - show LIVE badge if pending
alloc_title = "Today's Allocation" if is_pending else "Current Allocation"
live_indicator = '<span class="pending-badge">LIVE</span>' if is_pending else ""

with c3:
    st.markdown(f"""
    <div class="allocation-container" style="box-shadow: {alloc_box_shadow};">
        <div class="alloc-header">
            <span class="alloc-title">{alloc_title}{live_indicator}</span>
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

# --- AUTO-REFRESH ---
if auto_refresh:
    time.sleep(refresh_rate*3600)
    st.rerun()