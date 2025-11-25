import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import requests
from datetime import datetime, timedelta
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Cycle Metrics | AlphaNatt",
    page_icon=" ",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- INJECT THEME ---
inject_custom_css()

# --- CUSTOM CSS ---
st.markdown("""
<style>
    /* Card Container */
    .metric-card {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 16px;
        padding: 20px;
        height: 100%;
        backdrop-filter: blur(10px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
        transition: transform 0.2s, border-color 0.2s;
    }
    .metric-card:hover {
        border-color: rgba(255, 255, 255, 0.15);
        transform: translateY(-2px);
    }
    
    /* Headers */
    .card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 15px;
    }
    .card-title {
        font-family: 'Inter', sans-serif;
        font-size: 16px;
        font-weight: 600;
        color: #e2e8f0;
        letter-spacing: 0.02em;
    }
    .card-value {
        font-family: 'Inter', sans-serif;
        font-size: 20px;
        font-weight: 700;
        color: #fff;
    }
    .card-sub {
        font-size: 11px;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    /* Status Pills */
    .status-pill {
        padding: 4px 10px;
        border-radius: 99px;
        font-size: 10px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .status-neutral { background: rgba(148, 163, 184, 0.2); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.3); }
    .status-bullish { background: rgba(34, 211, 238, 0.15); color: #22d3ee; border: 1px solid rgba(34, 211, 238, 0.3); }
    .status-bearish { background: rgba(244, 63, 94, 0.15); color: #f43f5e; border: 1px solid rgba(244, 63, 94, 0.3); }
    .status-warning { background: rgba(250, 204, 21, 0.15); color: #facc15; border: 1px solid rgba(250, 204, 21, 0.3); }

</style>
""", unsafe_allow_html=True)

# --- DATA ENGINE ---

@st.cache_data(ttl=3600)
def get_market_data():
    # Fetch BTC Price History
    df = yf.download("BTC-USD", period="10y", interval="1d", progress=False)
    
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

def calc_mayer_multiple(df):
    sma200 = df['Close'].rolling(window=200).mean()
    mm = df['Close'] / sma200
    return mm, sma200

def calc_pi_cycle(df):
    sma111 = df['Close'].rolling(window=111).mean()
    sma350_x2 = df['Close'].rolling(window=350).mean() * 2
    return sma111, sma350_x2

def calc_2yr_ma_multiplier(df):
    # 2 Year MA = 730 days
    ma2yr = df['Close'].rolling(window=730).mean()
    ma2yr_x5 = ma2yr * 5
    return ma2yr, ma2yr_x5

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def calc_volatility(df, window=30):
    # Annualized Volatility
    log_ret = np.log(df['Close'] / df['Close'].shift(1))
    vol = log_ret.rolling(window=window).std() * np.sqrt(365) * 100
    return vol

# --- CHARTING HELPERS ---

def create_base_chart(title, height=350):
    fig = go.Figure()
    fig.update_layout(
        title=dict(text=title, font=dict(family="Inter", size=14, color="#cbd5e1"), x=0, y=1),
        height=height,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=10, r=10, t=30, b=10),
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#94a3b8")
        ),
        hovermode="x unified",
        xaxis=dict(
            showgrid=False, 
            showline=True, linecolor='rgba(255,255,255,0.1)',
            tickfont=dict(size=10, color="#64748b")
        ),
        yaxis=dict(
            showgrid=True, gridcolor='rgba(255,255,255,0.05)',
            showline=False,
            tickfont=dict(size=10, color="#64748b")
        ),
        # Watermark
        annotations=[
            dict(
                text="AlphaNatt",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=60, color='rgba(255, 255, 255, 0.04)', family="Inter"),
                textangle=0
            )
        ]
    )
    return fig

# --- MAIN APP ---

# Load Data
df = get_market_data()
fg_df = get_fear_greed()

if df.empty:
    st.error("Failed to load market data.")
    st.stop()

# Calculate Indicators
mm, mm_sma = calc_mayer_multiple(df)
pi_short, pi_long = calc_pi_cycle(df)
ma2yr, ma2yr_x5 = calc_2yr_ma_multiplier(df)
rsi_14 = calc_rsi(df['Close'], 14)
vol_30 = calc_volatility(df, 30)

