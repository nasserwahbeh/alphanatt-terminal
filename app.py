import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="EMRS Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- CUSTOM CSS FOR ULTRAMODERN LOOK ---
st.markdown("""
<style>
    /* Main Background */
    .stApp {
        background-color: #0E1117;
    }
    
    /* Metric Cards */
    div[data-testid="stMetric"] {
        background-color: #1C1C1C;
        border: 1px solid #333;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    div[data-testid="stMetricLabel"] {
        color: #888;
        font-size: 14px;
    }
    div[data-testid="stMetricValue"] {
        color: #00E6E6;
        font-size: 24px;
        font-weight: bold;
    }
    
    /* Remove Header/Footer */
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Custom Title */
    .title-text {
        font-family: 'Segoe UI', sans-serif;
        font-size: 40px;
        font-weight: 700;
        background: -webkit-linear-gradient(45deg, #00E6E6, #0080FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
CSV_FILE = "backtest_results.csv"
TRADING_START_DATE = "2020-01-01"

@st.cache_data(ttl=3600) # Cache for 1 hour
def load_data():
    try:
        df = pd.read_csv(CSV_FILE, index_col="Date", parse_dates=True)
        # Slice to Trading Start
        df = df[df.index >= TRADING_START_DATE]
        # Normalize Equity
        if not df.empty:
            df['System_Equity'] = df['System_Equity'] / df['System_Equity'].iloc[0]
            df['BTC_Equity'] = df['BTC_Equity'] / df['BTC_Equity'].iloc[0]
        return df
    except Exception as e:
        st.error(f"Data not found. Please run daily_update.py first. Error: {e}")
        return pd.DataFrame()

def calc_metrics(series):
    if series.empty: return 0, 0, 0
    ret = (series.iloc[-1] - 1) * 100
    daily_ret = series.pct_change().dropna()
    sharpe = (daily_ret.mean() / daily_ret.std()) * np.sqrt(365) if daily_ret.std() != 0 else 0
    dd = (series - series.cummax()) / series.cummax()
    max_dd = dd.min() * 100
    return ret, sharpe, max_dd

# --- DASHBOARD LAYOUT ---
df = load_data()

if not df.empty:
    # Header
    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown('<p class="title-text">EMRS | Extended Majors Rotation System</p>', unsafe_allow_html=True)
    with c2:
        st.markdown(f"**Last Update:** `{df.index[-1].strftime('%Y-%m-%d')}`")
        current_state = df['State'].iloc[-1]
        color = "#00E6E6" if current_state not in ["CASH", "WAIT"] else "#FFCC00"
        st.markdown(f"**Current Signal:** <span style='color:{color}; font-size:18px; font-weight:bold'>{current_state}</span>", unsafe_allow_html=True)

    st.markdown("---")

    # Metrics Row
    sys_ret, sys_sharpe, sys_dd = calc_metrics(df['System_Equity'])
    btc_ret, btc_sharpe, btc_dd = calc_metrics(df['BTC_Equity'])

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Net Profit", f"{sys_ret:.0f}%", delta=f"{sys_ret - btc_ret:.0f}% vs BTC")
    m2.metric("Sharpe Ratio", f"{sys_sharpe:.2f}")
    m3.metric("Max Drawdown", f"{sys_dd:.1f}%")
    m4.metric("BTC Return", f"{btc_ret:.0f}%")
    m5.metric("System State", f"{current_state}")

    # Main Chart
    fig = go.Figure()

    # System Line
    fig.add_trace(go.Scatter(
        x=df.index, y=df['System_Equity'],
        mode='lines', name='System',
        line=dict(color='#00E6E6', width=3),
        hovertemplate='<b>Date:</b> %{x|%Y-%m-%d}<br><b>Equity:</b> %{y:.2f}<br><b>State:</b> %{text}',
        text=df['State']
    ))

    # BTC Line
    fig.add_trace(go.Scatter(
        x=df.index, y=df['BTC_Equity'],
        mode='lines', name='BTC HODL',
        line=dict(color='#FF00CC', width=2, dash='dot')
    ))

    # Current State Marker
    fig.add_trace(go.Scatter(
        x=[df.index[-1]], y=[df['System_Equity'].iloc[-1]],
        mode='markers', marker=dict(color='#00E6E6', size=15, line=dict(width=2, color='white')),
        showlegend=False, hoverinfo='skip'
    ))

    fig.update_layout(
        height=600,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(title="Log Equity", type="log", gridcolor="#333"),
        xaxis=dict(gridcolor="#333"),
        hovermode="x unified",
        legend=dict(orientation="h", y=1.02, x=0, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=0, r=0, t=20, b=0)
    )

    st.plotly_chart(fig, use_container_width=True)