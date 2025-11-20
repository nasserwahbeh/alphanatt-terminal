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

# --- LIQUID NEON CSS ---
st.markdown("""
<style>
    /* IMPORT ROUNDED FONTS */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;500;800&display=swap');

    /* CORE THEME */
    .stApp { background-color: #000000; font-family: 'Outfit', sans-serif; }
    #MainMenu, footer, header { visibility: hidden; }
    
    /* TEXT GRADIENTS */
    .grad-cyan {
        background: linear-gradient(90deg, #00F0FF, #0099FF);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .grad-silver {
        background: linear-gradient(90deg, #FFFFFF, #777777);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .grad-fire {
        background: linear-gradient(90deg, #FF4D4D, #FF8800);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }

    /* HEADER */
    .main-header {
        font-size: 12px; color: #666; letter-spacing: 2px; text-transform: uppercase; font-weight: 500;
        margin-bottom: 5px;
    }
    .main-title {
        font-size: 60px; font-weight: 800; letter-spacing: -1px; margin-bottom: 5px;
    }
    .pill-badge {
        background: rgba(0, 240, 255, 0.1); border: 1px solid rgba(0, 240, 255, 0.3);
        color: #00F0FF; padding: 5px 15px; border-radius: 50px; /* Super Round */
        font-size: 11px; font-weight: 800; letter-spacing: 1px; display: inline-block;
        box-shadow: 0 0 15px rgba(0,240,255,0.1);
        margin-bottom: 40px;
    }

    /* CURVY METRIC CARDS */
    .metric-container {
        display: grid; grid-template-columns: repeat(6, 1fr); gap: 20px; margin-bottom: 60px;
    }
    .metric-card {
        background: linear-gradient(145deg, rgba(20,20,20,0.8), rgba(5,5,5,0.9));
        border: 1px solid rgba(255,255,255,0.05);
        border-radius: 24px; /* CURVY */
        padding: 25px 20px;
        position: relative; overflow: hidden;
    }
    .metric-card::before {
        content: ""; position: absolute; top: 0; left: 0; right: 0; height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
    }
    
    .metric-label {
        font-size: 12px; color: #555; font-weight: 500; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px;
    }
    .metric-value {
        font-size: 32px; font-weight: 800; letter-spacing: -1px; line-height: 1;
    }
    .metric-sub { font-size: 12px; color: #555; margin-top: 8px; font-weight: 500; }

    /* SIGNAL BOX (LIQUID SHAPE) */
    .signal-card {
        grid-column: span 1; display: flex; align-items: center; justify-content: center;
        border-radius: 24px; padding: 0; overflow: hidden;
        background: #050505; border: 1px solid #222;
    }
    .signal-pill {
        padding: 10px 25px; border-radius: 50px; /* Pill Shape */
        font-weight: 800; font-size: 16px; letter-spacing: 1px;
        box-shadow: 0 0 30px currentColor;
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
    net_profit = (s.iloc[-1] - 1) * 100
    daily = s.pct_change().dropna()
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    neg = daily[daily<0]
    sortino = (daily.mean() / neg.std()) * np.sqrt(365) if neg.std() != 0 else 0
    dd = (s - s.cummax()) / s.cummax()
    max_dd = dd.min() * 100
    pos_sum, neg_sum = daily[daily>0].sum(), abs(daily[daily<0].sum())
    omega = pos_sum/neg_sum if neg_sum!=0 else 0
    return net_profit, sharpe, sortino, omega, max_dd

# --- MAIN APP ---
df = load_data()

if not df.empty:
    sys_ret, sys_shrp, sys_sort, sys_omega, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, _, _, _, _ = calc_metrics(df['BTC_Equity'])
    curr_state = df['State'].iloc[-1]
    
    # Signal Colors
    if curr_state in ["CASH", "WAIT"]:
        s_col = "#FFD700"
        s_bg = "rgba(255, 215, 0, 0.1)"
    else:
        s_col = "#00F0FF"
        s_bg = "rgba(0, 240, 255, 0.1)"

    # 1. HEADER
    st.markdown('<div class="main-header">QUANTITATIVE STRATEGY</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="main-title grad-silver">EMRS Rotation</div>
    <div class="pill-badge">● SYSTEM ACTIVE</div>
    """, unsafe_allow_html=True)

    # 2. METRICS (Curvy Cards)
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value grad-cyan">{sys_ret:,.0f}%</div>
            <div class="metric-sub">vs BTC {btc_ret:,.0f}%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe Ratio</div>
            <div class="metric-value grad-silver">{sys_shrp:.2f}</div>
            <div class="metric-sub">Risk Adjusted</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sortino</div>
            <div class="metric-value grad-silver">{sys_sort:.2f}</div>
            <div class="metric-sub">Downside Prot.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Omega</div>
            <div class="metric-value grad-silver">{sys_omega:.2f}</div>
            <div class="metric-sub">Win Magnitude</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value grad-fire">{sys_dd:.1f}%</div>
            <div class="metric-sub">Peak to Valley</div>
        </div>
        <div class="signal-card">
             <div class="signal-pill" style="color:{s_col}; background:{s_bg}; border:1px solid {s_col}">{curr_state}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. CHART
    fig = go.Figure()
    dates = df.index
    vals = df['System_Equity']

    # A. Neon Glow (Smooth, many layers)
    for i in range(1, 12):
        width = 2 + (i * 1.2)
        opacity = 0.06 
        fig.add_trace(go.Scatter(
            x=dates, y=vals, mode='lines',
            line=dict(color='#00F0FF', width=width),
            opacity=opacity, hoverinfo='skip'
        ))

    # B. Core Line (Cyan, not white)
    fig.add_trace(go.Scatter(
        x=dates, y=vals, mode='lines', name='System',
        line=dict(color='#00F0FF', width=2.5), # Solid Cyan Core
        hovertemplate='<b style="color:#00F0FF">System: %{y:.2f}x</b>'
    ))

    # C. BTC Line
    fig.add_trace(go.Scatter(
        x=dates, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#444', width=1.5, dash='dot'),
        hovertemplate='<span style="color:#888">BTC: %{y:.2f}x</span>'
    ))

    # D. Marker
    fig.add_trace(go.Scatter(
        x=[dates[-1]], y=[vals.iloc[-1]],
        mode='markers', marker=dict(color='#000', size=14, line=dict(width=3, color='#00F0FF')),
        hoverinfo='skip', showlegend=False
    ))

    # E. Layout & Grid
    fig.update_layout(
        height=650,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=10, t=40, b=40),
        hovermode="x unified",
        showlegend=False,
        
        # AXES (The fix you asked for)
        xaxis=dict(
            title="TIME (YEARS)",
            titlefont=dict(family='Outfit', size=12, color='#555'),
            showgrid=False, 
            zeroline=False, 
            color='#444',
            tickfont=dict(family='Outfit', size=12)
        ),
        yaxis=dict(
            title="LOG EQUITY MULTIPLE",
            titlefont=dict(family='Outfit', size=12, color='#555'),
            type='log',
            showgrid=True, 
            gridcolor='#1a1a1a', # Very subtle dark grey lines
            gridwidth=1,
            zeroline=False,
            color='#444',
            tickfont=dict(family='Outfit', size=12),
            # SIGNIFICANT NUMBERS ONLY
            tickvals=[1, 2, 5, 10, 20, 50, 100, 200, 500],
            ticktext=["1x", "2x", "5x", "10x", "20x", "50x", "100x", "200x", "500x"]
        )
    )
    
    # F. Direct Label Annotations
    last_x = dates[-1]
    last_y_sys = np.log10(vals.iloc[-1]) if True else vals.iloc[-1] # log calc handled by plotly usually, but for annotations sometimes need help. 
    # Actually, simple xy with log axis works:
    
    fig.add_annotation(
        x=last_x, y=np.log10(vals.iloc[-1]),
        text=" SYSTEM", xref="x", yref="y",
        showarrow=False, xanchor="left", 
        font=dict(family="Outfit", size=14, color="#00F0FF", weight="bold")
    )
    
    fig.add_annotation(
        x=last_x, y=np.log10(df['BTC_Equity'].iloc[-1]),
        text=" BTC", xref="x", yref="y",
        showarrow=False, xanchor="left", 
        font=dict(family="Outfit", size=12, color="#555")
    )
    
    # Tooltip styling
    fig.update_layout(hoverlabel=dict(
        bgcolor="#111", bordercolor="#333", font_family="Outfit"
    ))

    st.plotly_chart(fig, use_container_width=True)