# Current Values
curr_price = df['Close'].iloc[-1]
curr_mm = mm.iloc[-1]
curr_fg = fg_df['value'].iloc[-1] if not fg_df.empty else 50
curr_fg_text = fg_df['value_classification'].iloc[-1] if not fg_df.empty else "Neutral"

# Header
st.markdown(f"""
<div style="margin-bottom: 30px;">
    <h1 style="font-family: 'Inter'; font-weight: 800; font-size: 2.5rem; background: linear-gradient(90deg, #fff, #94a3b8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin: 0;">
        Cycle Metrics
    </h1>
    <div style="font-family: 'Inter'; color: #64748b; font-size: 0.9rem; margin-top: 5px;">
        Advanced On-Chain & Technical Cycle Indicators
    </div>
</div>
""", unsafe_allow_html=True)

# --- ROW 1: FEAR & GREED | MAYER MULTIPLE ---
c1, c2 = st.columns(2)

with c1:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    # Custom Gauge for Fear & Greed
    fig_fg = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = curr_fg,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': f"<b>Fear & Greed</b><br><span style='font-size:0.8em;color:gray'>{curr_fg_text}</span>"},
        gauge = {
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "rgba(255,255,255,0.2)"},
            'bar': {'color': "rgba(255,255,255,0.8)"},
            'bgcolor': "rgba(0,0,0,0)",
            'borderwidth': 0,
            'steps': [
                {'range': [0, 25], 'color': "rgba(244, 63, 94, 0.3)"},
                {'range': [25, 50], 'color': "rgba(250, 204, 21, 0.3)"},
                {'range': [50, 75], 'color': "rgba(34, 211, 238, 0.3)"},
                {'range': [75, 100], 'color': "rgba(16, 185, 129, 0.3)"}],
        }
    ))
    fig_fg.update_layout(height=300, margin=dict(l=30, r=30, t=50, b=30), paper_bgcolor='rgba(0,0,0,0)', font={'family': "Inter", 'color': "white"})
    st.plotly_chart(fig_fg, use_container_width=True, config={'displayModeBar': False})
    
    # Mini History Chart below gauge
    if not fg_df.empty:
        fig_fg_hist = go.Figure()
        fig_fg_hist.add_trace(go.Scatter(x=fg_df.index, y=fg_df['value'], fill='tozeroy', line=dict(color='#cbd5e1', width=1), fillcolor='rgba(203, 213, 225, 0.1)'))
        fig_fg_hist.update_layout(height=100, margin=dict(l=0,r=0,t=0,b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', xaxis=dict(visible=False), yaxis=dict(visible=False))
        st.plotly_chart(fig_fg_hist, use_container_width=True, config={'displayModeBar': False})

    st.markdown('</div>', unsafe_allow_html=True)

with c2:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    # Mayer Multiple Chart
    fig_mm = create_base_chart("Mayer Multiple")
    
    # Bands
    fig_mm.add_hline(y=2.4, line=dict(color="#f43f5e", dash="dot"), annotation_text="Overbought (2.4)", annotation_position="top left")
    fig_mm.add_hline(y=1.0, line=dict(color="#94a3b8", dash="dash"), annotation_text="Fair (1.0)", annotation_position="top left")
    fig_mm.add_hline(y=0.6, line=dict(color="#22d3ee", dash="dot"), annotation_text="Oversold (0.6)", annotation_position="bottom left")
    
    # Main Line
    fig_mm.add_trace(go.Scatter(x=mm.index, y=mm, name="Mayer Multiple", line=dict(color="#cbd5e1", width=1.5)))
    
    # Color logic for current value
    mm_color = "status-neutral"
    if curr_mm > 2.4: mm_color = "status-bearish"
    elif curr_mm < 0.6: mm_color = "status-bullish"
    
    st.markdown(f"""
    <div class="card-header">
        <div>
            <div class="card-title">Mayer Multiple</div>
            <div class="card-sub">Price / 200 DMA</div>
        </div>
        <div class="status-pill {mm_color}">{curr_mm:.2f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.plotly_chart(fig_mm, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)

# --- ROW 2: PI CYCLE | 2-YEAR MA ---
c3, c4 = st.columns(2)

with c3:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    fig_pi = create_base_chart("Pi Cycle Top Indicator")
    
    # Log Scale for Price
    fig_pi.update_yaxes(type="log")
    
    fig_pi.add_trace(go.Scatter(x=df.index, y=df['Close'], name="Price", line=dict(color="rgba(255,255,255,0.3)", width=1)))
    fig_pi.add_trace(go.Scatter(x=pi_short.index, y=pi_short, name="111 DMA", line=dict(color="#facc15", width=1.5)))
    fig_pi.add_trace(go.Scatter(x=pi_long.index, y=pi_long, name="350 DMA x2", line=dict(color="#22d3ee", width=1.5)))
    
    # Highlight Crossovers (Tops)
    # Simple check: where 111 crosses above 350x2
    crosses = (pi_short > pi_long) & (pi_short.shift(1) <= pi_long.shift(1))
    cross_dates = pi_short[crosses].index
    if len(cross_dates) > 0:
        fig_pi.add_trace(go.Scatter(
            x=cross_dates, y=pi_short[crosses], mode='markers', 
            marker=dict(color='#f43f5e', size=10, symbol='x'),
            name="Cycle Top Signal"
        ))
    
    st.markdown(f"""
    <div class="card-header">
        <div>
            <div class="card-title">Pi Cycle Top</div>
            <div class="card-sub">111 DMA vs 350 DMA x2</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.plotly_chart(fig_pi, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

with c4:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    fig_2y = create_base_chart("2-Year MA Multiplier")
    fig_2y.update_yaxes(type="log")
    
    # Fill Area
    fig_2y.add_trace(go.Scatter(
        x=ma2yr_x5.index, y=ma2yr_x5, name="2Y MA x5",
        line=dict(color="#f43f5e", width=1)
    ))
    fig_2y.add_trace(go.Scatter(
        x=ma2yr.index, y=ma2yr, name="2Y MA",
        line=dict(color="#10b981", width=1),
        fill='tonexty', fillcolor='rgba(255, 255, 255, 0.05)'
    ))
    fig_2y.add_trace(go.Scatter(
        x=df.index, y=df['Close'], name="Price",
        line=dict(color="#ffffff", width=1.5)
    ))
    
    st.markdown(f"""
    <div class="card-header">
        <div>
            <div class="card-title">2-Year MA Multiplier</div>
            <div class="card-sub">Long Term Investment Zones</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.plotly_chart(fig_2y, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)


st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)

# --- ROW 3: RSI TREND | VOLATILITY ---
c5, c6 = st.columns(2)

with c5:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    fig_rsi = create_base_chart("RSI Momentum")
    
    # Zones
    fig_rsi.add_hrect(y0=70, y1=100, fillcolor="rgba(244, 63, 94, 0.1)", line_width=0)
    fig_rsi.add_hrect(y0=0, y1=30, fillcolor="rgba(34, 211, 238, 0.1)", line_width=0)
    fig_rsi.add_hline(y=50, line=dict(color="rgba(255,255,255,0.2)", dash="dot"))
    
    fig_rsi.add_trace(go.Scatter(x=rsi_14.index, y=rsi_14, name="RSI 14", line=dict(color="#cbd5e1", width=1.5)))
    
    curr_rsi = rsi_14.iloc[-1]
    rsi_col = "status-neutral"
    if curr_rsi > 70: rsi_col = "status-bearish"
    elif curr_rsi < 30: rsi_col = "status-bullish"
    
    st.markdown(f"""
    <div class="card-header">
        <div>
            <div class="card-title">RSI Momentum</div>
            <div class="card-sub">14-Day Relative Strength</div>
        </div>
        <div class="status-pill {rsi_col}">{curr_rsi:.1f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.plotly_chart(fig_rsi, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)

with c6:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    
    fig_vol = create_base_chart("Annualized Volatility")
    
    fig_vol.add_trace(go.Scatter(
        x=vol_30.index, y=vol_30, name="30D Volatility",
        line=dict(color="#a855f7", width=1.5),
        fill='tozeroy', fillcolor='rgba(168, 85, 247, 0.1)'
    ))
    
    curr_vol = vol_30.iloc[-1]
    
    st.markdown(f"""
    <div class="card-header">
        <div>
            <div class="card-title">Bitcoin Volatility</div>
            <div class="card-sub">30-Day Annualized</div>
        </div>
        <div class="status-pill status-neutral">{curr_vol:.1f}%</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.plotly_chart(fig_vol, use_container_width=True, config={'displayModeBar': False})
    st.markdown('</div>', unsafe_allow_html=True)
