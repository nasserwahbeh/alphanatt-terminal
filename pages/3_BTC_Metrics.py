import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from datetime import datetime, timedelta
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from utils import inject_custom_css
except ImportError:
    def inject_custom_css():
        pass

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="BTC Metrics | AlphaNatt",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- CUSTOM CSS ---
st.markdown("""
<style>
    /* Global Font */
    * { font-family: 'Inter', sans-serif; }
    
    /* Remove default Streamlit padding for cleaner look */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 95%;
    }
    
    /* Section Divider */
    .section-divider {
        height: 1px;
        background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.1), rgba(255,255,255,0));
        margin: 30px 0;
        border: none;
    }
</style>
""", unsafe_allow_html=True)

# --- DATA ENGINE ---

@st.cache_data(ttl=3600)
def get_market_data():
    # Fetch BTC Price History (Max available)
    df = yf.download("BTC-USD", period="max", interval="1d", progress=False, auto_adjust=False)
    
    # Handle MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        if 'Close' in df.columns.get_level_values(0):
            df.columns = df.columns.get_level_values(0)
        elif 'Close' in df.columns.get_level_values(1):
            df.columns = df.columns.get_level_values(1)
            
    # Handle columns to avoid duplicates (Close vs Adj Close)
    if 'Adj Close' in df.columns:
        df = df.drop(columns=['Close'], errors='ignore') # Drop Close if Adj Close exists
        df = df.rename(columns={"Adj Close": "Close"})
    
    # Normalize Index
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
        
    df = df[['Close', 'Open', 'High', 'Low', 'Volume']].copy()
    return df

# --- INDICATOR PROXIES ---

def calc_sth_sopr_proxy(df):
    """
    Proxy for STH-SOPR (Short Term Holder Spent Output Profit Ratio).
    Approximation: Price / 20-Day SMA.
    Logic: If Price > 20SMA, STHs are likely in profit.
    """
    sma20 = df['Close'].rolling(window=20).mean()
    sopr_proxy = df['Close'] / sma20
    return sopr_proxy

def calc_taker_buy_sell_proxy(df):
    """
    Proxy for Taker Buy Sell Ratio.
    Approximation: Derived from Intraday Price Action.
    Logic: (Close - Low) / (High - Low). Closer to 1 implies strong buying pressure.
    Smoothed with 14-day SMA.
    """
    range_len = df['High'] - df['Low']
    buy_pressure = (df['Close'] - df['Low']) / range_len.replace(0, 1) # Avoid div by zero
    ratio = buy_pressure.rolling(window=14).mean()
    # Raw ratio, no artificial scaling
    return ratio

def calc_funding_rate_proxy(df):
    """
    Proxy for Funding Rate.
    Approximation: Trend Deviation (Price - EMA10) / EMA10.
    Logic: High positive deviation implies bullish leverage (positive funding).
    """
    ema10 = df['Close'].ewm(span=10, adjust=False).mean()
    funding_proxy = ((df['Close'] - ema10) / ema10) * 100 # Percentage
    return funding_proxy

def calc_liquidation_risk_proxy(df):
    """
    Proxy for Liquidation Levels.
    Approximation: Volatility * Volume.
    Logic: High Volatility + High Volume = High Liquidation Risk.
    """
    returns = df['Close'].pct_change()
    vol = returns.rolling(window=7).std()
    # Normalize Volume
    vol_norm = (df['Volume'] - df['Volume'].rolling(30).min()) / (df['Volume'].rolling(30).max() - df['Volume'].rolling(30).min())
    risk = vol * vol_norm * 1000 # Scale up
    return risk

def calc_miner_outflows_proxy(df):
    """
    Proxy for Miner Outflows.
    Approximation: Downside Volume (Volume on days where Close < Open).
    Logic: High volume on down days *could* indicate miner selling (among other things).
    """
    # Identify down days
    is_down = df['Close'] < df['Open']
    downside_vol = df['Volume'].where(is_down, 0)
    # Smooth it
    outflows_proxy = downside_vol.rolling(window=14).mean()
    return outflows_proxy

