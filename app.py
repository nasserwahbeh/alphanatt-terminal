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

# --- CYBER-TYPOGRAPHY CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;700;900&family=JetBrains+Mono:wght@400&display=swap');

    /* CORE SETTINGS */
    .stApp { background-color: #000000; font-family: 'Outfit', sans-serif; }
    #MainMenu, footer, header { visibility: hidden; }
    
    /* --- TEXT FX --- */
    .text-glow-cyan {
        color: #00F0FF;
        text-shadow: 0 0 20px rgba(0, 240, 255, 0.6);
    }
    .text-glow-red {
        color: #FF4444;
        text-shadow: 0 0 20px rgba(255, 68, 68, 0.5);
    }
    .text-gradient-metal {
        background: linear-gradient(180deg, #FFFFFF 0%, #888888 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .text-gradient-cyan {
        background: linear-gradient(180deg, #00F0FF 0%, #0060FF 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }

    /* HEADER */
    .header-container {
        border-bottom: 1px solid rgba(255,255,255,0.1);
        padding-bottom: 25px; margin-bottom: 50px;
        display: flex; justify-content: space-between; align-items: flex-end;
    }
    .main-title { 
        font-size: 80px; font-weight: 900; letter-spacing: -3px; line-height: 0.9; 
        text-transform: uppercase;
    }
    .sub-title { 
        font-family: 'JetBrains Mono', monospace; font-size: 14px; color: #666; 
        letter-spacing: 4px; margin-bottom: 10px;
    }
    
    /* LIVE PULSE */
    .live-badge {
        font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #00F0FF;
        background: rgba(0, 240, 255, 0.05); border: 1px solid rgba(0, 240, 255, 0.2);
        padding: 8px 16px; border-radius: 4px;
        box-shadow: 0 0 15px rgba(0, 240, 255, 0.1);
    }

    /* METRIC CARDS (INVISIBLE CONTAINER) */
    .metric-container {
        display: grid; grid-template-columns: repeat(6, 1fr); gap: 2px; 
        margin-bottom: 80px;
    }
    .metric-card {
        background: transparent;
        padding: 10px 20px;
        border-left: 1px solid rgba(255,255,255,0.1);
    }
    
    .metric-label {
        font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #555; 
        text-transform: uppercase; letter-spacing: 2px; margin-bottom: 10px;
    }
    .metric-value { 
        font-size: 56px; font-weight: 900; letter-spacing: -2px; line-height: 1;
    }
    .metric-sub { font-size: 14px; color: #444; margin-top: 8px; font-weight: 500; }

    /* SIGNAL STATUS */
    .signal-active { 
        font-size: 32px; font-weight: 900; color: #00F0FF; 
        text-shadow: 0 0 25px rgba(0, 240, 255, 0.8);
    }
    .signal-cash { 
        font-size: 32px; font-weight: 900; color: #FFD700; 
        text-shadow: 0 0 25px rgba(255, 215, 0, 0.6);
    }
</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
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

# --- MAIN APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    curr_state = df['State'].iloc[-1]
    
    sig_class = "signal-cash" if curr_state in ["CASH", "WAIT"] else "signal-active"

    # 1. HEADER (Massive & Metallic)
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">ALPHANATT // QUANTITATIVE</div>
            <div class="main-title text-gradient-metal">Majors Rotation</div>
        </div>
        <div class="live-badge">● LIVE EXECUTION</div>
    </div>
    """, unsafe_allow_html=True)

    # 2. METRICS (Huge Typography)
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card" style="border-left: none;">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value text-gradient-cyan">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe</div>
            <div class="metric-value text-gradient-metal">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adjusted</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value text-gradient-metal">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Prot.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value text-gradient-metal">{sys_omega:.2f}</div>
            <div class="metric-sub">Win/Loss Mag</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value text-glow-red">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="metric-card">
             <div class="metric-label">Current Signal</div>
             <div class="{sig_class}">{curr_state}</div>
             <div class="metric-sub">Updated Today</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHART
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # A. LASER BEAM GLOW (Thin, Sharp, Intense)
    for i in range(1, 10):
        width = 1.5 + (i * 0.5)
        opacity = 0.1 
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#00F0FF', width=width),
            opacity=opacity, hoverinfo='skip'
        ))

    # B. CORE LINE
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#FFFFFF', width=2),
        hovertemplate='<b style="color:#00F0FF">System: %{y:.2f}x</b>'
    ))

    # C. BTC LINE
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span>'
    ))

    # D. MARKER
    fig.add_trace(go.Scatter(
        x=[dates[-1]], y=[vals.iloc[-1]],
        mode='markers', marker=dict(color='#000', size=15, line=dict(width=3, color='#00F0FF')),
        hoverinfo='skip', showlegend=False
    ))

    # E. LAYOUT (Large Fonts)
    fig.update_layout(
        height=700,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=80, t=20, b=50),
        hovermode="x unified",
        showlegend=False,
        
        xaxis=dict(
            title=dict(text="TIME (YEARS)", font=dict(family='JetBrains Mono', size=12, color='#444')),
            showgrid=False, zeroline=False, color='#666',
            tickfont=dict(family='JetBrains Mono', size=12)
        ),
        yaxis=dict(
            title=dict(text="EQUITY MULTIPLE (LOG)", font=dict(family='JetBrains Mono', size=12, color='#444')),
            type='log',
            showgrid=True, gridcolor='#111', gridwidth=1,
            zeroline=False, color='#666',
            tickfont=dict(family='JetBrains Mono', size=12),
            tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500],
            ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"]
        )
    )
    
    # F. LARGE LABELS
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_x, y=np.log10(last_sys), xref="x", yref="y",
        text=" SYSTEM", showarrow=False, xanchor="left",
        font=dict(family="Outfit", size=18, color="#00F0FF", weight="bold") # BIGGER
    )
    fig.add_annotation(
        x=last_x, y=np.log10(last_btc), xref="x", yref="y",
        text=" BTC", showarrow=False, xanchor="left",
        font=dict(family="Outfit", size=14, color="#555", weight="bold")
    )
    
    fig.update_layout(hoverlabel=dict(bgcolor="#000", bordercolor="#222", font_family="JetBrains Mono"))

    st.plotly_chart(fig, use_container_width=True)