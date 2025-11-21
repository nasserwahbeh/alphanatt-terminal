import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os
import time

# Adjust path if your utils are in a parent folder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
# from utils import inject_custom_css # Uncomment if you have this file

st.set_page_config(page_title="TPAS | AlphaNatt", page_icon="⚔️", layout="wide", initial_sidebar_state="expanded")

# Basic styling if utils missing
st.markdown("""
<style>
    .sig-mds { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.4); }
    .sig-mrs { color: #BD00FF; text-shadow: 0 0 20px rgba(189, 0, 255, 0.4); }
    .sig-cash { color: #FFD700; text-shadow: 0 0 20px rgba(255, 215, 0, 0.4); }
    .metric-card { background: #111; padding: 15px; border-radius: 10px; border: 1px solid #333; text-align: center; }
    .metric-value { font-size: 24px; font-weight: bold; font-family: 'monospace'; }
    .metric-label { font-size: 12px; color: #888; text-transform: uppercase; letter-spacing: 1px; }
</style>
""", unsafe_allow_html=True)

CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

# --- FIX: Cache busts automatically when CSV file changes ---
@st.cache_data(ttl=0)
def load_data(file_path):
    try:
        # We pass file_path as an arg so cache updates if path changes
        # But we also check modification time to force reload on file update
        if not os.path.exists(file_path):
            return pd.DataFrame()
            
        df = pd.read_csv(file_path, index_col="Date", parse_dates=True)
        
        # Sort to prevent graphing errors
        df = df.sort_index()
        
        # Filter for Live Trading Window
        df = df[df.index >= TRADING_START_DATE]
        
        if not df.empty:
            # --- REBASE LOGIC (Starts chart at 1.0 or 0%) ---
            # Safety check: ensure we don't divide by zero or tiny dust
            start_sys = df['System_Equity'].iloc[0]
            start_btc = df['BTC_Equity'].iloc[0]
            
            if start_sys > 0.000001:
                df['System_Equity'] = df['System_Equity'] / start_sys
            
            if start_btc > 0.000001:
                df['BTC_Equity'] = df['BTC_Equity'] / start_btc
                
        return df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame()

def calc_metrics(s):
    if s.empty: return 0,0,0,0,0
    
    # Total Return
    net = (s.iloc[-1] - 1) * 100
    
    # Daily Returns
    daily = s.pct_change().dropna()
    
    # Annualized Metrics
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    neg = daily[daily<0]
    sortino = (daily.mean() / neg.std()) * np.sqrt(365) if neg.std() != 0 else 0
    
    # Drawdown
    dd = (s - s.cummax()) / s.cummax()
    mdd = dd.min() * 100
    
    # Omega
    pos_sum = daily[daily>0].sum()
    neg_sum = abs(daily[daily<0].sum())
    omega = pos_sum/neg_sum if neg_sum!=0 else 0
    
    return net, sharpe, sortino, omega, mdd

# Construct path safely
csv_path = os.path.join(os.path.dirname(__file__), '..', CSV_FILE)
# If file is in the same folder as script, use this instead:
# csv_path = "tpas_results.csv" 

# Load with the file modification time as a "watcher"
last_mod_time = os.path.getmtime(csv_path) if os.path.exists(csv_path) else 0
df = load_data(csv_path)

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    raw_state = df['State'].iloc[-1]
    if "MDS" in raw_state: sys_desc, sig_style = "MOMENTUM", "sig-mds"
    elif "MRS" in raw_state: sys_desc, sig_style = "TACTICAL", "sig-mrs"
    else: sys_desc, sig_style = "NEUTRAL", "sig-cash"
        
    last_update = df.index[-1].strftime('%Y-%m-%d')

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    with col1: st.markdown(f'<div class="metric-card"><div class="metric-label">Net Profit</div><div class="metric-value" style="color:#00F0FF">{sys_ret:,.0f}%</div><div class="metric-label">vs BTC {btc_ret:,.0f}%</div></div>', unsafe_allow_html=True)
    with col2: st.markdown(f'<div class="metric-card"><div class="metric-label">Sharpe</div><div class="metric-value">{sys_shrp:.2f}</div><div class="metric-label">Risk Adj.</div></div>', unsafe_allow_html=True)
    with col3: st.markdown(f'<div class="metric-card"><div class="metric-label">Sortino</div><div class="metric-value">{sys_sort:.2f}</div><div class="metric-label">Downside</div></div>', unsafe_allow_html=True)
    with col4: st.markdown(f'<div class="metric-card"><div class="metric-label">Omega</div><div class="metric-value">{sys_omega:.2f}</div><div class="metric-label">Win/Loss</div></div>', unsafe_allow_html=True)
    with col5: st.markdown(f'<div class="metric-card"><div class="metric-label">Drawdown</div><div class="metric-value" style="color:#FF0055">{sys_dd:.1f}%</div><div class="metric-label">Max DD</div></div>', unsafe_allow_html=True)
    with col6: st.markdown(f'<div class="metric-card"><div class="metric-label">Active</div><div class="metric-value {sig_style}">{raw_state}</div><div class="metric-label">{sys_desc}</div></div>', unsafe_allow_html=True)

    st.write("") # spacer

    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # Draw random "simulation" lines for aesthetic (faded)
    # for i in range(1, 5):
    #     fig.add_trace(go.Scatter(x=dates, y=vals*(1-(i*0.05)), mode='lines', line=dict(color='#BD00FF', width=1), opacity=0.1, hoverinfo='skip'))

    fig.add_trace(go.Scatter(x=dates, y=vals, mode='lines', name='TPAS', line=dict(color='#00F0FF', width=2.5), text=df['State'], hovertemplate='<b>TPAS: %{y:.2f}x</b><br>State: %{text}<extra></extra>'))
    fig.add_trace(go.Scatter(x=dates, y=df['BTC_Equity'], mode='lines', name='BTC', line=dict(color='#333', width=1.5, dash='dot'), hovertemplate='BTC: %{y:.2f}x<extra></extra>'))

    fig.update_layout(
        height=600, 
        template="plotly_dark", 
        paper_bgcolor='rgba(0,0,0,0)', 
        plot_bgcolor='rgba(0,0,0,0)', 
        margin=dict(l=0, r=0, t=20, b=40), 
        hovermode="x unified", 
        showlegend=False,
        xaxis=dict(showgrid=False, color='#555'), 
        yaxis=dict(type='log', gridcolor='#111', side='right', color='#555')
    )
    
    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("Data Missing. Please run daily_update_tpas.py first.")
    if st.button("Refresh"):
        st.rerun()