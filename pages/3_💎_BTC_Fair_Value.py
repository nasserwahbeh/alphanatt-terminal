import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf # Using this for live price now
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- CONFIG ---
st.set_page_config(
    page_title="Fair Value | AlphaNatt", 
    page_icon="💎", 
    layout="wide", 
    initial_sidebar_state="expanded"
)
inject_custom_css()

# --- CSS ---
st.markdown("""
<style>
    .control-deck { background: rgba(5, 5, 5, 0.9); border-bottom: 1px solid #222; padding: 15px; margin-bottom: 20px; }
    .long-desc { font-family: 'Space Grotesk', sans-serif; font-size: 14px; color: #666; letter-spacing: 1px; text-transform: uppercase; margin-bottom: 5px; line-height: 1.4; }
    .metric-center { display: flex; justify-content: center; align-items: center; height: 100%; font-family: 'Space Grotesk', sans-serif; }
</style>
""", unsafe_allow_html=True)

# --- HYBRID DATA ENGINE ---
@st.cache_data(ttl=3600)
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

    # 2. Fetch LIVE BTC Price from YFinance (This fixes the lag)
    # We fetch a bit more history to ensure overlap
    btc_df = yf.download("BTC-USD", period="10y", interval="1d", progress=False)
    if isinstance(btc_df.columns, pd.MultiIndex): 
        btc_df.columns = btc_df.columns.get_level_values(0)
    
    # Remove timezone to match Google Sheet
    if btc_df.index.tz is not None:
        btc_df.index = btc_df.index.tz_localize(None)

    # 3. Merge
    # We align everything to the BTC Price Index (which is live)
    df = pd.DataFrame(index=btc_df.index)
    df["close"] = btc_df["Close"]
    
    # Map M2 to these dates
    # We reindex M2 to match BTC dates, then forward fill the gaps
    # This means "Today's" row will get "Yesterday's" M2 if it hasn't updated yet.
    df["m2"] = m2_series.reindex(df.index, method='ffill')
    
    # Fill any remaining gaps (weekends/holidays logic)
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
    
    # Optimized Loop
    # We calculate indices once to speed it up
    n = len(df)
    
    for i in range(min_training_samples, n, update_frequency):
        train = df.iloc[:i]
        
        X_poly = poly.fit_transform(train[["log_M2"]].values)
        y_train = train["log_BTC"].values
        
        model = LinearRegression().fit(X_poly, y_train)
        preds = model.predict(X_poly)
        residual_std = (y_train - preds).std()
        
        end = min(i + update_frequency, n)
        
        # Batch predict for speed
        window_m2 = df.iloc[i:end][["log_M2"]].values
        window_poly = poly.transform(window_m2)
        pred_log = model.predict(window_poly)
        
        df.iloc[i:end, df.columns.get_loc("fair_value")] = np.exp(pred_log)
        df.iloc[i:end, df.columns.get_loc("residual_std")] = residual_std
            
    # If the loop finished before the last few days, fill the remainder
    # This ensures the very last "live" candle gets a value
    if np.isnan(df["fair_value"].iloc[-1]):
        last_valid_idx = df["fair_value"].last_valid_index()
        if last_valid_idx:
            # Simply carry forward the last known model params for the final few days
            # (Recalculating regression for 1 day difference is negligible)
            last_std = df.loc[last_valid_idx, "residual_std"]
            # We need to re-run prediction for the tail
            # Grab the last trained model implicitly or just ffill for visual stability
            # For visual stability on daily timeframe, ffill is acceptable for <7 days
            df["fair_value"] = df["fair_value"].ffill()
            df["residual_std"] = df["residual_std"].ffill()

    df["fair_log"] = np.log(df["fair_value"])
    df["upper_1"] = np.exp(df["fair_log"] + df["residual_std"])
    df["lower_1"] = np.exp(df["fair_log"] - df["residual_std"])
    df["upper_2"] = np.exp(df["fair_log"] + 2 * df["residual_std"])
    df["lower_2"] = np.exp(df["fair_log"] - 2 * df["residual_std"])
    df["z_score"] = (df["log_BTC"] - df["fair_log"]) / df["residual_std"]
    
    return df[df["fair_value"].notna()]

# --- UI HEADER ---
# Get live date
raw_df = get_hybrid_data()
last_date = raw_df.index[-1].strftime('%Y-%m-%d') if not raw_df.empty else "Loading..."

