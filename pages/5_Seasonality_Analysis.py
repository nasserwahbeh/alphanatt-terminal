import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import yfinance as yf
import calendar
from datetime import datetime
import sys
import os

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from utils import inject_custom_css
except ImportError:
    def inject_custom_css():
        pass # Fallback

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Seasonality | AlphaNatt",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="collapsed"
)

inject_custom_css()

# --- ROBUST DATA LOADER ---
@st.cache_data(ttl=3600)
def get_btc_data():
    """
    Robust fetcher: Tries yfinance first, handles MultiIndex structure issues,
    falls back to CCXT (Binance) if yfinance fails.
    """
    df = pd.DataFrame()
    
    # --- METHOD 1: YFINANCE ---
    try:
        # Fetch data
        df = yf.download("BTC-USD", period="max", interval="1d", progress=False, auto_adjust=False)
        
        # Fix: Handle MultiIndex Columns (Recent yfinance change)
        if isinstance(df.columns, pd.MultiIndex):
            # If columns are ('Price', 'Ticker') -> Drop Ticker level
            if 'Close' in df.columns.get_level_values(0):
                df.columns = df.columns.get_level_values(0)
            # If columns are ('Ticker', 'Price') -> Drop Ticker level
            elif 'Close' in df.columns.get_level_values(1):
                df.columns = df.columns.get_level_values(1)
        
        # Normalize headers
        df = df.rename(columns={"Close": "close", "Open": "open", "High": "high", "Low": "low", "Adj Close": "close"})
        
    except Exception as e:
        print(f"YFinance failed: {e}")

    # --- METHOD 2: CCXT FALLBACK (If YF returned empty or failed) ---
    if df.empty or 'close' not in df.columns:
        try:
            import ccxt
            exchange = ccxt.binance()
            # Fetch historical data (loop for history)
            all_ohlcv = []
            since = exchange.parse8601('2013-01-01T00:00:00Z')
            limit = 1000
            
            while True:
                ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1d', since=since, limit=limit)
                if not ohlcv: break
                all_ohlcv.extend(ohlcv)
                since = ohlcv[-1][0] + 1
                if len(ohlcv) < limit: break
                
            if all_ohlcv:
                df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                df.set_index('timestamp', inplace=True)
                
        except Exception as e:
            print(f"CCXT Fallback failed: {e}")

    # Final Cleanup
    if not df.empty:
        df.index = pd.to_datetime(df.index).tz_localize(None)
        # Ensure index is sorted
        df = df.sort_index()
        
    return df

# Load Data
try:
    df_raw = get_btc_data()
    if df_raw.empty:
        st.error("❌ Failed to load Bitcoin data. Please check your internet connection or libraries.")
        st.stop()
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.stop()

# --- HEADER (Matches Bitcoin Fair Value Style) ---
current_date = df_raw.index[-1].strftime('%Y-%m-%d')

