import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
import sys
import os
import time

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css, get_app_icon

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="BTC Fair Value | AlphaNatt", 
    page_icon=get_app_icon(), 
    layout="wide", 
    initial_sidebar_state="collapsed"
)

# --- AUTO-REFRESH SETTINGS ---
with st.sidebar:
    st.header("⚙️ Settings")
    auto_refresh = st.toggle("🔴 Live Updates", value=True, help="Automatically refresh data")
    refresh_rate = st.slider("Poll Interval (s)", 1, 300, 60)
    if st.button("🔄 Force Refresh"):
        st.cache_data.clear()
        st.rerun()

# --- INJECT THEME ---
inject_custom_css()

# --- PAGE-SPECIFIC CSS ---
st.markdown("""
<style>
    /* Ensure pill container takes full width for this specific layout if needed */
    .pill-container {
        width: 100%;
    }
</style>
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
        annotations=[
            dict(
                text="AlphaNatt",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=90, color='rgba(255, 255, 255, 0.06)', family="Inter, sans-serif"),
                textangle=0
            )
        ]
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

# --- AUTO-REFRESH LOOP (Bottom of script) ---
if auto_refresh:
    time.sleep(refresh_rate)
    st.rerun()