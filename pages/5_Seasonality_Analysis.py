import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import yfinance as yf
import calendar
from datetime import datetime
import sys
import os

# --- PATH SETUP (If needed for your utils) ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from utils import inject_custom_css
except ImportError:
    # Fallback if utils not found
    def inject_custom_css():
        st.markdown("""
        <style>
            .stApp { background-color: #0e1117; }
            .main-title { font-size: 3rem; font-weight: 700; margin-bottom: 0px; }
            .title-gradient {
                background: -webkit-linear-gradient(45deg, #22d3ee, #a855f7);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            .metric-card {
                background: rgba(255, 255, 255, 0.03);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                padding: 15px;
            }
        </style>
        """, unsafe_allow_html=True)

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Seasonality | AlphaNatt",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="collapsed"
)

inject_custom_css()

# --- DATA LOADING ---
@st.cache_data(ttl=3600)
def get_btc_data():
    """Fetch BTC-USD data from yfinance"""
    df = yf.download("BTC-USD", period="max", interval="1d", progress=False)
    # Handle MultiIndex if yfinance returns it
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # Ensure standard column names
    df = df.rename(columns={"Close": "close", "Open": "open", "High": "high", "Low": "low"})
    df.index = pd.to_datetime(df.index).tz_localize(None)
    return df

try:
    df_raw = get_btc_data()
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

# --- HEADER ---
st.markdown("""
    <h1 class="main-title"><span class="title-gradient">Bitcoin Seasonality</span> Analysis</h1>
    <p style='color: #64748b; margin-bottom: 30px;'>Historical seasonal performance trends and monthly return heatmaps.</p>
""", unsafe_allow_html=True)

# ==============================================================================
# SECTION 1: SEASONAL PERFORMANCE ANALYZER (Pine Script Port)
# ==============================================================================
st.markdown("### 🗓️ Seasonal Performance Analyzer")

# --- CONTROLS ---
col1, col2, col3 = st.columns([1, 2, 1])

with col1:
    # Month Selector
    month_names = list(calendar.month_name)[1:] # ['January', 'February', ...]
    current_month_index = datetime.now().month - 1
    selected_month_name = st.selectbox("Select Month", month_names, index=current_month_index)
    selected_month = month_names.index(selected_month_name) + 1

with col2:
    # Exclude Years Selector
    all_years = sorted(df_raw.index.year.unique().tolist(), reverse=True)
    exclude_years = st.multiselect("Exclude Years (Top Chart Only)", all_years, default=[])

with col3:
    normalize = st.toggle("Normalize to 100", value=True)

# --- LOGIC ---
# Filter for the specific month
df_month = df_raw[df_raw.index.month == selected_month].copy()
df_month['Year'] = df_month.index.year
df_month['Day'] = df_month.index.day

# Create a pivot-like structure: Index=Day, Columns=Year
seasonal_data = {}
max_days = 0

valid_years = [y for y in all_years if y not in exclude_years]

for year in valid_years:
    year_data = df_month[df_month['Year'] == year]['close']
    
    if len(year_data) > 0:
        values = year_data.values
        # Normalize logic: (Price / StartPrice) * 100
        if normalize:
            start_price = values[0]
            values = (values / start_price) * 100
            
        seasonal_data[year] = values
        max_days = max(max_days, len(values))

# --- PLOTTING ---
fig_season = go.Figure()

# Generate Gradient Colors (Oldest=Light Blue, Newest=Dark Blue)
# We will use a Plotly colorscale to sample colors
def get_color(index, total):
    # Gradient from Cyan (#22d3ee) to Purple (#a855f7) or distinct blues
    # Let's match the request: Oldest (Light) -> Newest (Dark)
    # Using a spectral or cool scale
    if total <= 1: return "rgb(34, 211, 238)"
    ratio = index / (total - 1)
    
    # Interpolate between two RGBs
    # Color 1 (Oldest): Light Blue (100, 181, 246) -> rgb(100, 181, 246)
    # Color 2 (Newest): Dark Blue (13, 71, 161) -> rgb(13, 71, 161)
    r = 100 + (13 - 100) * ratio
    g = 181 + (71 - 181) * ratio
    b = 246 + (161 - 246) * ratio
    return f"rgba({r},{g},{b}, 0.6)" # 0.6 opacity

