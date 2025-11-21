import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
# Assuming you have this file, otherwise comment it out
try:
    from utils import inject_custom_css
except ImportError:
    def inject_custom_css(): pass

st.set_page_config(page_title="TPAS | AlphaNatt", page_icon="⚔️", layout="wide", initial_sidebar_state="expanded")
inject_custom_css()

st.markdown("""
<style>
    /* FORCE CARDS TO BE IDENTICAL TO EMRS */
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

    /* TPAS SPECIFIC SIGNAL COLORS */
    .sig-mds { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.4); }
    .sig-mrs { color: #BD00FF; text-shadow: 0 0 20px rgba(189, 0, 255, 0.4); }
    .sig-cash { color: #FFD700; text-shadow: 0 0 20px rgba(255, 215, 0, 0.4); }
</style>
""", unsafe_allow_html=True)

CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

# ==========================================
# NEW LOGIC: Cache Busting & Robust Math
# ==========================================
@st.cache_data(ttl=0)
def load_data(file_path, last_mod_time):
    try:
        if not os.path.exists(file_path): return pd.DataFrame()
        
        df = pd.read_csv(file_path, index_col="Date", parse_dates=True)
        df = df.sort_index() # Safety sort
        df = df[df.index >= TRADING_START_DATE]
        
        if not df.empty:
            # Robust Rebase (Prevents crazy numbers/division by zero)
            start_sys = df['System_Equity'].iloc[0]
            start_btc = df['BTC_Equity'].iloc[0]
            
            if start_sys > 0.000001:
                df['System_Equity'] = df['System_Equity'] / start_sys
            
            if start_btc > 0.000001:
                df['BTC_Equity'] = df['BTC_Equity'] / start_btc
                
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

# ==========================================
# EXECUTION (Logic Injection)
# ==========================================
csv_path = os.path.join(os.path.dirname(__file__), '..', CSV_FILE)
if not os.path.exists(csv_path): csv_path = CSV_FILE 

# Trigger reload if file changed
mod_time = os.path.getmtime(csv_path) if os.path.exists(csv_path) else 0
df = load_data(csv_path, mod_time)

# ==========================================
# YOUR ORIGINAL AESTHETIC (Untouched)
# ==========================================
if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    raw_state = df['State'].iloc[-1]
    if "MDS" in raw_state: sys_desc, sig_style = "MOMENTUM", "sig-mds"
    elif "MRS" in raw_state: sys_desc, sig_style = "TACTICAL", "sig-mrs"
    else: sys_desc, sig_style = "NEUTRAL", "sig-cash"
        
    last_update = df.index[-1].strftime('%Y-%m-%d')

    st.markdown(f"""
    <div class="header-container">
        <div><div class="sub-title">ADAPTIVE QUANTITATIVE ENGINE</div><div class="main-title grad-palette-text">TWO-PHASE ADAPTIVE SYSTEM</div></div>
        <div style="text-align:right;"> <div class="live-pill"><div class="live-dot"></div> LIVE EXECUTION</div> <div style="font-family: 'Space Grotesk'; font-size:10px; color:#444; margin-top:5px;">UPDATED: {last_update}</div>
    </div></div>
    <div class="metric-container">
        <div class="metric-card"><div class="metric-label">Net Profit</div><div class="metric-value grad-cyan-text">{sys_ret:,.0f}%</div><div class="metric-sub">vs BTC {btc_ret:,.0f}%</div></div>
        <div class="metric-card"><div class="metric-label">Sharpe</div><div class="metric-value text-silver">{sys_shrp:.2f}</div><div class="metric-sub">Risk Adj.</div></div>
        <div class="metric-card"><div class="metric-label">Sortino</div><div class="metric-value text-silver">{sys_sort:.2f}</div><div class="metric-sub">Downside</div></div>
        <div class="metric-card"><div class="metric-label">Omega</div><div class="metric-value text-silver">{sys_omega:.2f}</div><div class="metric-sub">Win/Loss</div></div>
        <div class="metric-card"><div class="metric-label">Drawdown</div><div class="metric-value grad-pink-text">{sys_dd:.1f}%</div><div class="metric-sub">Max DD</div></div>
        <div class="metric-card"><div class="metric-label">Active</div><div class="metric-value {sig_style}" style="font-size: 24px;">{raw_state}</div><div class="metric-sub">{sys_desc}</div></div>
    </div>
    """, unsafe_allow_html=True)

    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # YOUR ORIGINAL LOOP GLOW AESTHETIC
    for i in range(1, 15):
        width = 2 + (i * 0.5)
        opacity = 0.08 - (i * 0.005)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(x=dates, y=vals, mode='lines', line=dict(color='#BD00FF', width=width), opacity=opacity, hoverinfo='skip'))

    fig.add_trace(go.Scatter(x=dates, y=vals, mode='lines', name='TPAS', line=dict(color='#00F0FF', width=2.5), text=df['State'], hovertemplate='<b>TPAS: %{y:.2f}x</b><br>State: %{text}<extra></extra>'))
    fig.add_trace(go.Scatter(x=dates, y=df['BTC_Equity'], mode='lines', name='BTC', line=dict(color='#333', width=1.5, dash='dot'), hovertemplate='BTC: %{y:.2f}x<extra></extra>'))

    # STANDARDIZED LAYOUT (MATCHING EMRS)
    fig.update_layout(
        height=700, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        hovermode="x unified", showlegend=False,
        
        xaxis=dict(title=dict(text="TIME (YEARS)", font=dict(family='Space Grotesk', size=10, color='#333')), showgrid=False, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12)),
        yaxis=dict(title=dict(text="LOG EQUITY", font=dict(family='Space Grotesk', size=10, color='#333')), type='log', showgrid=True, gridcolor='#111', gridwidth=1, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12), tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500], ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"])
    )
    
    fig.add_annotation(x=dates[-1], y=np.log10(vals.iloc[-1]), text=" TPAS", xshift=10, font=dict(color="#00F0FF", family="Space Grotesk"), showarrow=False, xanchor="left")
    fig.add_annotation(x=dates[-1], y=np.log10(df['BTC_Equity'].iloc[-1]), text=" BTC", xshift=10, font=dict(color="#444", family="Space Grotesk"), showarrow=False, xanchor="left")
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("Data Missing.")