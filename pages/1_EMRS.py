import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os
import time
import subprocess
from datetime import datetime, timezone, timedelta

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# REMOVED: import daily_update_emrs  # This causes module caching issues

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS | COCKPIT",
    page_icon=" ",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- AUTO-REFRESH SETTINGS ---
CSV_FILE = "backtest_results.csv"
full_file_path = os.path.join(os.path.dirname(__file__), '..', CSV_FILE)

with st.sidebar:
    st.header("⚙️ Settings")
    auto_refresh = st.toggle("🔴 Live Updates", value=True, help="Automatically refresh when data changes")
    refresh_rate = st.slider("Poll Interval (s)", 1, 60, 3)
    if st.button("🔄 Force Refresh"):
        st.cache_data.clear()
        st.rerun()


# --- SUBPROCESS-BASED UPDATE (FIXES MODULE CACHING) ---
def run_daily_update():
    """
    Run the update script as a subprocess to avoid Python module caching.
    This ensures the latest version of the script from GitHub is always used.
    """
    script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script_path = os.path.join(script_dir, "daily_update_emrs.py")
    
    result = subprocess.run(
        [sys.executable, script_path],
        cwd=script_dir,
        capture_output=True,
        text=True,
        timeout=300  # 5 minute timeout
    )
    
    if result.returncode != 0:
        raise Exception(f"Update failed: {result.stderr}")
    
    return result.stdout


# --- SMART AUTO-UPDATE LOGIC ---
def check_and_update_data():
    """
    Checks if the data is stale (missing yesterday's close) and runs the update if needed.
    """
    # 1. Get current UTC date
    now_utc = datetime.now(timezone.utc)
    
    # 2. Check last date in CSV
    try:
        if os.path.exists(full_file_path):
            df_check = pd.read_csv(full_file_path, index_col="Date", parse_dates=True)
            if not df_check.empty:
                last_date = df_check.index[-1].replace(tzinfo=timezone.utc)
                
                # Expected: Last date should be yesterday (since we use daily close)
                # If it's before yesterday, it's definitely stale.
                # Example: It's Nov 25th. We expect data up to Nov 24th.
                # If last date is Nov 23rd, we need to update.
                cutoff_date = now_utc - timedelta(days=1, hours=12) # Buffer for close times
                
                if last_date < cutoff_date:
                    st.toast("⚠️ Data is stale. Running Daily Update...", icon="🔄")
                    with st.spinner("Fetching latest market data... This may take ~30 seconds."):
                        try:
                            run_daily_update()  # CHANGED: Now uses subprocess
                        except subprocess.TimeoutExpired:
                            st.error("Update timed out. Please try again.")
                            return
                        except Exception as e:
                            st.error(f"Update failed: {e}")
                            return
                    st.toast("✅ Update Complete!", icon="✓")
                    st.cache_data.clear()
                    st.rerun()
    except Exception as e:
        st.error(f"Auto-Update Failed: {e}")

# Run the check immediately on load
check_and_update_data()


# --- FILE WATCHER (Check immediately on load) ---
if auto_refresh:
    try:
        current_mtime = os.path.getmtime(full_file_path)
        if 'last_mtime' not in st.session_state:
            st.session_state.last_mtime = current_mtime
        
        # If file changed since last run, update state and continue (data load will pick it up)
        if current_mtime != st.session_state.last_mtime:
            st.session_state.last_mtime = current_mtime
            # No need to rerun here, we are about to load data anyway.
            # But if we are in a sleep loop, the rerun triggers this check.
    except Exception:
        pass

# --- INJECT THEME ---
inject_custom_css()

# --- PAGE-SPECIFIC CSS (Pills, Ratios, Allocation) ---
st.markdown("""
<style>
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
""", unsafe_allow_html=True)

# --- DATA LOADING ---
TRADING_START_DATE = "2020-01-01"

# @st.cache_data(ttl=1) # Removed to force update
def load_data(file_path, last_modified=None):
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
try:
    last_mod_time = os.path.getmtime(os.path.join(os.path.dirname(__file__), '..', CSV_FILE))
except:
    last_mod_time = 0

df = load_data(CSV_FILE, last_modified=last_mod_time)

if df.empty:
    dates = pd.date_range(start="2023-01-01", periods=100)
    sys_vals = pd.Series(np.linspace(1, 1.84, 100) + np.random.normal(0, 0.02, 100))
    btc_vals = pd.Series(np.linspace(1, 1.42, 100) + np.random.normal(0, 0.05, 100))
    
    # Mock States for EMRS
    states = pd.Series(["BTC"] * 100)
    states.iloc[20:40] = "CASH"
    states.iloc[70:80] = "GOLD" 
    
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = 84.3, 2.85, 3.12, 2.45, -12.4
    btc_ret = 42.1
    current_position = "GOLD" 
    last_update = "2023-12-15 14:30"
else:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    dates = df.index
    sys_vals = df['System_Equity']
    btc_vals = df['BTC_Equity']
    
    # Get State from EMRS data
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
pos_upper = str(current_position).upper()

# Default Styles
risk_status = "RISK OFF"
risk_color = "#94a3b8" 
bar_gradient = "linear-gradient(90deg, #334155, #64748b)"
alloc_legend_html = f'<span style="color: #94a3b8;">CASH 100%</span>'
shadow_color = "rgba(148, 163, 184, 0.2)"
alloc_box_shadow = "0 0 25px rgba(148, 163, 184, 0.15)" 