st.markdown(f"""
<div style="width: 100%;">
    <div class="header-container">
        <h1 class="main-title"><span class="title-gradient">Bitcoin Seasonality</span> Analysis</h1>
        <div class="top-right-info">
            <div class="live-indicator">
                <div class="ping-dot"></div>
                <span>Daily Data</span>
            </div>
            <div class="update-text">Upd: {current_date} UTC</div>
        </div>
    </div>
    <div class="lorem-text">Historical seasonal performance trends and monthly return heatmaps.</div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ==============================================================================
# SECTION 1: SEASONAL PERFORMANCE ANALYZER
# ==============================================================================
st.markdown("### 🗓️ Seasonal Performance Analyzer")

# --- CONTROLS ---
col1, col2, col3 = st.columns([1, 2, 1])

with col1:
    month_names = list(calendar.month_name)[1:]
    current_month_index = datetime.now().month - 1
    selected_month_name = st.selectbox("Select Month", month_names, index=current_month_index)
    selected_month = month_names.index(selected_month_name) + 1

with col2:
    all_years = sorted(df_raw.index.year.unique().tolist(), reverse=True)
    exclude_years = st.multiselect("Exclude Years (Top Chart Only)", all_years, default=[])

with col3:
    st.markdown("<br>", unsafe_allow_html=True) # Align with dropdowns
    normalize = st.toggle("Normalize to 100", value=True)

# --- LOGIC ---
df_month = df_raw[df_raw.index.month == selected_month].copy()
df_month['Year'] = df_month.index.year
df_month['Day'] = df_month.index.day

seasonal_data = {}
max_days = 0
valid_years = [y for y in all_years if y not in exclude_years]

for year in valid_years:
    year_data = df_month[df_month['Year'] == year]['close']
    if len(year_data) > 0:
        values = year_data.values
        if normalize:
            start_price = values[0]
            values = (values / start_price) * 100
        seasonal_data[year] = values
        max_days = max(max_days, len(values))

# --- PLOTTING ---
fig_season = go.Figure()

# Helper for Gradient Colors (Light Blue -> Dark Blue)
def get_color(index, total):
    if total <= 1: return "rgb(34, 211, 238)"
    ratio = index / (total - 1)
    # Interpolate: 100,181,246 (Light) -> 13,71,161 (Dark)
    r = 100 + (13 - 100) * ratio
    g = 181 + (71 - 181) * ratio
    b = 246 + (161 - 246) * ratio
    return f"rgba({r},{g},{b}, 0.6)"

# Calculate Average
avg_curve = np.zeros(max_days)
counts = np.zeros(max_days)
years_sorted = sorted(seasonal_data.keys())

for i, year in enumerate(years_sorted):
    data = seasonal_data[year]
    color = get_color(i, len(years_sorted))
    is_current = (year == datetime.now().year)
    
    fig_season.add_trace(go.Scatter(
        y=data,
        name=str(year),
        mode='lines',
        line=dict(color="#ffffff" if is_current else color, width=3 if is_current else 1.5),
        opacity=1.0 if is_current else 0.5,
        hovertemplate=f"<b>{year}</b>: %{{y:.2f}}<extra></extra>"
    ))
    
    for d in range(len(data)):
        avg_curve[d] += data[d]
        counts[d] += 1

final_avg = [avg_curve[d] / counts[d] for d in range(max_days) if counts[d] > 0]

# Average Line
fig_season.add_trace(go.Scatter(
    y=final_avg,
    name="AVERAGE",
    mode='lines',
    line=dict(color='#FF019A', width=4),
    hovertemplate="<b>AVG</b>: %{y:.2f}<extra></extra>"
))

fig_season.update_layout(
    height=500,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    xaxis=dict(title="Day of Month", showgrid=False, gridcolor='rgba(255,255,255,0.1)'),
    yaxis=dict(title="Normalized (Base=100)" if normalize else "Price", showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
    hovermode="x unified",
    margin=dict(l=0, r=0, t=30, b=0),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)

st.plotly_chart(fig_season, use_container_width=True)

st.markdown("---")

# ==============================================================================
# SECTION 2: MONTHLY RETURNS HEATMAP
# ==============================================================================
st.markdown("### 📊 Monthly Returns Heatmap")

# Logic
df_monthly = df_raw['close'].resample('ME').last().pct_change() * 100
df_monthly = df_monthly.to_frame(name='Return')
df_monthly['Year'] = df_monthly.index.year
df_monthly['Month'] = df_monthly.index.month

pivot_df = df_monthly.pivot(index='Year', columns='Month', values='Return').sort_index(ascending=False)
avg_row = pivot_df.mean()
median_row = pivot_df.median()

# Layout Data
years_y = pivot_df.index.tolist()
months_x = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
z_values = pivot_df.values

# Text formatting
text_template = []
for row in z_values:
    text_template.append([f"{v:+.2f}%" if not np.isnan(v) else "" for v in row])

# Main Heatmap
fig_heat = go.Figure()
fig_heat.add_trace(go.Heatmap(
    z=z_values,
    x=months_x,
    y=years_y,
    text=text_template,
    texttemplate="%{text}",
    textfont={"size": 11},
    colorscale=[[0, "#ff4d4d"], [0.5, "#1e1e1e"], [1, "#22c55e"]], # Red -> Dark -> Green
    zmid=0, zmax=40, zmin=-40,
    xgap=2, ygap=2,
    showscale=False,
    hovertemplate="<b>%{y} %{x}</b><br>Return: %{z:.2f}%<extra></extra>"
))

# Stats (Avg/Median)
stats_z = np.vstack([avg_row.values, median_row.values])
stats_text = [[f"{v:+.2f}%" if not np.isnan(v) else "" for v in r] for r in stats_z]

fig_heat.add_trace(go.Heatmap(
    z=stats_z,
    x=months_x,
    y=["Average", "Median"],
    text=stats_text,
    texttemplate="%{text}",
    textfont={"size": 11},
    colorscale=[[0, "#ff4d4d"], [0.5, "#1e1e1e"], [1, "#22c55e"]],
    zmid=0, zmax=40, zmin=-40,
    xgap=2, ygap=2,
    showscale=False,
    hovertemplate="<b>%{y} %{x}</b><br>Return: %{z:.2f}%<extra></extra>"
))

fig_heat.update_layout(
    height=800,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=0, r=0, t=0, b=0),
    yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(size=14, color="#cbd5e1")),
    xaxis=dict(side="top", showgrid=False, tickfont=dict(size=14, color="#cbd5e1"))
)

st.plotly_chart(fig_heat, use_container_width=True)