st.markdown(f"""
<div class="header-container">
    <div style="max-width: 80%;">
        <div class="long-desc">Machine Learning Fair Value Analysis Via M2 Money Supply Polynomial Regression</div>
        <div class="main-title grad-palette-text" style="font-size: 64px;">ML Bitcoin Fair Value Model</div>
    </div>
    <div style="text-align:right;">
        <div class="live-pill"><div class="live-dot"></div> LIVE MODEL</div>
        <div style="font-family:'Space Grotesk'; font-size:10px; color:#444; margin-top:5px;">UPDATED: {last_date}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- EXECUTION ---
if not raw_df.empty:
    df = run_regression_model(raw_df)
    
    with st.container():
        c1, c2 = st.columns([3, 1])
        with c1: years = st.slider("ZOOM (YEARS)", 1, 8, 5)
        with c2: pass
            
    df_zoom = df.last(f"{years}Y")
    latest = df.iloc[-1]
    
    z = latest['z_score']
    if z > 1.5: sig_text, sig_class = "OVERVALUED", "sig-cash"
    elif z < -1.5: sig_text, sig_class = "UNDERVALUED", "sig-active"
    else: sig_text, sig_class = "FAIR VALUE", "text-silver"

    # --- METRICS ---
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card"><div class="metric-label">Bitcoin Price</div><div class="metric-value grad-cyan-text">${latest['close']:,.0f}</div><div class="metric-sub">Current Market</div></div>
        <div class="metric-card"><div class="metric-label">Fair Value (M2)</div><div class="metric-value text-silver">${latest['fair_value']:,.0f}</div><div class="metric-sub">Implied Value</div></div>
        <div class="metric-card"><div class="metric-label">Z-Score</div><div class="metric-value text-silver">{z:.2f}σ</div><div class="metric-sub">Deviation</div></div>
        <div class="metric-card"><div class="metric-label">+2 Sigma Top</div><div class="metric-value grad-pink-text">${latest['upper_2']:,.0f}</div><div class="metric-sub">Cycle Peak</div></div>
        <div class="metric-card"><div class="metric-label">Valuation</div><div class="metric-center {sig_class}" style="font-size:32px; padding-top: 10px;">{sig_text}</div></div>
    </div>
    """, unsafe_allow_html=True)

    # --- CHART 1 ---
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['upper_2'], line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['lower_2'], fill='tonexty', fillcolor='rgba(50, 0, 80, 0.5)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['upper_1'], line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['lower_1'], fill='tonexty', fillcolor='rgba(0, 100, 255, 0.2)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['fair_value'], name='Fair Value', line=dict(color='#FFFFFF', width=2, dash='dash')))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['close'], name='BTC Price', line=dict(color='#00F0FF', width=2.5)))

    fig.update_layout(
        height=600, template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        xaxis=dict(showgrid=False, color='#555', tickfont=dict(family='Space Grotesk')),
        yaxis=dict(type='log', gridcolor='#1a1a1a', side='right', tickfont=dict(family='Space Grotesk'), tickvals=[10000, 100000, 1000000], ticktext=["10k", "100k", "1M"])
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- CHART 2 ---
    st.markdown('<div style="margin-top:40px; border-top:1px solid #222; padding-top:20px;"></div>', unsafe_allow_html=True)
    z_vals = df_zoom['z_score'].values
    colors = np.where(z_vals > 1.5, '#FF0080', np.where(z_vals < -1.5, '#00F0FF', '#444'))
    
    osc = go.Figure()
    osc.add_trace(go.Bar(x=df_zoom.index, y=df_zoom['z_score'], marker_color=colors, name='Deviation'))
    osc.add_hline(y=1.5, line=dict(color='#FF0080', dash='dot'), annotation_text="SELL ZONE")
    osc.add_hline(y=-1.5, line=dict(color='#00F0FF', dash='dot'), annotation_text="BUY ZONE")
    
    osc.update_layout(
        height=300, template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40), title=dict(text="Z-SCORE DEVIATION", font=dict(family='Space Grotesk', size=14)),
        xaxis=dict(showgrid=False, color='#555'), yaxis=dict(gridcolor='#1a1a1a', side='right')
    )
    st.plotly_chart(osc, use_container_width=True)

else:
    st.error("Failed to load Data.")