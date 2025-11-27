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
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="BTC Metrics | AlphaNatt",
    page_icon=" ",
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
    
    /* Card Container */
    .metric-card {
        background: rgba(13, 17, 23, 0.8);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        height: 100%;
        backdrop-filter: blur(12px);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .metric-card:hover {
        border-color: rgba(34, 211, 238, 0.3);
        transform: translateY(-2px);
    }
    
    /* Headers */
    .card-header-row {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 20px;
    }
    .card-title {
        font-size: 18px;
        font-weight: 700;
        color: #f1f5f9;
        letter-spacing: -0.02em;
        margin: 0;
    }
    .card-subtitle {
        font-size: 12px;
        font-weight: 500;
        color: #94a3b8;
        margin-top: 4px;
    }
    
    /* Value Badges */
    .value-badge {
        font-size: 11px;
        font-weight: 700;
        padding: 6px 12px;
        border-radius: 99px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        display: inline-block;
    }
    .badge-bull { background: rgba(34, 211, 238, 0.15); color: #22d3ee; border: 1px solid rgba(34, 211, 238, 0.3); }
    .badge-bear { background: rgba(244, 63, 94, 0.15); color: #f43f5e; border: 1px solid rgba(244, 63, 94, 0.3); }
    .badge-neutral { background: rgba(148, 163, 184, 0.15); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.3); }
    .badge-warn { background: rgba(250, 204, 21, 0.15); color: #facc15; border: 1px solid rgba(250, 204, 21, 0.3); }
    
    /* Big Metric Value */
    .big-metric {
        font-size: 32px;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.03em;
        margin: 10px 0;
    }
    
    /* Section Divider */
    .section-divider {
        height: 1px;
        background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.1), rgba(255,255,255,0));
        margin: 40px 0;
        border: none;
    }
    
    /* Section Title */
    .section-title {
        font-size: 14px;
        font-weight: 700;
        color: #22d3ee;
        text-transform: uppercase;
        letter-spacing: 0.15em;
        margin-bottom: 24px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .section-title::after {
        content: '';
        flex: 1;
        height: 1px;
        background: rgba(34, 211, 238, 0.2);
    }
</style>
""", unsafe_allow_html=True)

# --- DATA ENGINE ---

@st.cache_data(ttl=3600)
def get_market_data():
    # Fetch BTC Price History (Max available)
    df = yf.download("BTC-USD", period="max", interval="1d", progress=False)
    
    # Handle MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # Normalize Index
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
        
    df = df[['Close', 'Open', 'High', 'Low']].copy()
    return df

@st.cache_data(ttl=3600)
def get_fear_greed():
    url = "https://api.alternative.me/fng/?limit=365"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()['data']
        df = pd.DataFrame(data)
        df['value'] = df['value'].astype(int)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df = df.set_index('timestamp').sort_index()
        return df
    except:
        return pd.DataFrame()

# --- INDICATOR CALCULATIONS ---

def calc_pi_cycle(df):
    # Pi Cycle Top: 111 DMA vs 350 DMA * 2
    ma111 = df['Close'].rolling(window=111).mean()
    ma350_x2 = df['Close'].rolling(window=350).mean() * 2
    return ma111, ma350_x2

def calc_2yr_ma_multiplier(df):
    # 2 Year MA (730 days) vs 5x
    ma2yr = df['Close'].rolling(window=730).mean()
    ma2yr_x5 = ma2yr * 5
    return ma2yr, ma2yr_x5

def calc_mayer_multiple(df):
    # Price / 200 DMA
    ma200 = df['Close'].rolling(window=200).mean()
    mm = df['Close'] / ma200
    return mm, ma200

def calc_200w_ma(df):
    # 200 Week MA (1400 days)
    ma200w = df['Close'].rolling(window=1400).mean()
    return ma200w

def calc_puell_multiple(df):
    # Daily Issuance / 365 DMA of Issuance
    # 1. Define Halving Schedule (approximate dates)
    halvings = [
        (datetime(2009, 1, 3), 50),
        (datetime(2012, 11, 28), 25),
        (datetime(2016, 7, 9), 12.5),
        (datetime(2020, 5, 11), 6.25),
        (datetime(2024, 4, 19), 3.125),
        (datetime(2028, 1, 1), 1.5625), # Future
    ]
    
    # Create Issuance Series
    issuance = pd.Series(index=df.index, dtype=float)
    for i in range(len(halvings)):
        date, reward = halvings[i]
        next_date = halvings[i+1][0] if i < len(halvings)-1 else datetime(2099, 1, 1)
        mask = (df.index >= date) & (df.index < next_date)
        issuance[mask] = reward
    
    # Daily Issuance Value ($)
    daily_issuance_usd = issuance * df['Close']
    
    # Puell Multiple
    ma365_issuance = daily_issuance_usd.rolling(window=365).mean()
    puell = daily_issuance_usd / ma365_issuance
    return puell

def calc_rainbow_bands(df):
    # Logarithmic Regression
    # y = a + b * ln(x)
    # But for BTC Rainbow, it's usually Log Price vs Log Time or similar.
    # Simplified Fit: Log Price = a + b * Days
    
    df_reg = df.copy()
    df_reg = df_reg[df_reg['Close'] > 0]
    df_reg['days'] = (df_reg.index - df_reg.index[0]).days + 1
    df_reg['log_price'] = np.log(df_reg['Close'])
    df_reg['log_days'] = np.log(df_reg['days'])
    
    # Fit Log-Log (Power Lawish)
    # log(P) = a + b * log(days)
    coeffs = np.polyfit(df_reg['log_days'], df_reg['log_price'], 1)
    
    # Generate Bands
    # Base fit
    fitted_log = coeffs[0] * df_reg['log_days'] + coeffs[1]
    
    bands = {}
    # Standard Rainbow Bands (offsets)
    offsets = {
        'Fire Sale': -0.5,
        'Buy': 0.0,
        'Accumulate': 0.5,
        'Fair': 1.0,
        'Hold': 1.5,
        'Sell': 2.0,
        'FOMO': 2.5,
        'Bubble': 3.0
    }
    
    for name, off in offsets.items():
        bands[name] = np.exp(fitted_log + off)
        
    return bands

def calc_volatility(df, window=30):
    log_ret = np.log(df['Close'] / df['Close'].shift(1))
    vol = log_ret.rolling(window=window).std() * np.sqrt(365) * 100
    return vol

# --- CHARTING HELPERS ---

def create_premium_chart(title, height=450):
    fig = go.Figure()
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=50, t=20, b=20),
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            bgcolor="rgba(0,0,0,0)", font=dict(size=11, color="#cbd5e1")
        ),
        hovermode="x unified",
        xaxis=dict(
            showgrid=True, gridcolor='rgba(255,255,255,0.05)',
            showline=True, linecolor='rgba(255,255,255,0.1)',
            tickfont=dict(size=11, color="#94a3b8")
        ),
        yaxis=dict(
            showgrid=True, gridcolor='rgba(255,255,255,0.05)',
            showline=False,
            tickfont=dict(size=11, color="#94a3b8"),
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
df = get_market_data()
fg_df = get_fear_greed()

if df.empty:
    st.error("Failed to load market data.")
    st.stop()

# 2. Calculate All Metrics
pi_short, pi_long = calc_pi_cycle(df)
ma2yr, ma2yr_x5 = calc_2yr_ma_multiplier(df)
mm, ma200 = calc_mayer_multiple(df)
ma200w = calc_200w_ma(df)
puell = calc_puell_multiple(df)
rainbow_bands = calc_rainbow_bands(df)
vol_30 = calc_volatility(df)

# Current Values
curr_price = df['Close'].iloc[-1]
curr_pi_short = pi_short.iloc[-1]
curr_pi_long = pi_long.iloc[-1]
pi_status = "Neutral"
if curr_pi_short > curr_pi_long: pi_status = "Cycle Top"

curr_mm = mm.iloc[-1]
curr_puell = puell.iloc[-1]
curr_vol = vol_30.iloc[-1]
curr_fg = fg_df['value'].iloc[-1] if not fg_df.empty else 50

# --- HEADER SECTION ---
st.markdown("""
<div style="margin-bottom: 40px;">
    <h1 style="font-family: 'Inter'; font-weight: 900; font-size: 3rem; background: linear-gradient(90deg, #22d3ee, #a855f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin: 0;">
        BTC METRICS (IGNORE FOR NOW)
    </h1>
    <div style="font-family: 'Inter'; color: #94a3b8; font-size: 1.1rem; margin-top: 8px; letter-spacing: 0.02em;">
        Advanced Cycle & Valuation Models
    </div>
</div>
""", unsafe_allow_html=True)

# Key Stats Row
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("Bitcoin Price", f"${curr_price:,.0f}", f"{df['Close'].pct_change().iloc[-1]*100:.2f}%")
with k2:
    st.metric("Fear & Greed", f"{curr_fg}", "Sentiment")
with k3:
    st.metric("Mayer Multiple", f"{curr_mm:.2f}", "Valuation")
with k4:
    st.metric("Puell Multiple", f"{curr_puell:.2f}", "Miner Rev")

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

# --- SECTION 1: CYCLE TOPS ---
st.markdown('<div class="section-title">🔄 Cycle Top Indicators</div>', unsafe_allow_html=True)

c1, c2 = st.columns(2)

with c1:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    badge_cls = "badge-bear" if curr_pi_short > curr_pi_long else "badge-neutral"
    st.markdown(f"""
    <div class="card-header-row">
        <div>
            <div class="card-title">Pi Cycle Top</div>
            <div class="card-subtitle">111 DMA vs 350 DMA x2</div>
        </div>
        <div class="value-badge {badge_cls}">{pi_status}</div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = create_premium_chart("Pi Cycle")
    fig.update_yaxes(type="log")
    
    # Plot
    limit = 1460 # 4 years
    fig.add_trace(go.Scatter(x=df.index[-limit:], y=df['Close'].iloc[-limit:], name="Price", line=dict(color="rgba(255,255,255,0.2)", width=1)))
    fig.add_trace(go.Scatter(x=pi_short.index[-limit:], y=pi_short.iloc[-limit:], name="111 DMA", line=dict(color="#facc15", width=2)))
    fig.add_trace(go.Scatter(x=pi_long.index[-limit:], y=pi_long.iloc[-limit:], name="350 DMA x2", line=dict(color="#22d3ee", width=2)))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

with c2:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    curr_2yr = ma2yr.iloc[-1]
    curr_2yr_x5 = ma2yr_x5.iloc[-1]
    status_2yr = "Accumulate"
    badge_cls = "badge-bull"
    if curr_price > curr_2yr_x5:
        status_2yr = "Sell Zone"
        badge_cls = "badge-bear"
    elif curr_price > curr_2yr:
        status_2yr = "Hold"
        badge_cls = "badge-neutral"
        
    st.markdown(f"""
    <div class="card-header-row">
        <div>
            <div class="card-title">2-Year MA Multiplier</div>
            <div class="card-subtitle">Long Term Investment Zones</div>
        </div>
        <div class="value-badge {badge_cls}">{status_2yr}</div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = create_premium_chart("2-Year MA")
    fig.update_yaxes(type="log")
    
    limit = 1460
    fig.add_trace(go.Scatter(x=ma2yr_x5.index[-limit:], y=ma2yr_x5.iloc[-limit:], name="Sell Line (x5)", line=dict(color="#f43f5e", width=1.5)))
    fig.add_trace(go.Scatter(x=ma2yr.index[-limit:], y=ma2yr.iloc[-limit:], name="Buy Line (MA)", line=dict(color="#22c55e", width=1.5), fill='tonexty', fillcolor='rgba(34, 197, 94, 0.05)'))
    fig.add_trace(go.Scatter(x=df.index[-limit:], y=df['Close'].iloc[-limit:], name="Price", line=dict(color="#ffffff", width=1.5)))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

# --- SECTION 2: VALUATION ---
st.markdown('<div class="section-title">💎 Valuation Models</div>', unsafe_allow_html=True)

c3, c4 = st.columns(2)

with c3:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    badge_cls = "badge-neutral"
    if curr_mm > 2.4: badge_cls = "badge-bear"
    elif curr_mm < 0.8: badge_cls = "badge-bull"
    
    st.markdown(f"""
    <div class="card-header-row">
        <div>
            <div class="card-title">Mayer Multiple</div>
            <div class="card-subtitle">Price vs 200 DMA</div>
        </div>
        <div class="value-badge {badge_cls}">{curr_mm:.2f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = create_premium_chart("Mayer Multiple")
    
    limit = 1095 # 3 years
    # Bands
    fig.add_hline(y=2.4, line=dict(color="#f43f5e", dash="dot"), annotation_text="Overbought", annotation_position="top left")
    fig.add_hline(y=1.0, line=dict(color="#94a3b8", dash="dash"))
    fig.add_hline(y=0.8, line=dict(color="#22c55e", dash="dot"), annotation_text="Oversold", annotation_position="bottom left")
    
    fig.add_trace(go.Scatter(x=mm.index[-limit:], y=mm.iloc[-limit:], name="Mayer Multiple", line=dict(color="#a855f7", width=2), fill='tozeroy', fillcolor='rgba(168, 85, 247, 0.1)'))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

with c4:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    # Rainbow Chart
    curr_band = "Unknown"
    # Simple check which band we are in
    for name, series in rainbow_bands.items():
        if curr_price < series[-1]:
            curr_band = name
            break
            
    st.markdown(f"""
    <div class="card-header-row">
        <div>
            <div class="card-title">Bitcoin Rainbow Chart</div>
            <div class="card-subtitle">Logarithmic Regression Bands</div>
        </div>
        <div class="value-badge badge-neutral">{curr_band}</div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = create_premium_chart("Rainbow")
    fig.update_yaxes(type="log")
    
    limit = 2000
    colors = ['#3b82f6', '#22c55e', '#84cc16', '#eab308', '#f97316', '#ef4444', '#b91c1c', '#7f1d1d']
    names = list(rainbow_bands.keys())
    
    for i, name in enumerate(names):
        c = colors[i % len(colors)]
        fig.add_trace(go.Scatter(x=df.index[-limit:], y=rainbow_bands[name][-limit:], name=name, line=dict(color=c, width=1)))
        
    fig.add_trace(go.Scatter(x=df.index[-limit:], y=df['Close'].iloc[-limit:], name="Price", line=dict(color="white", width=2)))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

# --- SECTION 3: SUPPLY & MINERS ---
st.markdown('<div class="section-title">⛏️ Supply & Issuance</div>', unsafe_allow_html=True)

c5, c6 = st.columns(2)

with c5:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    badge_cls = "badge-neutral"
    if curr_puell < 0.5: badge_cls = "badge-bull"
    elif curr_puell > 4.0: badge_cls = "badge-bear"
    
    st.markdown(f"""
    <div class="card-header-row">
        <div>
            <div class="card-title">Puell Multiple</div>
            <div class="card-subtitle">Miner Revenue vs 1-Year Avg</div>
        </div>
        <div class="value-badge {badge_cls}">{curr_puell:.2f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = create_premium_chart("Puell")
    
    limit = 1460
    fig.add_hline(y=4.0, line=dict(color="#f43f5e", dash="dot"), annotation_text="Profit Taking", annotation_position="top left")
    fig.add_hline(y=0.5, line=dict(color="#22c55e", dash="dot"), annotation_text="Miner Capitulation", annotation_position="bottom left")
    
    fig.add_trace(go.Scatter(x=puell.index[-limit:], y=puell.iloc[-limit:], name="Puell Multiple", line=dict(color="#f59e0b", width=1.5), fill='tozeroy', fillcolor='rgba(245, 158, 11, 0.1)'))
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

with c6:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    st.markdown(f"""
    <div class="card-header-row">
        <div>
            <div class="card-title">200 Week Moving Average</div>
            <div class="card-subtitle">The "Generator" Price</div>
        </div>
        <div class="value-badge badge-neutral">${ma200w.iloc[-1]:,.0f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    fig = create_premium_chart("200WMA")
    fig.update_yaxes(type="log")
    
    limit = 2000
    fig.add_trace(go.Scatter(x=df.index[-limit:], y=df['Close'].iloc[-limit:], name="Price", line=dict(color="rgba(255,255,255,0.3)", width=1)))
    fig.add_trace(go.Scatter(x=ma200w.index[-limit:], y=ma200w.iloc[-limit:], name="200 Week MA", line=dict(color="#3b82f6", width=2)))
    
    # Heatmap style dots for price relative to 200WMA?
    # Let's just keep it clean lines for now as requested "aesthetic"
    
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)