# Calculate Average
avg_curve = np.zeros(max_days)
counts = np.zeros(max_days)

years_sorted = sorted(seasonal_data.keys()) # Oldest first for gradient

for i, year in enumerate(years_sorted):
    data = seasonal_data[year]
    
    # Add to plot
    color = get_color(i, len(years_sorted))
    
    # Highlight current year
    is_current = (year == datetime.now().year)
    width = 3 if is_current else 1.5
    opacity = 1.0 if is_current else 0.5
    line_color = "#ffffff" if is_current else color
    name = f"Current ({year})" if is_current else str(year)
    
    fig_season.add_trace(go.Scatter(
        y=data,
        name=name,
        mode='lines',
        line=dict(color=line_color, width=width),
        opacity=opacity,
        hovertemplate=f"<b>{year}</b>: %{{y:.2f}}<extra></extra>"
    ))
    
    # Add to Average Calculation
    for d in range(len(data)):
        avg_curve[d] += data[d]
        counts[d] += 1

# Finalize Average Curve
final_avg = []
for d in range(max_days):
    if counts[d] > 0:
        final_avg.append(avg_curve[d] / counts[d])

# Plot Average
fig_season.add_trace(go.Scatter(
    y=final_avg,
    name="AVERAGE",
    mode='lines',
    line=dict(color='#FF019A', width=4), # Pink avg line from script
    hovertemplate="<b>AVG</b>: %{y:.2f}<extra></extra>"
))

fig_season.update_layout(
    height=500,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    xaxis=dict(
        title="Day of Month", 
        showgrid=False,
        gridcolor='rgba(255,255,255,0.1)',
        zeroline=False
    ),
    yaxis=dict(
        title="Normalized Performance (Base=100)" if normalize else "Price",
        showgrid=True,
        gridcolor='rgba(255,255,255,0.1)',
        zeroline=False
    ),
    hovermode="x unified",
    margin=dict(l=0, r=0, t=30, b=0),
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="right",
        x=1
    )
)

st.plotly_chart(fig_season, use_container_width=True)


st.markdown("---")
# ==============================================================================
# SECTION 2: MONTHLY RETURNS HEATMAP (Coinglass Style)
# ==============================================================================
st.markdown("### 📊 Monthly Returns Heatmap")

# 1. Calculate Monthly Returns
df_monthly = df_raw['close'].resample('ME').last().pct_change() * 100
df_monthly = df_monthly.to_frame(name='Return')
df_monthly['Year'] = df_monthly.index.year
df_monthly['Month'] = df_monthly.index.month

# 2. Pivot Table (Index=Year, Columns=Month)
pivot_df = df_monthly.pivot(index='Year', columns='Month', values='Return')

# 3. Add Missing Years/Months if needed and sort
pivot_df = pivot_df.sort_index(ascending=False) # Newest years on top

# 4. Calculate Average & Median Rows
avg_row = pivot_df.mean()
median_row = pivot_df.median()

# Create visual dataframe for plotting
# We want Years on Y axis, Months on X axis
# To match Coinglass, we put Avg/Median at the bottom

# Prepare X and Y labels
years_y = pivot_df.index.tolist()
months_x = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Prepare Z values (returns)
z_values = pivot_df.values

# Prepare Colorscale (Discrete Red/Green)
# We need to construct a text array for the heatmap values
text_values = np.round(z_values, 2)
text_template = []

for row in text_values:
    row_txt = []
    for val in row:
        if np.isnan(val):
            row_txt.append("")
        else:
            row_txt.append(f"{val:+.2f}%")
    text_template.append(row_txt)

