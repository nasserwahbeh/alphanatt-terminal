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
        
        # Handle columns to avoid duplicates (Close vs Adj Close)
        if 'Adj Close' in df.columns:
            df = df.drop(columns=['Close'], errors='ignore') # Drop Close if Adj Close exists
            df = df.rename(columns={"Adj Close": "close"})
        else:
            df = df.rename(columns={"Close": "close"})
            
        df = df.rename(columns={"Open": "open", "High": "high", "Low": "low"})
        
        # Ensure we don't have duplicate columns if something went wrong
        df = df.loc[:, ~df.columns.duplicated()]
        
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
                <span>Live Model</span>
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
col1, col2, col3, col4 = st.columns([1, 1, 1, 1])

with col1:
    month_names = list(calendar.month_name)[1:]
    current_month_index = datetime.now().month - 1
    selected_month_name = st.selectbox("Select Month", month_names, index=current_month_index)
    selected_month = month_names.index(selected_month_name) + 1

with col2:
    years_back = st.slider("Years to Display", min_value=1, max_value=20, value=10)

with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    normalize = st.toggle("Normalize to 100", value=True)

with col4:
    st.markdown("<br>", unsafe_allow_html=True)
    show_average = st.toggle("Show Average Line", value=True)

# Exclude Years (Full width below)
all_years = sorted(df_raw.index.year.unique().tolist(), reverse=True)
exclude_years = st.multiselect("Exclude Specific Years", all_years, default=[])

# --- LOGIC ---
df_month = df_raw[df_raw.index.month == selected_month].copy()
df_month['Year'] = df_month.index.year
df_month['Day'] = df_month.index.day

# Filter years based on years_back AND exclude_years
current_year = datetime.now().year
available_years = sorted([y for y in df_month['Year'].unique() if y not in exclude_years])

if len(available_years) > years_back:
    years_to_plot = available_years[-years_back:]
else:
    years_to_plot = available_years

seasonal_data = {}
max_days = 0

for year in years_to_plot:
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

# Helper for Gradient Colors (Oldest: Light Blue -> Newest: Dark Blue)
def get_gradient_color(index, total):
    if total <= 1: return "rgb(13, 71, 161)"
    ratio = index / (total - 1)
    
    r1, g1, b1 = 100, 181, 246
    r2, g2, b2 = 13, 71, 161
    
    r = r1 * (1 - ratio) + r2 * ratio
    g = g1 * (1 - ratio) + g2 * ratio
    b = b1 * (1 - ratio) + b2 * ratio
    
    return f"rgba({int(r)},{int(g)},{int(b)}, 0.6)"

# Calculate Average
avg_sums = np.zeros(31) # Max 31 days
avg_counts = np.zeros(31)
years_sorted = sorted(seasonal_data.keys())

# Plot Years
for i, year in enumerate(years_sorted):
    data = seasonal_data[year]
    color = get_gradient_color(i, len(years_sorted))
    
    fig_season.add_trace(go.Scatter(
        y=data,
        x=list(range(1, len(data) + 1)),
        name=str(year),
        mode='lines',
        line=dict(color=color, width=1.5),
        hovertemplate=f"<b>{year}</b>: %{{y:.2f}}<extra></extra>"
    ))
    
    # Add to average
    for d in range(len(data)):
        if d < 31:
            avg_sums[d] += data[d]
            avg_counts[d] += 1
            
    # Year Label (Legend on chart)
    if len(data) > 0:
        fig_season.add_annotation(
            x=len(data),
            y=data[-1],
            text=str(year),
            xanchor="left",
            yanchor="middle",
            showarrow=False,
            font=dict(color=color, size=10)
        )

# Plot Average
if show_average:
    final_avg = []
    for d in range(31):
        if avg_counts[d] > 0:
            final_avg.append(avg_sums[d] / avg_counts[d])
    
    if final_avg:
        avg_color = "#FF019A"
        fig_season.add_trace(go.Scatter(
            y=final_avg,
            x=list(range(1, len(final_avg) + 1)),
            name="AVERAGE",
            mode='lines',
            line=dict(color=avg_color, width=3),
            hovertemplate="<b>AVG</b>: %{y:.2f}<extra></extra>"
        ))
        
        # AVG Label
        fig_season.add_annotation(
            x=len(final_avg),
            y=final_avg[-1],
            text="AVG",
            xanchor="left",
            yanchor="middle",
            showarrow=False,
            font=dict(color=avg_color, size=10, weight="bold")
        )

# Layout Updates
fig_season.update_layout(
    height=600,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    xaxis=dict(
        title="Day of Month", 
        showgrid=False, 
        gridcolor='rgba(255,255,255,0.1)',
        dtick=1,
        range=[0.5, 32]
    ),
    yaxis=dict(
        title="Normalized (Base=100)" if normalize else "Price", 
        showgrid=True, 
        gridcolor='rgba(255,255,255,0.1)',
        zeroline=False
    ),
    hovermode="x unified",
    margin=dict(l=0, r=40, t=30, b=0),
    showlegend=False,
    annotations=list(fig_season.layout.annotations) + [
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

pivot_df = df_monthly.pivot(index='Year', columns='Month', values='Return').sort_index(ascending=True)
avg_row = pivot_df.mean()
median_row = pivot_df.median()

# Combine Data for Single Heatmap
# Convert index to string for consistency
pivot_df.index = pivot_df.index.astype(str)
combined_df = pivot_df.copy()

# Append Average and Median
combined_df.loc['Average'] = avg_row
combined_df.loc['Median'] = median_row

# Layout Data
years_y = combined_df.index.tolist()
months_x = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
z_values = combined_df.values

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
    # Brand Colors: Rose-500 (#f43f5e) -> Slate-900 (#0f172a) -> Cyan-400 (#22d3ee)
    colorscale=[[0, "#f43f5e"], [0.5, "#0f172a"], [1, "#22d3ee"]], 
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