def calc_nupl_proxy(df):
    """
    Proxy for NUPL (Net Unrealized Profit/Loss).
    Approximation: (Price - 200WMA) / 200WMA.
    Logic: 200WMA is often seen as the "cost basis" or "generator price". 
    Distance from it represents unrealized profit.
    """
    ma200w = df['Close'].rolling(window=1400).mean() # 200 weeks * 7 days
    nupl_proxy = (df['Close'] - ma200w) / ma200w
    return nupl_proxy

# --- CHARTING HELPERS ---

def create_metric_chart(title, height=600):
    fig = go.Figure()
    fig.update_layout(
        title=dict(
            text=f"<b>{title}</b>",
            font=dict(size=20, color="#f1f5f9", family="Inter"),
            x=0,
            y=0.95
        ),
        height=height,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=40, t=60, b=20), # Increased top margin for title
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            bgcolor="rgba(0,0,0,0)", font=dict(size=12, color="#cbd5e1")
        ),
        hovermode="x unified",
        xaxis=dict(
            showgrid=True, gridcolor='rgba(255,255,255,0.05)',
            showline=True, linecolor='rgba(255,255,255,0.1)',
            tickfont=dict(size=12, color="#94a3b8")
        ),
        yaxis=dict(
            showgrid=True, gridcolor='rgba(255,255,255,0.05)',
            showline=False,
            tickfont=dict(size=12, color="#94a3b8"),
            side='right'
        ),
        # Watermark
        annotations=[
            dict(
                text="AlphaNatt",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=80, color='rgba(255, 255, 255, 0.04)', family="Inter"),
                textangle=0
            )
        ]
    )
    return fig

# --- MAIN APP ---

# 1. Load Data
try:
    df = get_market_data()
    if df.empty:
        st.error("Failed to load market data.")
        st.stop()
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

# 2. Calculate Metrics
sopr = calc_sth_sopr_proxy(df)
taker_ratio = calc_taker_buy_sell_proxy(df)
funding = calc_funding_rate_proxy(df)
liq_risk = calc_liquidation_risk_proxy(df)
miner_outflows = calc_miner_outflows_proxy(df)
nupl = calc_nupl_proxy(df)

# Current Values for Header
curr_price = df['Close'].iloc[-1]
curr_date = df.index[-1].strftime('%Y-%m-%d')

# --- HEADER ---
st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Bitcoin</span> Indicators & Metrics</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Live Model</span>
            </div>
            <div class="update-text">Upd: {curr_date} UTC</div>
        </div>
    </div>
    <div class="lorem-text">Advanced on-chain metrics and market intelligence dashboard for market analysis.</div>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

# --- DASHBOARD GRID (2x2) ---

# ROW 1
r1c1, r1c2 = st.columns(2)

# --- 1. STH-SOPR ---
with r1c1:
    fig = create_metric_chart("STH-SOPR (Short Term Holder Profit Ratio)")
    limit = 365
    
    # Baseline
    fig.add_hline(y=1.0, line=dict(color="white", width=1, dash="dash"))
    
    # SOPR Line
    fig.add_trace(go.Scatter(
        x=sopr.index[-limit:], y=sopr.iloc[-limit:],
        name="STH-SOPR",
        line=dict(color="#f59e0b", width=2)
    ))
    
    # Moving Average
    sma_sopr = sopr.rolling(7).mean()
    fig.add_trace(go.Scatter(
        x=sma_sopr.index[-limit:], y=sma_sopr.iloc[-limit:],
        name="7D SMA",
        line=dict(color="#ffffff", width=1, dash="dot")
    ))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

# --- 2. TAKER BUY SELL RATIO ---
with r1c2:
    fig = create_metric_chart("Taker Buy Sell Ratio (Volume Pressure)")
    limit = 365
    
    # Baseline
    fig.add_hline(y=0.5, line=dict(color="white", width=1, dash="dash"), annotation_text="Balanced", annotation_position="top left")
    
    # Ratio Line
    fig.add_trace(go.Scatter(
        x=taker_ratio.index[-limit:], y=taker_ratio.iloc[-limit:],
        name="Buy/Sell Ratio",
        line=dict(color="#3b82f6", width=2),
        fill='tozeroy',
        fillcolor='rgba(59, 130, 246, 0.1)'
    ))
    
    # Enable Autoscale
    fig.update_yaxes(autorange=True)
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

