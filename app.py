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

# --- PHANTOM HUD CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;700&family=JetBrains+Mono:wght@400&display=swap');

    /* CORE SETTINGS */
    .stApp { background-color: #000000; font-family: 'Outfit', sans-serif; }
    #MainMenu, footer, header { visibility: hidden; }
    
    /* TEXT GRADIENTS */
    .grad-cyan { background: linear-gradient(180deg, #00F0FF 0%, #0080FF 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .grad-red { background: linear-gradient(180deg, #FF4444 0%, #990000 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .grad-white { background: linear-gradient(180deg, #FFFFFF 0%, #666666 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }

    /* HEADER (Minimalist) */
    .header-container {
        border-bottom: 1px solid rgba(255,255,255,0.05);
        padding-bottom: 20px;
        margin-bottom: 40px;
        display: flex; justify-content: space-between; align-items: flex-end;
    }
    .main-title { font-size: 48px; font-weight: 700; letter-spacing: -1px; color: #fff; line-height: 1; }
    .sub-title { font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #444; letter-spacing: 2px; text-transform: uppercase; }
    
    /* PULSING LIVE DOT */
    @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.3; } 100% { opacity: 1; } }
    .live-dot {
        display: inline-block; width: 8px; height: 8px; border-radius: 50%;
        background-color: #00F0FF; margin-right: 8px;
        box-shadow: 0 0 10px #00F0FF;
        animation: pulse 2s infinite;
    }

    /* PHANTOM METRIC CARDS (No Borders, Blended) */
    .metric-container {
        display: grid; grid-template-columns: repeat(6, 1fr); gap: 1px; /* Tight gap */
        background: rgba(255,255,255,0.03); /* Divider line color */
        border-radius: 16px; overflow: hidden;
        margin-bottom: 60px;
        border: 1px solid rgba(255,255,255,0.05);
    }
    .metric-card {
        background: #000000; /* Black card on top of divider background */
        padding: 25px 20px;
        display: flex; flex-direction: column; justify-content: center;
        transition: background 0.3s;
    }
    .metric-card:hover { background: rgba(255,255,255,0.02); }
    
    .metric-label {
        font-family: 'JetBrains Mono', monospace; font-size: 9px; color: #555; 
        text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px;
    }
    .metric-value { font-size: 26px; font-weight: 700; letter-spacing: -0.5px; }
    .metric-sub { font-size: 11px; color: #444; margin-top: 5px; }

    /* SIGNAL STATUS */
    .signal-active { color: #00F0FF; text-shadow: 0 0 15px rgba(0, 240, 255, 0.4); }
    .signal-cash { color: #FFD700; text-shadow: 0 0 15px rgba(255, 215, 0, 0.4); }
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
    
    # Signal Logic
    sig_class = "signal-cash" if curr_state in ["CASH", "WAIT"] else "signal-active"

    # 1. HEADER
    st.markdown(f"""
    <div class="header-container">
        <div>
            <div class="sub-title">QUANTITATIVE SYSTEM // EMRS</div>
            <div class="main-title">Majors Rotation</div>
        </div>
        <div class="sub-title" style="color:#00F0FF"><span class="live-dot"></span>SYSTEM ONLINE</div>
    </div>
    """, unsafe_allow_html=True)

    # 2. PHANTOM HUD METRICS
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value grad-cyan">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe Ratio</div>
            <div class="metric-value grad-white">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adj.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value grad-white">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Prot.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value grad-white">{sys_omega:.2f}</div>
            <div class="metric-sub">Win Magnitude</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value grad-red">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="metric-card">
             <div class="metric-label">Current Signal</div>
             <div class="metric-value {sig_class}">{curr_state}</div>
             <div class="metric-sub">Live Mode</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHART
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # A. TIGHT LASER GLOW (The "Thin Smooth" fix)
    # 20 Layers, but width increases by tiny 0.35px increments
    # This keeps the glow hugged tight to the line, removing "chunkiness"
    for i in range(1, 20):
        width = 1.5 + (i * 0.35)  # Tiny increment
        opacity = 0.08 - (i * 0.003) # Slow fade
        if opacity <= 0: break
        
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#00F0FF', width=width),
            opacity=opacity, hoverinfo='skip'
        ))

    # B. CORE LINE (Sharp Cyan)
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=1.8),
        hovertemplate='<b style="color:#00F0FF">System: %{y:.2f}x</b>'
    ))

    # C. BTC LINE (Subtle)
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1, dash='dot'),
        hovertemplate='<span style="color:#666">BTC: %{y:.2f}x</span>'
    ))

    # D. MARKER
    fig.add_trace(go.Scatter(
        x=[dates[-1]], y=[vals.iloc[-1]],
        mode='markers', marker=dict(color='#000', size=10, line=dict(width=2, color='#00F0FF')),
        hoverinfo='skip', showlegend=False
    ))

    # E. LAYOUT
    fig.update_layout(
        height=650,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40), # Right margin for labels
        hovermode="x unified",
        showlegend=False,
        
        # Clean Axes
        xaxis=dict(
            title=dict(text="TIME (YEARS)", font=dict(family='JetBrains Mono', size=10, color='#333')),
            showgrid=False, zeroline=False, color='#444',
            tickfont=dict(family='JetBrains Mono', size=10)
        ),
        yaxis=dict(
            type='log',
            showgrid=True, gridcolor='#111', gridwidth=1, # Barely visible grid
            zeroline=False, color='#444',
            tickfont=dict(family='JetBrains Mono', size=10),
            tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500],
            ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"]
        )
    )
    
    # F. LABELS
    last_x = dates[-1]
    last_sys = vals.iloc[-1]
    last_btc = df['BTC_Equity'].iloc[-1]
    
    fig.add_annotation(
        x=last_x, y=np.log10(last_sys), xref="x", yref="y",
        text=" SYSTEM", showarrow=False, xanchor="left",
        font=dict(family="JetBrains Mono", size=12, color="#00F0FF")
    )
    fig.add_annotation(
        x=last_x, y=np.log10(last_btc), xref="x", yref="y",
        text=" BTC", showarrow=False, xanchor="left",
        font=dict(family="JetBrains Mono", size=10, color="#444")
    )
    
    # Tooltip
    fig.update_layout(hoverlabel=dict(bgcolor="#050505", bordercolor="#222", font_family="JetBrains Mono"))

    st.plotly_chart(fig, use_container_width=True)