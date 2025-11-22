import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import inject_custom_css

# --- CONFIG ---
st.set_page_config(
    page_title="Gold Model | AlphaNatt", 
    page_icon="🏆", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

inject_custom_css()

# --- CSS OVERRIDES ---
st.markdown("""
<style>
    .control-deck { background: rgba(5, 5, 5, 0.9); border-bottom: 1px solid #222; padding: 15px; margin-bottom: 20px; }
    .long-desc { font-family: 'Space Grotesk', sans-serif; font-size: 14px; color: #666; letter-spacing: 1px; text-transform: uppercase; margin-bottom: 5px; line-height: 1.4; }
    
    /* Consistent Metric Card Layout */
    .val-card-content {
        display: flex; 
        flex-direction: column; 
        justify-content: flex-start; 
        height: 100%;
    }
    .val-value {
        font-family: 'Space Grotesk', sans-serif; 
        font-size: 32px; 
        font-weight: 500; 
        letter-spacing: -1px; 
        line-height: 1.2;
        margin-top: 5px;
    }
</style>
""", unsafe_allow_html=True)

# --- DATA ENGINE ---
@st.cache_data(ttl=3600)
def get_data():
    # Fetch BTC and Gold (GC=F)
    tickers = "BTC-USD GC=F"
    df = yf.download(tickers, period="10y", interval="1d", progress=False)
    
    # Handle MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        try:
            df = df['Close']
        except KeyError:
            df = df['Adj Close']
    
    # Ensure timezone naive
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
        
    df = df.dropna()
    df = df.rename(columns={"BTC-USD": "BTC", "GC=F": "GOLD"})
    return df

@st.cache_data(ttl=3600)
def run_regression_model(df, lead_days=60, window=1000):
    # Prepare Lagged Gold (Predictor)
    # We want to predict BTC(t) using GOLD(t-lead)
    df = df.copy() # Avoid modifying original cached df
    df['GOLD_LAG'] = df['GOLD'].shift(lead_days)
    
    # We need a valid dataset for regression (dropping NaNs from shift)
    # But we want to keep the original index for plotting
    
    # Vectorized Rolling Regression
    # y = BTC, x = GOLD_LAG
    
    # Calculate rolling statistics
    # We use the aligned data where both BTC and GOLD_LAG exist
    valid_df = df.dropna(subset=['BTC', 'GOLD_LAG']).copy()
    
    rolling_cov = valid_df['GOLD_LAG'].rolling(window=window).cov(valid_df['BTC'])
    rolling_var = valid_df['GOLD_LAG'].rolling(window=window).var()
    rolling_mean_x = valid_df['GOLD_LAG'].rolling(window=window).mean()
    rolling_mean_y = valid_df['BTC'].rolling(window=window).mean()
    
    # Coefficients
    beta = rolling_cov / rolling_var
    alpha = rolling_mean_y - beta * rolling_mean_x
    
    valid_df['beta'] = beta
    valid_df['alpha'] = alpha
    
    # Calculate Fair Value (In-Sample)
    # FairValue(t) = alpha(t) + beta(t) * GOLD_LAG(t)
    valid_df['fair_value'] = alpha + beta * valid_df['GOLD_LAG']
    
    # Calculate Standard Error
    # R2 = Corr^2
    rolling_corr = valid_df['GOLD_LAG'].rolling(window=window).corr(valid_df['BTC'])
    r2 = rolling_corr ** 2
    valid_df['r2'] = r2
    
    # MSE = (1 - R2) * Var(y)
    rolling_var_y = valid_df['BTC'].rolling(window=window).var()
    mse = (1 - r2) * rolling_var_y
    valid_df['std_error'] = np.sqrt(mse * (window-1) / (window-2))
    
    # Merge back to original df
    # We use a left join to keep all original rows, but populate regression data where available
    df = df.join(valid_df[['fair_value', 'std_error', 'r2', 'beta', 'alpha']], rsuffix='_reg')
    
    # --- PROJECTION (FUTURE) ---
    # We can project fair value for the next 'lead_days' because we have Gold data
    # For t > Today, FairValue(t) = alpha(Today) + beta(Today) * GOLD(t-lead)
    # Since t-lead is <= Today, GOLD(t-lead) is known!
    
    if not valid_df.empty:
        last_params = valid_df.iloc[-1]
        last_alpha = last_params['alpha']
        last_beta = last_params['beta']
        last_std = last_params['std_error']
        
        # Create future dates
        last_date = df.index[-1]
        future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=lead_days)
        
        # Get the Gold prices that correspond to these future dates (i.e., Gold from lead_days ago to today)
        # For Future(t+1), we need GOLD(t+1 - lead).
        # If we are at T (today), T+1 - lead = T - (lead-1).
        # Basically we need the last 'lead_days' of Gold prices.
        recent_gold = df['GOLD'].iloc[-lead_days:]
        
        future_fair = last_alpha + last_beta * recent_gold.values
        
        # Create extension dataframe
        future_df = pd.DataFrame(index=future_dates)
        future_df['fair_value'] = future_fair
        future_df['std_error'] = last_std
        future_df['upper_1'] = future_df['fair_value'] + last_std
        future_df['lower_1'] = future_df['fair_value'] - last_std
        future_df['upper_2'] = future_df['fair_value'] + 2 * last_std
        future_df['lower_2'] = future_df['fair_value'] - 2 * last_std
        future_df['is_projection'] = True
        
        # Add bands to historical df
        df['upper_1'] = df['fair_value'] + df['std_error']
        df['lower_1'] = df['fair_value'] - df['std_error']
        df['upper_2'] = df['fair_value'] + 2 * df['std_error']
        df['lower_2'] = df['fair_value'] - 2 * df['std_error']
        df['is_projection'] = False
        
        # Calculate Z-Score for historical
        df['z_score'] = (df['BTC'] - df['fair_value']) / df['std_error']
        
        # Combine
        full_df = pd.concat([df, future_df])
        return full_df
    else:
        return df

