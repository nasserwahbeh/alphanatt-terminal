import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Fair Value | AlphaNatt", 
    page_icon=" ", 
    layout="wide", 
    initial_sidebar_state="collapsed"
)
# --- LIQUID AETHER CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    
    /* === GLOBAL & BACKGROUND === */
    .stApp {
        background-color: #030712;
        font-family: 'Inter', sans-serif;
    }

    /* === SIDEBAR STYLING === */
    section[data-testid="stSidebar"] {
        /* Match the main page background for seamless look */
        background: linear-gradient(135deg, #030712 0%, #050914 50%, #0b1021 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.05); /* Subtle edge */
    }
    
    /* Sidebar Text Color */
    section[data-testid="stSidebar"] .css-17lntkn, 
    section[data-testid="stSidebar"] h1, 
    section[data-testid="stSidebar"] h2, 
    section[data-testid="stSidebar"] h3, 
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] div {
        color: #94a3b8 !important; /* Slate-400 text */
    }

    /* Atmospheric Glows (Fixed Background) */
    .glow-container {
        position: fixed;
        top: 0; left: 0; width: 100%; height: 100%;
        z-index: -1;
        pointer-events: none;
        overflow: hidden;
    }
    .glow-blob {
        position: absolute;
        border-radius: 50%;
        filter: blur(120px);
        opacity: 0.4;
    }
    .blob-1 { top: -20%; left: 10%; width: 600px; height: 600px; background: rgba(37, 99, 235, 0.15); animation: pulse 8s infinite alternate; }
    .blob-2 { bottom: -10%; right: 10%; width: 500px; height: 500px; background: rgba(147, 51, 234, 0.15); animation: pulse 12s infinite alternate; }
    .blob-3 { top: 40%; left: 40%; width: 300px; height: 300px; background: rgba(6, 182, 212, 0.05); }

    @keyframes pulse {
        0% { opacity: 0.3; transform: scale(1); }
        100% { opacity: 0.5; transform: scale(1.1); }
    }

    /* Hide specific Streamlit elements */
    .stDeployButton { display: none !important; }
    footer { display: none !important; }
    
    .block-container { padding-top: 1rem !important; max-width: 1400px !important; }

    /* === HEADER STYLES === */
    .header-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        width: 100%;
        padding-top: 1rem;
        margin-bottom: 1rem;
    }

    .main-title {
        font-size: 4rem;
        font-weight: 200;
        color: white;
        letter-spacing: -0.02em;
        line-height: 1;
        margin: 0;
        text-shadow: 0 0 20px rgba(255, 255, 255, 0.1);
    }
    .title-gradient {
        font-weight: 700;
        background: linear-gradient(to right, #67e8f9, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 25px rgba(34,211,238,0.6));
    }

    .lorem-text {
        text-align: left;
        color: #e2e8f0;
        font-size: 1rem;
        font-weight: 500;
        letter-spacing: 0.05em;
        margin-top: 0.5rem;
        width: 100%;
        opacity: 0.9;
        text-shadow: 0 0 10px rgba(226, 232, 240, 0.3);
    }

    /* Top Right Info Block */
    .top-right-info {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 6px;
    }
    
    /* Live Indicator */
    .live-indicator {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 0.1em;
        color: #22d3ee;
        text-transform: uppercase;
        background: rgba(34, 211, 238, 0.15);
        padding: 8px 16px;
        border-radius: 99px;
        border: 1px solid rgba(34, 211, 238, 0.4);
        box-shadow: 0 0 20px rgba(34, 211, 238, 0.4);
        text-shadow: 0 0 8px rgba(34, 211, 238, 0.8);
    }
    .ping-dot {
        position: relative;
        width: 8px;
        height: 8px;
        background: #22d3ee;
        border-radius: 50%;
        box-shadow: 0 0 10px #22d3ee;
    }
    .ping-dot::after {
        content: ''; position: absolute; inset: -4px; border-radius: 50%;
        background: #22d3ee; opacity: 0.4; animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;
    }
    @keyframes ping { 75%, 100% { transform: scale(2); opacity: 0; } }

    .update-text {
        font-size: 11px;
        font-weight: 600;
        color: #94a3b8;
        font-family: monospace;
        text-shadow: 0 0 5px rgba(148, 163, 184, 0.5);
    }

    /* === PILL METRICS (Floating Cards) === */
    .pill-container {
        display: flex;
        gap: 16px;
        width: 100%;
    }
    .floating-pill {
        flex: 1;
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 24px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        position: relative;
        overflow: hidden;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
    }
    
    .floating-pill::before {
        content: ''; position: absolute; inset: 0;
        background: linear-gradient(to right, rgba(6,182,212,0.15), rgba(168,85,247,0.15));
        opacity: 0; transition: opacity 0.5s; filter: blur(20px);
    }
    .floating-pill:hover::before { opacity: 1; }
    
    /* Text Styles for Pills */
    .pill-label { 
        font-size: 11px; font-weight: 800; color: #cbd5e1; 
        letter-spacing: 0.15em; text-transform: uppercase; margin-bottom: 6px; z-index: 1; 
        text-shadow: 0 0 10px rgba(203, 213, 225, 0.4);
    }
    .pill-value { 
        font-size: 1.8rem; font-weight: 600; color: white; z-index: 1; 
        text-shadow: 0 0 25px rgba(255, 255, 255, 0.6);
    }
    .pill-sub { 
        font-size: 11px; font-weight: 600; color: #94a3b8; z-index: 1; margin-top: 4px; 
        text-shadow: 0 0 8px rgba(148, 163, 184, 0.4);
    }

    /* Valuation State Colors */
    .val-overvalued { color: #f43f5e; text-shadow: 0 0 20px rgba(244, 63, 94, 0.6); }
    .val-undervalued { color: #22d3ee; text-shadow: 0 0 20px rgba(34, 211, 238, 0.6); }
    .val-fair { color: #e2e8f0; text-shadow: 0 0 20px rgba(226, 232, 240, 0.6); }

</style>

<!-- Background Blobs -->
<div class="glow-container">
    <div class="glow-blob blob-1"></div>
    <div class="glow-blob blob-2"></div>
    <div class="glow-blob blob-3"></div>
</div>
""", unsafe_allow_html=True)

# --- HYBRID DATA ENGINE ---
@st.cache_data(ttl=1)
def get_hybrid_data():
    # 1. Fetch M2 from Google Sheet
    sheet_url = "https://docs.google.com/spreadsheets/d/1QkEUXSVxPqBgEhNxtoKY7sra5yc1515WqydeFSg7ibQ/export?format=csv"
    try:
        m2_df = pd.read_csv(sheet_url)
        m2_df.columns = m2_df.columns.str.strip().str.lower()
        m2_df["time"] = pd.to_datetime(m2_df["time"], unit="s")
        m2_df = m2_df.set_index("time").sort_index()
        m2_series = m2_df["lag 0"].rename("m2")
    except:
        return pd.DataFrame()

    # 2. Fetch LIVE BTC Price
    btc_df = yf.download("BTC-USD", period="10y", interval="1d", progress=False)
    if isinstance(btc_df.columns, pd.MultiIndex): 
        btc_df.columns = btc_df.columns.get_level_values(0)
    if btc_df.index.tz is not None:
        btc_df.index = btc_df.index.tz_localize(None)

    # 3. Merge
    df = pd.DataFrame(index=btc_df.index)
    df["close"] = btc_df["Close"]
    df["m2"] = m2_series.reindex(df.index, method='ffill')
    df["m2"] = df["m2"].ffill()
    
    return df.dropna()

@st.cache_data(ttl=3600)
def run_regression_model(df):
    df["log_BTC"] = np.log(df["close"])
    df["log_M2"] = np.log(df["m2"])
    
    min_training_samples = 365
    update_frequency = 7
    poly = PolynomialFeatures(degree=2)
    
    df["fair_value"] = np.nan
    df["residual_std"] = np.nan
    
    n = len(df)
    
    for i in range(min_training_samples, n, update_frequency):
        train = df.iloc[:i]
        X_poly = poly.fit_transform(train[["log_M2"]].values)
        y_train = train["log_BTC"].values
        
        model = LinearRegression().fit(X_poly, y_train)
        preds = model.predict(X_poly)
        residual_std = (y_train - preds).std()
        
        end = min(i + update_frequency, n)
        window_m2 = df.iloc[i:end][["log_M2"]].values
        window_poly = poly.transform(window_m2)
        pred_log = model.predict(window_poly)
        
        df.iloc[i:end, df.columns.get_loc("fair_value")] = np.exp(pred_log)
        df.iloc[i:end, df.columns.get_loc("residual_std")] = residual_std
            
    if np.isnan(df["fair_value"].iloc[-1]):
        df["fair_value"] = df["fair_value"].ffill()
        df["residual_std"] = df["residual_std"].ffill()

    df["fair_log"] = np.log(df["fair_value"])
    df["upper_1"] = np.exp(df["fair_log"] + df["residual_std"])
    df["lower_1"] = np.exp(df["fair_log"] - df["residual_std"])
    df["upper_2"] = np.exp(df["fair_log"] + 2 * df["residual_std"])
    df["lower_2"] = np.exp(df["fair_log"] - 2 * df["residual_std"])
    df["z_score"] = (df["log_BTC"] - df["fair_log"]) / df["residual_std"]
    
    return df[df["fair_value"].notna()]

# --- EXECUTION & UI ---
raw_df = get_hybrid_data()
last_date = raw_df.index[-1].strftime('%Y-%m-%d') if not raw_df.empty else "Loading..."

# 1. HEADER
st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Bitcoin Fair Value</span> Model</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Live Model</span>
            </div>
            <div class="update-text">Upd: {last_date} UTC</div>
        </div>
    </div>
    <div class="lorem-text">Macroeconomic Fair Value Analysis Via M2 Money Supply Polynomial Regression</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

if not raw_df.empty:
    df = run_regression_model(raw_df)
    
    # Zoom Slider (kept functional but minimalist)
    years = st.slider("ZOOM (YEARS)", 1, 8, 5)
    df_zoom = df.last(f"{years}Y")
    latest = df.iloc[-1]
    
    z = latest['z_score']
    if z > 1.5: sig_text, sig_class = "OVERVALUED", "val-overvalued"
    elif z < -1.5: sig_text, sig_class = "UNDERVALUED", "val-undervalued"
    else: sig_text, sig_class = "FAIR VALUE", "val-fair"

    # 2. MAIN CHART (Price vs FV)
    fig = go.Figure()
    
    # Bands (Filled areas)
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['upper_2'], line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['lower_2'], fill='tonexty', fillcolor='rgba(168, 85, 247, 0.1)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['upper_1'], line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['lower_1'], fill='tonexty', fillcolor='rgba(34, 211, 238, 0.15)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    
    # Lines
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['fair_value'], name='Fair Value', line=dict(color='#cbd5e1', width=2, dash='dash')))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['close'], name='BTC Price', line=dict(color='#22d3ee', width=2)))

    fig.update_layout(
        height=500,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=40, r=20, t=20, b=40),
        showlegend=True,
        legend=dict(
            yanchor="top", y=0.99, xanchor="left", x=0.01,
            bgcolor="rgba(0,0,0,0)", font=dict(color='#cbd5e1', size=12, family="Inter")
        ),
        hovermode="x unified",
        xaxis=dict(
            showgrid=True, gridcolor='rgba(255,255,255,0.08)',
            showline=True, linewidth=1, linecolor='rgba(255,255,255,0.2)',
            tickfont=dict(color='#cbd5e1', size=11, family="Inter")
        ),
        yaxis=dict(
            type='log',
            dtick=1, # Autoscale with powers of 10
            showgrid=True, gridcolor='rgba(255,255,255,0.08)',
            showline=True, linewidth=1, linecolor='rgba(255,255,255,0.2)',
            tickfont=dict(color='#cbd5e1', size=11, family="Inter")
        ),
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

    # 3. BOTTOM DECK (Metrics)
    # 5 Columns for the metrics
    c1, c2, c3, c4, c5 = st.columns(5)
    
    with c1:
        st.markdown(f"""<div class="floating-pill"><div class="pill-label">Bitcoin Price</div><div class="pill-value">${latest['close']:,.0f}</div><div class="pill-sub">Last Daily Close</div></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="floating-pill"><div class="pill-label">Fair Value</div><div class="pill-value">${latest['fair_value']:,.0f}</div><div class="pill-sub">M2 Implied</div></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="floating-pill"><div class="pill-label">Z-Score</div><div class="pill-value">{z:.2f}σ</div><div class="pill-sub">Deviation</div></div>""", unsafe_allow_html=True)
    with c4:
        st.markdown(f"""<div class="floating-pill"><div class="pill-label">Cycle Top</div><div class="pill-value">${latest['upper_2']:,.0f}</div><div class="pill-sub">+2 Sigma</div></div>""", unsafe_allow_html=True)
    with c5:
        st.markdown(f"""<div class="floating-pill"><div class="pill-label">Valuation</div><div class="pill-value {sig_class}" style="font-size: 1.5rem;">{sig_text}</div><div class="pill-sub">Model State</div></div>""", unsafe_allow_html=True)

    st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)

    # 4. OSCILLATOR CHART (Z-Score)
    z_vals = df_zoom['z_score'].values
    colors = np.where(z_vals > 1.5, '#f43f5e', np.where(z_vals < -1.5, '#22d3ee', '#64748b'))
    
    osc = go.Figure()
    osc.add_trace(go.Bar(x=df_zoom.index, y=df_zoom['z_score'], marker_color=colors, name='Deviation'))
    
    # Add Zones
    osc.add_hline(y=1.5, line=dict(color='#f43f5e', dash='dot', width=1), annotation_text="SELL ZONE", annotation_font_color="#f43f5e")
    osc.add_hline(y=-1.5, line=dict(color='#22d3ee', dash='dot', width=1), annotation_text="BUY ZONE", annotation_font_color="#22d3ee")
    
    osc.update_layout(
        height=250,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=40, r=20, t=30, b=40),
        title=dict(text="Z-Score Deviation", font=dict(family='Inter', size=14, color='#cbd5e1')),
        xaxis=dict(showgrid=False, showticklabels=False), # Clean X axis aligned with main chart visually
        yaxis=dict(gridcolor='rgba(255,255,255,0.05)')
    )
    st.plotly_chart(osc, use_container_width=True, config={'displayModeBar': False})

else:
    st.error("Failed to load Data.")