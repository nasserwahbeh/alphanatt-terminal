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
    page_title="TPAS | AlphaNatt",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_custom_css()

# --- CSS FOR ALIGNMENT ---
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
    
    /* SIGNAL COLORS */
    .sig-mds { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.3); }
    .sig-mrs { color: #BD00FF; text-shadow: 0 0 20px rgba(189, 0, 255, 0.3); }
    .sig-cash { color: #FFD700; text-shadow: 0 0 20px rgba(255, 215, 0, 0.3); }
</style>
""", unsafe_allow_html=True)

# --- DATA ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=60)
def load_data():
    try:
        # Load from parent directory
        df = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', CSV_FILE), index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            # Robust Rebase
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

# --- APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    # TPAS SPECIFIC SIGNAL LOGIC
    raw_state = df['State'].iloc[-1]
    
    # Handle NaN or None values
    if pd.isna(raw_state) or raw_state is None:
        raw_state = "CASH"
        sys_desc, sig_class = "NEUTRAL", "sig-cash"
    elif "MDS" in str(raw_state): 
        sys_desc, sig_class = "MOMENTUM", "sig-mds"
    elif "MRS" in str(raw_state): 
        sys_desc, sig_class = "TACTICAL", "sig-mrs"
    else: 
        sys_desc, sig_class = "NEUTRAL", "sig-cash"
    
    
    # Get last update date
    try:
        last_update = df.index[-1].strftime('%Y-%m-%d')
    except (AttributeError, TypeError):
        # If index is not datetime, convert it
        last_update = str(df.index[-1])[:10]  # Take first 10 chars (YYYY-MM-DD)

    # HEADER
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">ADAPTIVE QUANTITATIVE ENGINE</div>
            <div class="main-title grad-palette-text">TWO-PHASE ADAPTIVE SYSTEM</div>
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
        <div class="metric-card">
            <div class="metric-label">Signal</div>
            <div class="metric-value {sig_class}" style="font-size: 32px;">{raw_state}</div>
            <div class="metric-sub">{sys_desc}</div>
        </div>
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
            line=dict(color='#BD00FF', width=width), 
            opacity=opacity, hoverinfo='skip'
        ))

    # CORE SYSTEM LINE
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#00F0FF', width=2.5),
        text=df['State'],
        hovertemplate='<b>TPAS: %{y:.2f}x</b><br><span style="color:#888">Signal:</span> <span style="color:#fff; font-family: monospace">%{text}</span><extra></extra>'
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
        yaxis=dict(title=dict(text="LOG EQUITY", font=dict(family='Space Grotesk', size=10, color='#333')), type='log', showgrid=True, gridcolor='#111', gridwidth=1, zeroline=False, color='#555', tickfont=dict(family='Space Grotesk', size=12), tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500], ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"])
    )
    
    # LABELS
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(x=last_x, y=np.log10(last_sys), xref="x", yref="y", text=" TPAS", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=14, color="#00F0FF"))
    fig.add_annotation(x=last_x, y=np.log10(last_btc), xref="x", yref="y", text=" BTC", showarrow=False, xanchor="left", xshift=10, font=dict(family="Space Grotesk", size=12, color="#444"))
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("Data Missing.")