# Custom Colorscale Logic
# Plotly Heatmap works best with continuous, so we'll map values to colors manually
# Or use a diverging scale centered at 0

fig_heat = go.Figure()

# Main Heatmap (Years)
fig_heat.add_trace(go.Heatmap(
    z=z_values,
    x=months_x,
    y=years_y,
    text=text_template,
    texttemplate="%{text}",
    textfont={"size": 11},
    colorscale=[
        [0.0, "rgb(200, 0, 0)"],   # Deep Red
        [0.49, "rgb(255, 100, 100)"], # Light Red
        [0.5, "rgb(30, 30, 30)"],  # Grey (Zero)
        [0.51, "rgb(100, 255, 100)"], # Light Green
        [1.0, "rgb(0, 200, 0)"]    # Deep Green
    ],
    zmid=0,
    zmax=40, # Cap coloring at +/- 40% for visual consistency
    zmin=-40,
    xgap=2,
    ygap=2,
    showscale=False,
    hovertemplate="<b>%{y} %{x}</b><br>Return: %{z:.2f}%<extra></extra>"
))

# --- Add Average & Median Rows as Separate Heatmaps (or just manipulate layout) ---
# To make it look like the screenshot (separate blocks at bottom), 
# we can just append them to the heatmap data, OR allow Plotly to render them.
# The cleanest way in Plotly is to just add them as rows to the matrix with a visual gap.
# But for perfect "Coinglass" styling, let's just make one big matrix.

# Re-build matrix with Avg/Median
combined_index = years_y + ["Average", "Median"]
combined_z = np.vstack([z_values, avg_row.values, median_row.values])

# Re-build text
combined_text = []
for row in combined_z:
    r_txt = []
    for val in row:
        if np.isnan(val): r_txt.append("")
        else: r_txt.append(f"{val:+.2f}%")
    combined_text.append(r_txt)

# Create layout with Gap? 
# We can't easily add a gap row in a single heatmap trace. 
# We will render the main heatmap, then render the stats below it.

# Update Main Heatmap to just be Years
fig_heat.data[0].z = z_values
fig_heat.data[0].y = years_y
fig_heat.data[0].text = text_template

# Add Stats Heatmap
stats_z = np.vstack([avg_row.values, median_row.values])
stats_y = ["Average", "Median"]
stats_text = []
for row in stats_z:
    r_txt = []
    for val in row:
        if np.isnan(val): r_txt.append("")
        else: r_txt.append(f"{val:+.2f}%")
    stats_text.append(r_txt)

fig_heat.add_trace(go.Heatmap(
    z=stats_z,
    x=months_x,
    y=stats_y,
    text=stats_text,
    texttemplate="%{text}",
    textfont={"size": 11},
    colorscale=[
        [0.0, "#ff4d4d"],   # Red
        [0.5, "#1e1e1e"],   # Dark
        [1.0, "#22c55e"]    # Green
    ],
    zmid=0,
    zmax=40,
    zmin=-40,
    xgap=2,
    ygap=2,
    showscale=False,
    hovertemplate="<b>%{y} %{x}</b><br>Return: %{z:.2f}%<extra></extra>",
    # Offset y axis? No, simply plotting them will put them on the same axis
))

# Adjust layout to separate them visually?
# Plotly places categorical Y axis in order of appearance usually.
# We want Years (top) -> Median -> Average (bottom).

fig_heat.update_layout(
    height=800,
    template="plotly_dark",
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=0, r=0, t=0, b=0),
    yaxis=dict(
        autorange="reversed", # Puts 2024 at top, 2013 at bottom.
        showgrid=False,
        tickfont=dict(size=14, color="#cbd5e1")
    ),
    xaxis=dict(
        side="top", # Months at top
        showgrid=False,
        tickfont=dict(size=14, color="#cbd5e1")
    )
)

st.plotly_chart(fig_heat, use_container_width=True)