import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- PAGE CONFIG (Must be first) ---
st.set_page_config(
    page_title="EMRS | AlphaNatt",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- ULTRAMODERN CSS INJECTION ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@300;400;600&display=swap');

    /* GLOBAL THEME */
    .stApp {
        background-color: #050505; /* Ultra dark background */
        font-family: 'Inter', sans-serif;
    }
    
    /* HIDE STREAMLIT BLOAT */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* TITLE STYLING */
    .main-header {
        font-family: 'JetBrains Mono', monospace;
        font-size: 14px;
        color: #666;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 5px;
    }
    .main-title {
        font-family: 'Inter', sans-serif;
        font-size: 42px;
        font-weight: 700;
        background: linear-gradient(90deg, #fff, #888);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 30px;
    }

    /* CUSTOM METRIC CARDS (Glassmorphism) */
    .metric-container {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 15px;
        margin-bottom: 30px;
    }
    .metric-card {
        background: rgba(20, 20, 20, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 8px;
        padding: 20px;
        transition: all 0.3s ease;
    }
    .metric-card:hover {
        border-color: rgba(0, 230, 230, 0.3);
        box-shadow: 0 0 15px rgba(0, 230, 230, 0.1);
    }
    .metric-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        color: #888;
        text-transform: uppercase;
        margin-bottom: 8px;
    }
    .metric-value {
        font-family: 'Inter', sans-serif;
        font-size: 24px;
        font-weight: 600;
        color: #fff;
    }
    .metric-delta {
        font-size: 12px;
        margin-top: 4px;
    }
    .positive { color: #00E6E6; }
    .negative { color: #FF0055; }
    .neutral { color: #888; }
    
    /* SIGNAL BADGE */
    .signal-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 14px;
        font-weight: 700;
        letter-spacing: 1px;
    }
    .sig-cash { background: rgba(255, 204, 0, 0.15); color: #FFCC00; border: 1px solid rgba(255, 204, 0, 0.3); }
    .sig-long { background: rgba(0, 230, 230, 0.15); color: #00E6E6; border: 1px solid rgba(0, 230, 230, 0.3); }
    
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
            # Normalize
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
        return df
    except:
        return pd.DataFrame()

def calc_metrics(series):
    if series.empty: return 0, 0, 0
    ret = (series.iloc[-1] - 1) * 100
    daily = series.pct_change().dropna()
    sharpe = (daily.mean() / daily.std()) * np.sqrt(365) if daily.std() != 0 else 0
    dd = (series - series.cummax()) / series.cummax()
    max_dd = dd.min() * 100
    return ret, sharpe, max_dd

# --- RENDER UI ---
df = load_data()

if not df.empty:
    # 1. HEADER SECTION
    last_update = df.index[-1].strftime('%Y-%m-%d')
    st.markdown(f'<div class="main-header">Last Update: {last_update}</div>', unsafe_allow_html=True)
    st.markdown('<div class="main-title">EMRS // <span style="font-weight:300; color:#666">Majors Rotation</span></div>', unsafe_allow_html=True)

    # 2. METRICS CALCULATIONS
    sys_ret, sys_sharpe, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, btc_sharpe, btc_dd = calc_metrics(df['BTC_Equity'])
    curr_state = df['State'].iloc[-1]
    
    # Determine colors/classes
    alpha = sys_ret - btc_ret
    alpha_color = "positive" if alpha > 0 else "negative"
    alpha_sign = "+" if alpha > 0 else ""
    
    sig_class = "sig-cash" if curr_state in ["CASH", "WAIT", "WARMUP"] else "sig-long"

    # 3. CUSTOM METRIC GRID (HTML INJECTION)
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card">
            <div class="metric-label">Net Profit</div>
            <div class="metric-value" style="color: #00E6E6">{sys_ret:,.0f}%</div>
            <div class="metric-delta {alpha_color}">{alpha_sign}{alpha:,.0f}% vs BTC</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Sharpe Ratio</div>
            <div class="metric-value">{sys_sharpe:.2f}</div>
            <div class="metric-delta neutral">Risk Adj.</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Max Drawdown</div>
            <div class="metric-value" style="color: #FF0055">{sys_dd:.1f}%</div>
            <div class="metric-delta neutral">Peak to Valley</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">BTC Benchmark</div>
            <div class="metric-value">{btc_ret:,.0f}%</div>
            <div class="metric-delta neutral">Buy & Hold</div>
        </div>
        <div class="metric-card" style="border-color: rgba(255,255,255,0.2);">
            <div class="metric-label">System Signal</div>
            <div style="margin-top:5px"><span class="signal-badge {sig_class}">{curr_state}</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4. PLOTLY CHART (STRIPPED DOWN)
    fig = go.Figure()

    # System Line (Glow Effect: One thick transparent, one thin bright)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['System_Equity'], mode='lines',
        line=dict(color='rgba(0, 230, 230, 0.2)', width=8), # Glow
        hoverinfo='skip'
    ))
    fig.add_trace(go.Scatter(
        x=df.index, y=df['System_Equity'], mode='lines', name='System',
        line=dict(color='#00E6E6', width=2), # Core
        hovertemplate='<span style="color:#00E6E6"><b>System: %{y:.2f}x</b></span><br>Signal: %{text}',
        text=df['State']
    ))

    # BTC Line
    fig.add_trace(go.Scatter(
        x=df.index, y=df['BTC_Equity'], mode='lines', name='BTC',
        line=dict(color='#333', width=1.5, dash='dot'), # Dotted and subtle
        hovertemplate='<span style="color:#888">BTC: %{y:.2f}x</span>'
    ))

    # Current State Marker
    fig.add_trace(go.Scatter(
        x=[df.index[-1]], y=[df['System_Equity'].iloc[-1]],
        mode='markers', marker=dict(color='#00E6E6', size=12, line=dict(width=2, color='#fff')),
        showlegend=False, hoverinfo='skip'
    ))

    # Aesthetic Layout
    fig.update_layout(
        height=550,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=0, t=0, b=0),
        hovermode="x unified",
        
        # Minimalist Axes
        xaxis=dict(
            showgrid=False, 
            zeroline=False,
            color='#444',
            tickfont=dict(family='JetBrains Mono', size=10)
        ),
        yaxis=dict(
            type='log',
            showgrid=True,
            gridcolor='#111', # Extremely subtle grid
            gridwidth=1,
            zeroline=False,
            tickprefix="x",
            color='#444',
            tickfont=dict(family='JetBrains Mono', size=10)
        ),
        
        # Clean Legend
        legend=dict(
            orientation="h", 
            y=1, x=0, 
            bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", size=10, color="#666")
        )
    )
    
    # Custom Tooltip Styling
    fig.update_layout(hoverlabel=dict(
        bgcolor="#000",
        bordercolor="#333",
        font_family="Inter"
    ))

    st.plotly_chart(fig, use_container_width=True)