st.markdown("<br>", unsafe_allow_html=True)

# ROW 2
r2c1, r2c2 = st.columns(2)

# --- 3. FUTURE POSITION LIQUIDATION ---
with r2c1:
    fig = create_metric_chart("Liquidation Strategy (Risk Zones)")
    limit = 180
    
    # Price (Secondary Y)
    fig.add_trace(go.Scatter(
        x=df.index[-limit:], y=df['Close'].iloc[-limit:],
        name="Price",
        line=dict(color="rgba(255,255,255,0.3)", width=1),
        yaxis="y2"
    ))
    
    # Liquidation Risk Bars
    colors = np.where(liq_risk.iloc[-limit:] > liq_risk.quantile(0.85), "#f43f5e", "#22c55e")
    fig.add_trace(go.Bar(
        x=liq_risk.index[-limit:], y=liq_risk.iloc[-limit:],
        name="Liq Risk",
        marker_color=colors
    ))
    
    fig.update_layout(
        yaxis2=dict(
            overlaying="y",
            side="left",
            showgrid=False,
            showticklabels=False
        )
    )
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

# --- 4. HOURLY FUNDING RATE ---
with r2c2:
    fig = create_metric_chart("Funding Rate (Proxy)")
    limit = 180
    
    # Zero Line
    fig.add_hline(y=0, line=dict(color="white", width=0.5))
    
    # Funding Bars
    colors = np.where(funding.iloc[-limit:] > 0, "#22c55e", "#f43f5e")
    fig.add_trace(go.Bar(
        x=funding.index[-limit:], y=funding.iloc[-limit:],
        name="Funding Rate",
        marker_color=colors
    ))
    
    # Price Overlay
    fig.add_trace(go.Scatter(
        x=df.index[-limit:], y=df['Close'].iloc[-limit:],
        name="Price",
        line=dict(color="rgba(255,255,255,0.5)", width=1),
        yaxis="y2"
    ))
    
    fig.update_layout(
        yaxis2=dict(
            overlaying="y",
            side="left",
            showgrid=False,
            showticklabels=False
        )
    )
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

st.markdown("<br>", unsafe_allow_html=True)

# ROW 3
r3c1, r3c2 = st.columns(2)

# --- 5. MINER OUTFLOWS ---
with r3c1:
    fig = create_metric_chart("Miner Outflows (Downside Volume Proxy)")
    limit = 365
    
    # Price (Secondary Y)
    fig.add_trace(go.Scatter(
        x=df.index[-limit:], y=df['Close'].iloc[-limit:],
        name="Price",
        line=dict(color="rgba(255,255,255,0.8)", width=1.5),
        yaxis="y2"
    ))
    
    # Outflows Bar
    fig.add_trace(go.Bar(
        x=miner_outflows.index[-limit:], y=miner_outflows.iloc[-limit:],
        name="Outflows",
        marker_color="#3b82f6"
    ))
    
    fig.update_layout(
        yaxis2=dict(
            overlaying="y",
            side="left",
            showgrid=False,
            showticklabels=False
        )
    )
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

# --- 6. NUPL ---
with r3c2:
    fig = create_metric_chart("NUPL (Net Unrealized Profit/Loss Proxy)")
    limit = 1095 # 3 years
    
    # Zones
    fig.add_hline(y=0.75, line=dict(color="#f43f5e", dash="dot"), annotation_text="Euphoria", annotation_position="top left")
    fig.add_hline(y=0.5, line=dict(color="#f97316", dash="dot"), annotation_text="Greed", annotation_position="top left")
    fig.add_hline(y=0.25, line=dict(color="#eab308", dash="dot"), annotation_text="Optimism", annotation_position="top left")
    fig.add_hline(y=0, line=dict(color="#22c55e", dash="dot"), annotation_text="Hope/Fear", annotation_position="bottom left")
    
    # NUPL Line
    # Color based on value? Plotly gradient line is hard, use simple line for now
    fig.add_trace(go.Scatter(
        x=nupl.index[-limit:], y=nupl.iloc[-limit:],
        name="NUPL",
        line=dict(color="#a855f7", width=2),
        fill='tozeroy',
        fillcolor='rgba(168, 85, 247, 0.1)'
    ))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})