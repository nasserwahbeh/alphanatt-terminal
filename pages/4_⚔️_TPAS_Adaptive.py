import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- CONFIG ---
st.set_page_config(
    page_title="TPAS | AlphaNatt",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)
inject_custom_css()

# --- CSS ---
st.markdown("""
<style>
    .sig-mds { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.3); }
    .sig-mrs { color: #BD00FF; text-shadow: 0 0 20px rgba(189, 0, 255, 0.3); }
    .sig-cash { color: #FFD700; text-shadow: 0 0 20px rgba(255, 215, 0, 0.3); }
    
    /* Mode Toggle Styling */
    div[data-testid="stRadio"] > div {
        background-color: #111;
        padding: 10px;
        border-radius: 8px;
        border: 1px solid #333;
    }
</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=3600)
def load_data():
    try:
        df = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', CSV_FILE), index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            # Normalize All
            df['System_Equity_Agg'] = df['System_Equity_Agg'] / df['System_Equity_Agg'].iloc[0]
            df['System_Equity_Def'] = df['System_Equity_Def'] / df['System_Equity_Def'].iloc[0]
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
    
    # MODE SELECTION
    c1, c2 = st.columns([4, 1])
    with c2:
        mode = st.radio("STRATEGY MODE", ["AGGRESSIVE", "DEFENSIVE"], horizontal=True, label_visibility="collapsed")
    
    # Data Switching
    if mode == "AGGRESSIVE":
        col_eq = "System_Equity_Agg"
        col_state = "State_Agg"
        theme_color = "#00F0FF" # Cyan
        sub_title = "MAXIMUM YIELD"
    else:
        col_eq = "System_Equity_Def"
        col_state = "State_Def"
        theme_color = "#FFD700" # Gold
        sub_title = "CAPITAL PRESERVATION"

    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df[col_eq])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    raw_state = df[col_state].iloc[-1]
    if "MDS" in raw_state: 
        curr_sys = "MOMENTUM"
        sig_style = "sig-mds"
    elif "MRS" in raw_state: 
        curr_sys = "TACTICAL"
        sig_style = "sig-mrs"
    else: 
        curr_sys = "NEUTRAL"
        sig_style = "sig-cash"
        
    last_update = df.index[-1].strftime('%Y-%m-%d')

    # HEADER
    with c1:
        st.markdown(f"""
        <div class="header-container" style="border:none; margin:0;">
            <div>
                <div class="sub-title">TWO-PHASE ADAPTIVE // <span style="color:{theme_color}">{sub_title}</span></div>
                <div class="main-title grad-palette-text">TPAS ENGINE</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # METRICS
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card"><div class="metric-label">Net Profit</div><div class="metric-value grad-cyan-text">{sys_ret:,.0f}%</div><div class="metric-sub">vs BTC {btc_ret:,.0f}%</div></div>
        <div class="metric-card"><div class="metric-label">Sharpe</div><div class="metric-value text-silver">{sys_shrp:.2f}</div><div class="metric-sub">Risk Adjusted</div></div>
        <div class="metric-card"><div class="metric-label">Sortino</div><div class="metric-value text-silver">{sys_sort:.2f}</div><div class="metric-sub">Downside Prot.</div></div>
        <div class="metric-card"><div class="metric-label">Omega</div><div class="metric-value text-silver">{sys_omega:.2f}</div><div class="metric-sub">Win/Loss Mag</div></div>
        <div class="metric-card"><div class="metric-label">Max Drawdown</div><div class="metric-value grad-pink-text">{sys_dd:.1f}%</div><div class="metric-sub">Peak to Valley</div></div>
        <div class="metric-card">
            <div class="metric-label">Active Logic</div>
            <div class="metric-value {sig_style}" style="font-size: 24px;">{raw_state}</div>
            <div class="metric-sub">{curr_sys}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # CHART
    fig = go.Figure()
    dates = df.index
    vals = df[col_eq]

    # Glow
    for i in range(1, 15):
        width = 2 + (i * 0.5)
        opacity = 0.08 - (i * 0.005)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color=theme_color, width=width), 
            opacity=opacity, hoverinfo='skip'
        ))

    # Core
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color=theme_color, width=2.5),
        text=df[col_state],
        hovertemplate=f'<b>TPAS: %{{y:.2f}}x</b><br><span style="color:#888">Mode:</span> %{{text}}<extra></extra>'
    ))

    # BTC
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    fig.update_layout(
        height=700, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        hovermode="x unified", showlegend=False,
        xaxis=dict(title=dict(text="TIME (YEARS)", font=dict(family='Space Grotesk', size=10, color='#333')), showgrid=False, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12)),
        yaxis=dict(title=dict(text="LOG EQUITY", font=dict(family='Space Grotesk', size=10, color='#333')), type='log', showgrid=True, gridcolor='#111', gridwidth=1, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12), tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500], ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"])
    )
    
    fig.add_annotation(x=dates[-1], y=np.log10(vals.iloc[-1]), xref="x", yref="y", text=f" {mode}", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=14, color=theme_color))
    fig.add_annotation(x=dates[-1], y=np.log10(df['BTC_Equity'].iloc[-1]), xref="x", yref="y", text=" BTC", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=12, color="#444"))
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)