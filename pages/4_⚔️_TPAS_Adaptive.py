import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
import os

# --- PATH SETUP ---
# Allows us to import utils.py from the parent directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="TPAS | AlphaNatt",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject the Global Theme
inject_custom_css()

# --- TPAS SPECIFIC CSS ---
st.markdown("""
<style>
    /* Signal Specific Colors */
    .sig-mds { color: #00F0FF; text-shadow: 0 0 20px rgba(0, 240, 255, 0.4); } /* Cyan for Momentum */
    .sig-mrs { color: #BD00FF; text-shadow: 0 0 20px rgba(189, 0, 255, 0.4); } /* Purple for Mean Rev */
    .sig-cash { color: #FFD700; text-shadow: 0 0 20px rgba(255, 215, 0, 0.4); } /* Gold for Cash */
</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "tpas_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=3600)
def load_data():
    try:
        # Construct path to CSV in root folder
        csv_path = os.path.join(os.path.dirname(__file__), '..', CSV_FILE)
        
        df = pd.read_csv(csv_path, index_col="Date", parse_dates=True)
        
        # Filter Data to Start Date
        df = df[df.index >= TRADING_START_DATE]
        
        if not df.empty:
            # Normalize Equity Curves to start at 1.0 (100%)
            # This ensures the chart looks correct regardless of raw CSV values
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
            
        return df
    except Exception as e:
        return pd.DataFrame()

def calc_metrics(s):
    if s.empty: return 0,0,0,0,0
    # Net Profit
    net = (s.iloc[-1] - 1) * 100
    
    # Returns stats
    daily = s.pct_change().dropna()
    if daily.std() == 0: return 0,0,0,0,0
    
    # Sharpe
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365)
    
    # Sortino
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

# --- MAIN APP RENDER ---
df = load_data()

if not df.empty:
    # Calculate Metrics
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    
    # Parse "State" Column
    # Expected format: "SOL (MDS)" or "CASH (MRS)"
    raw_state = df['State'].iloc[-1]
    
    if "MDS" in raw_state: 
        sys_desc = "MOMENTUM LOGIC"
        sig_style = "sig-mds"
    elif "MRS" in raw_state: 
        sys_desc = "TACTICAL LOGIC"
        sig_style = "sig-mrs"
    else: 
        sys_desc = "NEUTRAL"
        sig_style = "sig-cash"
        
    last_update = df.index[-1].strftime('%Y-%m-%d')

    # 1. HEADER
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">ADAPTIVE SYSTEM</div>
            <div class="main-title grad-palette-text">TPAS ENGINE</div>
        </div>
        <div style="text-align:right;">
            <div class="live-pill"><div class="live-dot"></div> LIVE EXECUTION</div>
            <div style="font-family:'Space Grotesk'; font-size:10px; color:#444; margin-top:5px;">UPDATED: {last_update}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 2. METRICS GRID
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
            <div class="metric-label">Active Signal</div>
            <div class="metric-value {sig_style}" style="font-size: 24px;">{raw_state}</div>
            <div class="metric-sub">{sys_desc}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHART
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # A. Glow Layers (Purple/Blue for TPAS vibe)
    for i in range(1, 15):
        width = 2 + (i * 0.5)
        opacity = 0.08 - (i * 0.005)
        if opacity <= 0: break
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#BD00FF', width=width), # Purple Glow
            opacity=opacity, hoverinfo='skip'
        ))

    # B. Core System Line
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='TPAS',
        line=dict(color='#00F0FF', width=2.5), # Cyan Core
        text=df['State'],
        hovertemplate='<b>TPAS: %{y:.2f}x</b><br><span style="color:#888">State:</span> %{text}<extra></extra>'
    ))

    # C. BTC Line
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span><extra></extra>'
    ))

    # D. Layout
    fig.update_layout(
        height=700, template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        hovermode="x unified", showlegend=False,
        
        xaxis=dict(
            title=dict(text="TIME (YEARS)", font=dict(family='Space Grotesk', size=10, color='#333')),
            showgrid=False, zeroline=False, color='#555',
            tickfont=dict(family='Space Grotesk', size=12)
        ),
        yaxis=dict(
            title=dict(text="LOG EQUITY", font=dict(family='Space Grotesk', size=10, color='#333')),
            type='log', showgrid=True, gridcolor='#111', gridwidth=1,
            zeroline=False, color='#555',
            tickfont=dict(family='Space Grotesk', size=12),
            tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500],
            ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"]
        )
    )
    
    # E. Annotations
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_x, y=np.log10(last_sys), xref="x", yref="y",
        text=" TPAS", showarrow=False, xanchor="left", xshift=10,
        font=dict(family="Space Grotesk", size=14, color="#00F0FF")
    )
    fig.add_annotation(
        x=last_x, y=np.log10(last_btc), xref="x", yref="y",
        text=" BTC", showarrow=False, xanchor="left", xshift=10,
        font=dict(family="Space Grotesk", size=12, color="#444")
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="Space Grotesk"))
    st.plotly_chart(fig, use_container_width=True)

else:
    st.error("Data not found. Please run the daily update script.")