if "GOLD" in pos_upper:
    risk_status = "RISK ON"
    risk_color = "#FFD700" # Gold
    bar_gradient = "linear-gradient(90deg, #FDB931, #FFD700)"
    alloc_legend_html = f'<span style="color: #FFD700;">GOLD 100%</span>'
    shadow_color = "rgba(255, 215, 0, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(255, 215, 0, 0.25), inset 0 0 20px rgba(255, 215, 0, 0.1)"

elif "CASH" in pos_upper or "WAIT" in pos_upper:
    risk_status = "RISK OFF"
    risk_color = "#94a3b8" # Slate
    bar_gradient = "linear-gradient(90deg, #334155, #64748b)"
    alloc_legend_html = f'<span style="color: #94a3b8;">CASH 100%</span>'
    shadow_color = "rgba(148, 163, 184, 0.2)"
    alloc_box_shadow = "0 0 25px rgba(148, 163, 184, 0.15)"

else:
    # Default/Risk On (Cyan for generic assets like BTC/ETH if they appear)
    risk_status = "RISK ON"
    risk_color = "#22d3ee" # Neon Cyan
    bar_gradient = "linear-gradient(90deg, #0099FF, #00F0FF)"
    alloc_legend_html = f'<span style="color: #00F0FF;">{pos_upper} 100%</span>'
    shadow_color = "rgba(0, 240, 255, 0.6)"
    alloc_box_shadow = "0 0 40px rgba(0, 240, 255, 0.25), inset 0 0 20px rgba(0, 240, 255, 0.1)"


# === LAYOUT STRUCTURE ===

st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Extended Majors</span> Rotation System</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Live Model</span>
            </div>
            <div class="update-text">Upd: {last_update} UTC</div>
        </div>
    </div>
    <div class="lorem-text">
    A sophisticated cryptocurrency rotation system that dynamically allocates capital to the strongest trending major cryptocurrencies using multi-layered 
    relative strength analysis and adaptive filtering techniques.
    Paramaters optimized using Optuna ; Model cross-validated using anchored walk forward validation and deflated sharpe ratio to account for overfitting.
</div>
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

# --- DATA MASKING FOR LAYERS ---
s_str = states.astype(str)

# Mask 1: Crypto (Blue) -> Not Cash/Wait AND Not Gold
is_crypto = ~s_str.str.contains("CASH|WAIT|GOLD", case=False, na=False)
sys_crypto = sys_vals.copy()
sys_crypto[~is_crypto] = np.nan

# Mask 2: Gold (Gold) -> Contains Gold
is_gold = s_str.str.contains("GOLD", case=False, na=False)
sys_gold = sys_vals.copy()
sys_gold[~is_gold] = np.nan

# --- GLOW EFFECT GENERATION (Layered Underneath Main Lines) ---
glow_steps = 10
glow_step_size = 0.01

# 1. White Glow (Continuous Base)
for i in range(glow_steps):
    alpha = 0.3 * (1 - (i / glow_steps))
    offset_vals = sys_vals * (1 - (i * glow_step_size))
    fig.add_trace(go.Scatter(
        x=dates, y=offset_vals, mode='lines',
        line=dict(width=1, color=f'rgba(255, 255, 255, {alpha:.3f})'),
        hoverinfo='skip', showlegend=False
    ))

# 2. Crypto Glow (Blue - Masked)
for i in range(glow_steps):
    alpha = 0.3 * (1 - (i / glow_steps))
    offset_vals = sys_crypto * (1 - (i * glow_step_size))
    fig.add_trace(go.Scatter(
        x=dates, y=offset_vals, mode='lines',
        line=dict(width=1, color=f'rgba(34, 211, 238, {alpha:.3f})'),
        hoverinfo='skip', showlegend=False
    ))

# 3. Gold Glow (Gold - Masked)
for i in range(glow_steps):
    alpha = 0.2 * (1 - (i / glow_steps))
    offset_vals = sys_gold * (1 - (i * glow_step_size))
    fig.add_trace(go.Scatter(
        x=dates, y=offset_vals, mode='lines',
        line=dict(width=1, color=f'rgba(255, 215, 0, {alpha:.3f})'),
        hoverinfo='skip', showlegend=False
    ))

# --- MAIN LINES (Drawn LAST to stay on top of Glow) ---

# System Base (White)
fig.add_trace(go.Scatter(
    x=dates, y=sys_vals,
    mode='lines',
    name='System', 
    line=dict(color='#ffffff', width=1.5),
    showlegend=True, 
    customdata=states, # Passing state data for hover
    hovertemplate="<b>System: %{y:.2f}</b><br>Alloc: %{customdata}<extra></extra>"
))

# Crypto Overlay (Blue)
fig.add_trace(go.Scatter(
    x=dates, y=sys_crypto,
    mode='lines',
    name='Crypto', 
    line=dict(color='#22d3ee', width=1.5),
    showlegend=False,
    hoverinfo='skip'
))

# Gold Overlay (Gold)
fig.add_trace(go.Scatter(
    x=dates, y=sys_gold,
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
        dtick=1,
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
    # Added 'pill-glow-cyan' class to Net Profit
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

# --- AUTO-REFRESH LOOP (Bottom of script) ---
if auto_refresh:
    time.sleep(refresh_rate)
    st.rerun()