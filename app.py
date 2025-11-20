import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS | AlphaNatt",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- ULTRAMODERN CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@300;400;600&display=swap');

    .stApp { background-color: #050505; font-family: 'Inter', sans-serif; }
    #MainMenu, footer, header { visibility: hidden; }
    
    /* HEADER */
    .main-header {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px; color: #444; letter-spacing: 3px; text-transform: uppercase;
        margin-bottom: 10px;
    }
    .main-title {
        font-family: 'Inter', sans-serif; font-size: 48px; font-weight: 800;
        background: linear-gradient(to right, #fff, #666);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin-bottom: 40px;
    }

    /* METRIC CARDS */
    .metric-container {
        display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 40px;
    }
    .metric-card {
        background: linear-gradient(180deg, rgba(20,20,20,0.8) 0%, rgba(10,10,10,0.8) 100%);
        border: 1px solid rgba(255,255,255,0.05);
        border-radius: 6px; padding: 15px;
        backdrop-filter: blur(10px);
    }
    .metric-label {
        font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #666; text-transform: uppercase; margin-bottom: 5px;
    }
    .metric-value {
        font-family: 'Inter', sans-serif; font-size: 20px; font-weight: 600; color: #eee;
    }
    .metric-sub { font-size: 11px; color: #444; margin-top: 2px; }
    
    /* SIGNAL BADGE REWORK */
    .signal-box {
        display: flex; align-items: center; justify-content: center; height: 100%;
        background: rgba(0,0,0,0.3); border-radius: 6px; border: 1px solid #222;
    }
    .badge {
        padding: 5px 15px; border-radius: 4px;
        font-family: 'JetBrains Mono', monospace; font-size: 14px; font-weight: 700;
        box-shadow: 0 0 15px rgba(0,0,0,0.2);
        text-align: center;
    }
    .b-cash {
        color: #FFD700; border: 1px solid rgba(255, 215, 0, 0.3);
        background: radial-gradient(circle, rgba(255,215,0,0.1) 0%, rgba(0,0,0,0) 70%);
        text-shadow: 0 0 10px rgba(255,215,0,0.5);
    }
    .b-long {
        color: #00F0FF; border: 1px solid rgba(0, 240, 255, 0.3);
        background: radial-gradient(circle, rgba(0,240,255,0.1) 0%, rgba(0,0,0,0) 70%);
        text-shadow: 0 0 10px rgba(0,240,255,0.5);
    }
</style>
""", unsafe_allow_html=True)

# --- MATH & DATA ---
CSV_FILE = "backtest_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=3600)
def load_data():
    try:
        df = pd.read_csv(CSV_FILE, index_col="Date", parse_dates=True)
        df = df[df.index >= TRADING_START_DATE]
        if not df.empty:
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
        return df
    except: return pd.DataFrame()

def calc_advanced_metrics(s):
    if s.empty: return 0,0,0,0,0
    # Net Profit
    net_profit = (s.iloc[-1] - 1) * 100
    
    # Daily Returns
    daily = s.pct_change().dropna()
    
    # Sharpe (Annualized)
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    
    # Sortino (Downside Risk only)
    neg_ret = daily[daily < 0]
    sortino = (daily.mean() / neg_ret.std()) * np.sqrt(365) if neg_ret.std() != 0 else 0
    
    # Max Drawdown
    dd = (s - s.cummax()) / s.cummax()
    max_dd = dd.min() * 100
    
    # Omega (Simplified threshold 0)
    # Sum of positive returns / Abs(Sum of negative returns)
    pos_sum = daily[daily > 0].sum()
    neg_sum = abs(daily[daily < 0].sum())
    omega = pos_sum / neg_sum if neg_sum != 0 else 0
    
    return net_profit, sharpe, sortino, omega, max_dd

# --- MAIN APP ---
df = load_data()

if not df.empty:
    # Calculate Metrics
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_advanced_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_advanced_metrics(df['BTC_Equity'])
    
    curr_state = df['State'].iloc[-1]
    sig_class = "b-cash" if curr_state in ["CASH", "WAIT", "WARMUP"] else "b-long"
    
    # 1. HEADER
    st.markdown('<div class="main-header">EMRS // SYSTEM DASHBOARD</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="display:flex; justify-content:space-between; align-items:end;">
        <div class="main-title">Majors Rotation</div>
        <div style="margin-bottom:45px; font-family:'JetBrains Mono'; color:#444; font-size:12px;">LIVE MODE</div>
    </div>
    """, unsafe_allow_html=True)

    # 2. METRICS GRID
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value" style="color:#00F0FF">{sys_ret:,.0f}%</div>
            <div class="metric-sub" style="color:#666">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adj.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Adj.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value" style="color:#FF0055">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="metric-card" style="padding:0; background:none; border:none;">
             <div class="signal-box">
                <div class="badge {sig_class}">{curr_state}</div>
             </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHARTING
    fig = go.Figure()

    # A. Multi-Layer Glow Effect (The Loop)
    # We draw 8 lines with increasing width and decreasing opacity
    # This creates a true "Gas Diffusion" look
    dates = df.index
    values = df['System_Equity']
    
    for i in range(1, 9):
        opacity = 0.15 - (i * 0.015) # Fade out
        width = 2 + (i * 3)          # Get wider
        fig.add_trace(go.Scatter(
            x=dates, y=values, mode='lines',
            line=dict(color=f'rgba(0, 240, 255, {opacity})', width=width),
            hoverinfo='skip', showlegend=False
        ))

    # B. The Core System Line
    fig.add_trace(go.Scatter(
        x=dates, y=values, mode='lines', name='System Equity',
        line=dict(color='#00F0FF', width=1.5),
        hovertemplate='<b>System:</b> %{y:.2f}x<br>State: %{text}',
        text=df['State']
    ))

    # C. The BTC Line (Subtle)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC Buy & Hold',
        line=dict(color='#333', width=1, dash='dash'),
        hovertemplate='BTC: %{y:.2f}x'
    ))

    # D. Current State Marker (Glowing Dot)
    fig.add_trace(go.Scatter(
        x=[dates[-1]], y=[values.iloc[-1]],
        mode='markers', marker=dict(color='#00F0FF', size=10, line=dict(width=2, color='white')),
        hoverinfo='skip', showlegend=False
    ))

    # E. Layout Polish
    fig.update_layout(
        height=600,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=0, t=20, b=0),
        hovermode="x unified",
        
        # Clean Legend (Top Left, Transparent)
        legend=dict(
            orientation="h", y=1.02, x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(family="JetBrains Mono", size=10, color="#888")
        ),
        
        # Minimalist Axes
        xaxis=dict(
            showgrid=False, zeroline=False,
            color='#333',
            tickfont=dict(family='JetBrains Mono', size=10, color='#555')
        ),
        yaxis=dict(
            type='log',
            showgrid=True, gridwidth=1, gridcolor='#111', # Very subtle grid
            zeroline=False,
            tickprefix="x",
            color='#333',
            tickfont=dict(family='JetBrains Mono', size=10, color='#555')
        )
    )
    
    # Custom Tooltip Styling
    fig.update_layout(hoverlabel=dict(
        bgcolor="#000", bordercolor="#222",
        font_family="JetBrains Mono", font_size=11
    ))

    st.plotly_chart(fig, use_container_width=True)