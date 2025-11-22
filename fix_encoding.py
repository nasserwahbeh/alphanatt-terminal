import os

file_path = r"c:\Users\nasse\OneDrive\Desktop\EMRS_Dashboard\pages\5_🏆_Gold_BTC_Fair_Value.py"

content = r'''import streamlit as st
# Encoding fix
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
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
def get_data(lead_days=60, regression_length=1000):
    # 1. Fetch Data
    # GC=F is Gold Futures, closest to TVC:GOLD
    tickers = "BTC-USD GC=F"
    df = yf.download(tickers, period="10y", interval="1d", progress=False)
    
    # Handle MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        # Extract Close prices
        try:
            df = df['Close']
        except KeyError:
            df = df['Adj Close']
    
    # Ensure timezone naive
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
        
    df = df.dropna()
    
    # Rename for clarity
    df = df.rename(columns={"BTC-USD": "BTC", "GC=F": "GOLD"})
    
    # 2. Prepare Regression Data
    # Model: BTC(t) = alpha + beta * GOLD(t - lead)
    # We want to predict BTC based on Gold from 'lead_days' ago
    
    # Shift Gold forward by lead_days to align with BTC
    # Or rather: create a lagged gold feature
    # If Gold leads BTC, then Gold(t-lead) predicts BTC(t)
    
    df['GOLD_LAG'] = df['GOLD'].shift(lead_days)
    
    # Drop NaNs created by shift
    df_reg = df.dropna()
    
    # 3. Rolling Regression (Vectorized)
    # y = BTC, x = GOLD_LAG
    # beta = Cov(x, y) / Var(x)
    # alpha = Mean(y) - beta * Mean(x)
    
    N = regression_length
    
    # Calculate rolling statistics
    rolling_cov = df_reg['GOLD_LAG'].rolling(window=N).cov(df_reg['BTC'])
    rolling_var = df_reg['GOLD_LAG'].rolling(window=N).var()
    rolling_mean_x = df_reg['GOLD_LAG'].rolling(window=N).mean()
    rolling_mean_y = df_reg['BTC'].rolling(window=N).mean()
    
    # Calculate coefficients
    df_reg['beta'] = rolling_cov / rolling_var
    df_reg['alpha'] = rolling_mean_y - df_reg['beta'] * rolling_mean_x
    
    # Calculate R-Squared
    # R2 = (Correlation)^2
    rolling_corr = df_reg['GOLD_LAG'].rolling(window=N).corr(df_reg['BTC'])
    df_reg['r2'] = rolling_corr ** 2
    
    # Calculate Standard Error (Approximate for rolling)
    # StdErr = Sqrt(Sum(Residuals^2) / (N-2))
    # Residual = y - (alpha + beta * x)
    # Note: This is the residual of the FIT, not the prediction
    # For rolling, we can calculate the residual of the center or end point?
    # The Pine Script calculates the sum of squared residuals over the window for EACH bar
    
    # Vectorized approach for StdErr:
    # MSE = (1 - R2) * Var(y)
    # StdErr ~= Sqrt(MSE * (N-1)/(N-2))
    rolling_var_y = df_reg['BTC'].rolling(window=N).var()
    mse = (1 - df_reg['r2']) * rolling_var_y
    df_reg['std_error'] = np.sqrt(mse * (N-1) / (N-2))
    
    # 4. Calculate Projections
    # The projection for time 't' is based on the regression at time 't' applied to current Gold
    # Wait, the Pine Script says:
    # "Future projection - based on TODAY's gold price, where BTC should be in leadDays"
    # projectedBTC = alpha + beta * goldPrice
    # Here 'goldPrice' is the CURRENT gold price (at time t)
    # 'alpha' and 'beta' are the coefficients derived from the regression of BTC vs Lagged Gold
    
    # So at any time t, we have a model trained on (BTC[t-N:t], Gold[t-N-lead:t-lead])
    # And we use it to predict BTC[t+lead] using Gold[t]
    
    # Let's align the projection to the date it PREDICTS
    # Projection(t) predicts BTC(t+lead)
    # We want to plot it at t+lead?
    # Pine Script: plot(..., offset = leadDays)
    # Yes, it plots into the future.
    
    # In the dataframe, let's calculate the "Fair Value" for the *current* BTC candle first
    # This would be based on Gold(t-lead) and the coefficients at t (or t-lead?)
    # Actually, the Pine Script calculates regression at bar_index.
    # And plots `alpha + beta * goldPrice` with offset `leadDays`.
    # So at bar `t`, it calculates coefficients, takes `Gold(t)`, computes `Proj(t)`, and plots it at `t + lead`.
    # This means `Proj(t)` is a prediction for `BTC(t + lead)`.
    
    # For the chart, we want to show:
    # 1. The "Fair Value" line that tracks BTC (which is the in-sample fit? or the out-of-sample prediction?)
    # The Pine Script plots `projectedBTC` offset by leadDays.
    # So for historical comparison, we want to see what the model predicted for *today* `leadDays` ago.
    # Prediction made at `t-lead` for `t` was: `alpha(t-lead) + beta(t-lead) * Gold(t-lead)`
    
    # Let's calculate the "Current Fair Value" (what BTC 'should' be today based on past Gold)
    # This is `alpha + beta * GOLD_LAG` using the CURRENT coefficients?
    # No, strictly speaking, the prediction for today was made `leadDays` ago.
    # But usually these models show the "Fair Value" as `alpha(t) + beta(t) * GOLD_LAG(t)`?
    # Let's stick to the Pine Script logic:
    # It plots `alpha + beta * goldPrice` into the future.
    # So if we look at the chart at time `t`, the line at `t` comes from the calculation at `t - lead`.
    # So `Value(t) = alpha(t-lead) + beta(t-lead) * Gold(t-lead)`.
    
    # However, for simplicity and stability, often we just use the *current* coefficients applied to the lagged gold
    # to see the "fitted" value.
    # Let's calculate `fitted_value = alpha + beta * GOLD_LAG`.
    # This represents the regression's "explanation" of the current price.
    
    df_reg['fair_value'] = df_reg['alpha'] + df_reg['beta'] * df_reg['GOLD_LAG']
    
    # 5. Future Projection (Live)
    # We need the latest coefficients and the latest Gold prices to project forward
    last_row = df_reg.iloc[-1]
    last_alpha = last_row['alpha']
    last_beta = last_row['beta']
    last_std = last_row['std_error']
    
    # Get the last 'lead_days' of Gold prices (which haven't been used as 'GOLD_LAG' yet for known BTC)
    # These are the Gold prices that predict FUTURE BTC
    future_gold = df['GOLD'].iloc[-lead_days:]
    
    # Create future dates
    last_date = df_reg.index[-1]
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=lead_days)
    
    # Calculate future projections
    future_proj = last_alpha + last_beta * future_gold.values
    
    # Create a DataFrame for projections
    df_proj = pd.DataFrame(index=future_dates)
    df_proj['fair_value'] = future_proj
    df_proj['std_error'] = last_std
    
    # Combine for plotting
    # We'll separate historical and projection in the UI
    
    return df_reg, df_proj

# --- UI HEADER ---
# Inputs
with st.sidebar:
    st.header("Model Parameters")
    lead_days = st.slider("Lead Days", 30, 120, 60)
    reg_len = st.slider("Regression Length", 100, 2000, 1000)

df_reg, df_proj = get_data(lead_days, reg_len)

if not df_reg.empty:
    last_date = df_reg.index[-1].strftime('%Y-%m-%d')
    
    # Latest Metrics
    latest = df_reg.iloc[-1]
    current_btc = latest['BTC']
    current_fair = latest['fair_value']
    r2 = latest['r2']
    
    # Projection Metrics (End of projection)
    proj_price = df_proj['fair_value'].iloc[-1]
    proj_date = df_proj.index[-1].strftime('%Y-%m-%d')
    
    # Z-Score (Deviation of current price from fair value)
    # z = (Price - Fair) / StdDev
    z_score = (current_btc - current_fair) / latest['std_error']
    
    if z_score > 1.5: sig_text, sig_class = "OVERVALUED", "sig-cash"
    elif z_score < -1.5: sig_text, sig_class = "UNDERVALUED", "sig-active"
    else: sig_text, sig_class = "FAIR VALUE", "text-silver"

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

    # --- CHART ---
    # Combine historical and projection for plotting
    # We want a continuous line?
    # Historical fair value ends at today. Projection starts tomorrow.
    
    fig = go.Figure()
    
    # 1. Historical Fair Value Bands
    # Calculate bands for the whole history
    df_reg['upper_1'] = df_reg['fair_value'] + df_reg['std_error']
    df_reg['lower_1'] = df_reg['fair_value'] - df_reg['std_error']
    df_reg['upper_2'] = df_reg['fair_value'] + 2 * df_reg['std_error']
    df_reg['lower_2'] = df_reg['fair_value'] - 2 * df_reg['std_error']
    
    # 2. Projection Bands
    df_proj['upper_1'] = df_proj['fair_value'] + df_proj['std_error']
    df_proj['lower_1'] = df_proj['fair_value'] - df_proj['std_error']
    df_proj['upper_2'] = df_proj['fair_value'] + 2 * df_proj['std_error']
    df_proj['lower_2'] = df_proj['fair_value'] - 2 * df_proj['std_error']
    
    # Combine for seamless plotting
    # We'll plot historical first, then projection
    
    # Zoom control
    with st.container():
        c1, c2 = st.columns([3, 1])
        with c1: years = st.slider("ZOOM (YEARS)", 1, 10, 3)
        with c2: pass
        
    df_zoom = df_reg.last(f"{years}Y")
    
    # Plot Bands (Historical + Projection)
    # We can concat them for the plot
    full_dates = pd.concat([pd.Series(df_zoom.index), pd.Series(df_proj.index)])
    full_upper2 = pd.concat([df_zoom['upper_2'], df_proj['upper_2']])
    full_lower2 = pd.concat([df_zoom['lower_2'], df_proj['lower_2']])
    full_upper1 = pd.concat([df_zoom['upper_1'], df_proj['upper_1']])
    full_lower1 = pd.concat([df_zoom['lower_1'], df_proj['lower_1']])
    full_fair = pd.concat([df_zoom['fair_value'], df_proj['fair_value']])
    
    # Bands
    fig.add_trace(go.Scatter(x=full_dates, y=full_upper2, line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=full_dates, y=full_lower2, fill='tonexty', fillcolor='rgba(50, 0, 80, 0.3)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    
    fig.add_trace(go.Scatter(x=full_dates, y=full_upper1, line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=full_dates, y=full_lower1, fill='tonexty', fillcolor='rgba(0, 100, 255, 0.1)', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    
    # Fair Value Line (Dashed for projection?)
    # Let's plot historical solid, projection dashed
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['fair_value'], name='Fair Value', line=dict(color='#FFFFFF', width=2)))
    fig.add_trace(go.Scatter(x=df_proj.index, y=df_proj['fair_value'], name='Projection', line=dict(color='#FF0080', width=2, dash='dot')))
    
    # BTC Price
    fig.add_trace(go.Scatter(x=df_zoom.index, y=df_zoom['BTC'], name='BTC Price', line=dict(color='#00F0FF', width=2.5)))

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

else:
    st.error("Failed to load data. Please check API connection.")
'''

with open(file_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)

print("File written successfully with UTF-8 encoding.")