# --- UI HEADER ---
with st.sidebar:
    st.header("Model Parameters")
    lead_days = st.slider("Lead Days", 30, 120, 60)
    reg_len = st.slider("Regression Length", 100, 2000, 1000)

raw_df = get_data()
last_date = raw_df.index[-1].strftime('%Y-%m-%d') if not raw_df.empty else "Loading..."

st.markdown(f"""
<div class="header-container">
    <div style="max-width: 80%;">
        <div class="long-desc">Leading Indicator Analysis Via Gold/BTC Cointegration</div>
        <div class="main-title grad-palette-text" style="font-size: 64px;">Gold-BTC Fair Value</div>
    </div>
    <div style="text-align:right;">
        <div class="live-pill"><div class="live-dot"></div> LIVE MODEL</div>
        <div style="font-family:'Space Grotesk'; font-size:10px; color:#444; margin-top:5px;">UPDATED: {last_date}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- EXECUTION ---
if not raw_df.empty:
    df = run_regression_model(raw_df, lead_days, reg_len)
    
    # Zoom Control
    with st.container():
        c1, c2 = st.columns([3, 1])
        with c1: years = st.slider("ZOOM (YEARS)", 1, 10, 3)
        with c2: pass
    
    # Filter for Zoom (keep projection)
    # We want the last N years of HISTORY + the PROJECTION
    cutoff_date = df.index[-1] - pd.DateOffset(years=years)
    # But df includes projection, so we should filter based on 'today'
    today = pd.Timestamp(last_date)
    cutoff_date = today - pd.DateOffset(years=years)
    
    df_zoom = df[df.index >= cutoff_date]
    
    # Latest Historical Data (Today)
    latest_hist = df[df['is_projection'] == False].iloc[-1]
    current_btc = latest_hist['BTC']
    current_fair = latest_hist['fair_value']
    z_score = latest_hist['z_score']
    r2 = latest_hist['r2']
    
    # Projection Data (End of projection)
    latest_proj = df.iloc[-1]
    proj_price = latest_proj['fair_value']
    proj_date = df.index[-1].strftime('%Y-%m-%d')
    
    # Signal
    if z_score > 1.5: sig_text, sig_class = "OVERVALUED", "sig-cash"
    elif z_score < -1.5: sig_text, sig_class = "UNDERVALUED", "sig-active"
    else: sig_text, sig_class = "FAIR VALUE", "text-silver"

    # --- METRICS ---
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-card"><div class="metric-label">Bitcoin Price</div><div class="metric-value grad-cyan-text">${current_btc:,.0f}</div><div class="metric-sub">Current Market</div></div>
        <div class="metric-card"><div class="metric-label">Fair Value</div><div class="metric-value text-silver">${current_fair:,.0f}</div><div class="metric-sub">Based on Gold ({lead_days}d lag)</div></div>
        <div class="metric-card"><div class="metric-label">Projected ({lead_days}d)</div><div class="metric-value grad-pink-text">${proj_price:,.0f}</div><div class="metric-sub">Target: {proj_date}</div></div>
        <div class="metric-card"><div class="metric-label">R² Score</div><div class="metric-value text-silver">{r2:.3f}</div><div class="metric-sub">Correlation Strength</div></div>
        <div class="metric-card">
             <div class="val-card-content">
                 <div class="metric-label">Valuation</div>
                 <div class="val-value {sig_class}">{sig_text}</div>
                 <div class="metric-sub">Z-Score: {z_score:.2f}σ</div>
             </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- CHART 1 ---
    fig = go.Figure()
    
    # Bands
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['upper_2'], line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['lower_2'], fill='tonexty', fillcolor='rgba(50, 0, 80, 0.5)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['upper_1'], line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['lower_1'], fill='tonexty', fillcolor='rgba(0, 100, 255, 0.2)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    
    # Fair Value (Split into Hist and Proj for styling)
    hist_data = df_zoom[df_zoom['is_projection'] == False]
    proj_data = df_zoom[df_zoom['is_projection'] == True]
    
    fig.add_trace(go.Scatter(x=hist_data.index, y=hist_data['fair_value'], name='Fair Value', line=dict(color='#FFFFFF', width=2)))
    fig.add_trace(go.Scatter(x=proj_data.index, y=proj_data['fair_value'], name='Projection', line=dict(color='#FF0080', width=2, dash='dot')))
    
    # BTC Price
    fig.add_trace(go.Scatter(x=hist_data.index, y=hist_data['BTC'], name='BTC Price', line=dict(color='#00F0FF', width=2.5)))

    fig.update_layout(
        height=600, template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=60, t=20, b=40),
        xaxis=dict(showgrid=False, color='#555', tickfont=dict(family='Space Grotesk')),
        yaxis=dict(type='log', gridcolor='#1a1a1a', side='right', tickfont=dict(family='Space Grotesk'), tickvals=[10000, 50000, 100000, 200000], ticktext=["10k", "50k", "100k", "200k"])
    )
    
    # Add vertical line for today
    fig.add_vline(x=last_date, line_width=1, line_dash="dash", line_color="#555")
    fig.add_annotation(x=last_date, y=np.log10(current_btc), text="TODAY", showarrow=False, yref="paper", y=0.05, xanchor="right", font=dict(color="#888", size=10))

    st.plotly_chart(fig, use_container_width=True)

    # --- CHART 2 (Z-Score) ---
    st.markdown('<div style="margin-top:40px; border-top:1px solid #222; padding-top:20px;"></div>', unsafe_allow_html=True)
    
    # Only historical Z-scores
    z_data = hist_data.dropna(subset=['z_score'])
    z_vals = z_data['z_score'].values
    colors = np.where(z_vals > 1.5, '#FF0080', np.where(z_vals < -1.5, '#00F0FF', '#444'))
    
    osc = go.Figure()
    osc.add_trace(go.Bar(x=z_data.index, y=z_data['z_score'], marker_color=colors, name='Deviation'))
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
