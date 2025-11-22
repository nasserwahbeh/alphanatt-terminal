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

# --- EXACT LIGHT THEME ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Epilogue:wght@400;500;600;700;800&display=swap');
    
    /* === GLOBAL === */
    .main { 
        background: #FAFAFA;
        padding: 2.5rem 3.5rem !important;
    }
    
    .block-container {
        padding: 0 !important;
        max-width: 100% !important;
    }
    
    /* Hide streamlit elements */
    header, footer, .stDeployButton {
        display: none !important;
    }
    
    /* === TOP STATUS === */
    .status-line {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 1.5rem;
    }
    
    .live-status {
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #E91E8C;
    }
    
    .status-dot {
        width: 6px;
        height: 6px;
        background: #E91E8C;
        border-radius: 50%;
        animation: pulse 2s ease-in-out infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.6; transform: scale(0.95); }
    }
    
    .update-time {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        color: #999;
        letter-spacing: 0.3px;
    }
    
    /* === TITLE === */
    .page-title {
        font-family: 'Epilogue', sans-serif;
        font-size: 48px;
        font-weight: 400;
        color: #666;
        margin: 0 0 2rem 0;
        line-height: 1.2;
    }
    
    .page-title .pink {
        font-weight: 700;
        color: #E91E8C;
    }
    
    /* === CHART CONTAINER === */
    .chart-box {
        background: white;
        border-radius: 20px;
        padding: 32px;
        margin-bottom: 1.5rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        position: relative;
    }
    
    /* === METRICS === */
    .metrics-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 16px;
        margin-bottom: 1.5rem;
    }
    
    .metric-card {
        background: white;
        border-radius: 16px;
        padding: 28px 24px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }
    
    .metric-title {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #999;
        margin-bottom: 16px;
    }
    
    .metric-number {
        font-family: 'Epilogue', sans-serif;
        font-size: 40px;
        font-weight: 600;
        line-height: 1;
        color: #333;
    }
    
    .metric-number.pink {
        color: #E91E8C;
    }
    
    .metric-sub {
        font-family: 'Inter', sans-serif;
        font-size: 11px;
        color: #999;
        margin-top: 8px;
    }
    
    /* === ALLOCATION === */
    .allocation-box {
        background: white;
        border-radius: 16px;
        padding: 28px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }
    
    .allocation-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
    }
    
    .allocation-label {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #999;
    }
    
    .risk-badge {
        font-family: 'Inter', sans-serif;
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #E91E8C;
    }
    
    .allocation-bar-container {
        width: 100%;
        height: 48px;
        background: linear-gradient(90deg, #E91E8C 0%, #FF6B9D 100%);
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    .allocation-text {
        font-family: 'Inter', sans-serif;
        font-size: 14px;
        font-weight: 700;
        color: white;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* === RESPONSIVE === */
    @media (max-width: 1200px) {
        .metrics-grid {
            grid-template-columns: repeat(3, 1fr);
        }
    }
    
    @media (max-width: 768px) {
        .main {
            padding: 1.5rem !important;
        }
        .metrics-grid {
            grid-template-columns: 1fr;
        }
    }
</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=60)
def load_data():
    try:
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

# --- MAIN APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    # Get current position
    raw_state = df['State'].iloc[-1]
    if pd.isna(raw_state) or raw_state is None:
        current_position = "CASH"
    else:
        current_position = str(raw_state).replace("MDS_", "").replace("MRS_", "")
    
    try:
        last_update = df.index[-1].strftime('%Y-%m-%d %H:%M')
    except:
        last_update = str(df.index[-1])[:16]

    # === TOP: LIVE SYSTEM + LAST UPDATED ===
    st.markdown(f"""
    <div class="status-line">
        <div class="live-status">
            <div class="status-dot"></div>
            <span>LIVE SYSTEM</span>
        </div>
        <div class="update-time">Last Updated: {last_update} UTC</div>
    </div>
    """, unsafe_allow_html=True)

    # === TITLE ===
    st.markdown("""
    <h1 class="page-title">Two Phase <span class="pink">Adaptive</span></h1>
    """, unsafe_allow_html=True)

    # === CHART WITH LEGEND INSIDE ===
    st.markdown('<div class="chart-box">', unsafe_allow_html=True)
    
    fig = go.Figure()
    dates = df.index
    sys_vals = df['System_Equity']
    btc_vals = df['BTC_Equity']

    # Bitcoin line (behind)
    fig.add_trace(go.Scatter(
        x=dates, 
        y=btc_vals,
        mode='lines',
        name='Bitcoin',
        line=dict(color='#D3D3D3', width=1.5),
        hovertemplate='Bitcoin: %{y:.2f}x<extra></extra>'
    ))

    # System line (front)
    fig.add_trace(go.Scatter(
        x=dates, 
        y=sys_vals, 
        mode='lines',
        name='System',
        line=dict(color='#E91E8C', width=2.5),
        hovertemplate='System: %{y:.2f}x<extra></extra>'
    ))
    
    # Pulsing dot at most recent system point
    fig.add_trace(go.Scatter(
        x=[dates[-1]],
        y=[sys_vals.iloc[-1]],
        mode='markers',
        marker=dict(
            color='#E91E8C',
            size=12,
            line=dict(color='white', width=3)
        ),
        showlegend=False,
        hoverinfo='skip'
    ))

    # Add legend as annotations
    fig.add_annotation(
        xref="paper", yref="paper",
        x=0.98, y=0.98,
        xanchor="right", yanchor="top",
        text=f"<b style='color:#E91E8C'>● System +{sys_ret:.1f}%</b>",
        showarrow=False,
        font=dict(size=12, family="Inter"),
        bgcolor="white",
        borderpad=8
    )
    
    fig.add_annotation(
        xref="paper", yref="paper",
        x=0.98, y=0.92,
        xanchor="right", yanchor="top",
        text=f"<span style='color:#999'>● Bitcoin +{btc_ret:.1f}%</span>",
        showarrow=False,
        font=dict(size=12, family="Inter"),
        bgcolor="white",
        borderpad=8
    )

    fig.update_layout(
        height=420,
        template="plotly_white",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=60, r=40, t=40, b=50),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            showgrid=True,
            gridcolor='#F0F0F0',
            gridwidth=1,
            zeroline=False,
            color='#999',
            tickfont=dict(family='Inter', size=10),
            showline=False
        ),
        yaxis=dict(
            type='log',
            showgrid=True,
            gridcolor='#F0F0F0',
            gridwidth=1,
            zeroline=False,
            color='#999',
            tickfont=dict(family='Inter', size=10),
            showline=False,
            range=[np.log10(0.9), np.log10(max(sys_vals.max(), btc_vals.max()) * 1.15)]
        )
    )
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

    # === METRICS ROW ===
    st.markdown(f"""
    <div class="metrics-grid">
        <div class="metric-card">
            <div class="metric-title">Net Profit</div>
            <div class="metric-number pink">+{sys_ret:,.1f}%</div>
            <div class="metric-sub">Year to Date</div>
        </div>
        <div class="metric-card">
            <div class="metric-title">Max Drawdown</div>
            <div class="metric-number">{sys_dd:.1f}%</div>
            <div class="metric-sub">Conservative</div>
        </div>
        <div class="metric-card">
            <div class="metric-title">Omega</div>
            <div class="metric-number">{sys_omega:.2f}</div>
        </div>
        <div class="metric-card">
            <div class="metric-title">Sortino</div>
            <div class="metric-number">{sys_sort:.2f}</div>
        </div>
        <div class="metric-card">
            <div class="metric-title">Sharpe</div>
            <div class="metric-number">{sys_shrp:.2f}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # === CURRENT ALLOCATION ===
    st.markdown(f"""
    <div class="allocation-box">
        <div class="allocation-top">
            <div class="allocation-label">Current Allocation</div>
            <div class="risk-badge">Risk ON</div>
        </div>
        <div class="allocation-bar-container">
            <div class="allocation-text">{current_position} (MDS) 100%</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
else:
    st.error("⚠️ Data unavailable. Check connection to data source.")