"""
Indicators & Metrics Dashboard
==============================
Technical and on-chain indicators for crypto analysis

Contains:
1. BTC Seasonal Performance Analyzer
2. Crypto Breadth Indicator (Dynamic Top 50 by Market Cap per day)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import ccxt
from datetime import datetime, timezone, timedelta
import time
import warnings

warnings.filterwarnings("ignore")

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Indicators & Metrics | AlphaNatt",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- CUSTOM CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    .stApp {
        background: linear-gradient(180deg, #0a0e1a 0%, #0f172a 50%, #0a0e1a 100%);
    }
    
    .main-header {
        background: linear-gradient(135deg, rgba(6, 182, 212, 0.1), rgba(168, 85, 247, 0.1));
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 24px;
    }
    
    .indicator-card {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 20px;
    }
    
    .indicator-title {
        font-size: 18px;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 4px;
    }
    
    .indicator-subtitle {
        font-size: 12px;
        color: #64748b;
        margin-bottom: 16px;
    }
    
    .stat-box {
        background: rgba(0, 0, 0, 0.2);
        border-radius: 10px;
        padding: 12px;
        text-align: center;
    }
    
    .stat-label {
        font-size: 11px;
        color: #64748b;
        margin-bottom: 4px;
    }
    
    .stat-value {
        font-size: 20px;
        font-weight: 700;
    }
    
    .breadth-bullish { color: #22d3ee; }
    .breadth-bearish { color: #f43f5e; }
    .breadth-neutral { color: #94a3b8; }
    
    .legend-item {
        display: inline-flex;
        align-items: center;
        margin-right: 16px;
        font-size: 12px;
        color: #94a3b8;
    }
    
    .legend-color {
        width: 12px;
        height: 3px;
        border-radius: 2px;
        margin-right: 6px;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# DATA FETCHING FUNCTIONS (Using CCXT)
# =============================================================================

def get_exchange():
    """Get Binance exchange instance."""
    return ccxt.coinbase({'enableRateLimit': True})
    

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_btc_historical_data(years_back=12):
    """Fetch BTC historical daily data using CCXT."""
    try:
        exchange = get_exchange()
        
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=years_back * 365)
        since_ts = int(start_date.timestamp() * 1000)
        
        all_candles = []
        limit = 1000
        
        while True:
            try:
                candles = exchange.fetch_ohlcv('BTC/USDT', '1d', since=since_ts, limit=limit)
                if not candles:
                    break
                all_candles.extend(candles)
                since_ts = candles[-1][0] + 1
                if len(candles) < limit:
                    break
                time.sleep(exchange.rateLimit / 1000)
            except Exception as e:
                st.warning(f"Error fetching BTC: {e}")
                break
        
        if not all_candles:
            return None
        
        df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize().tz_localize(None)
        df = df[~df.index.duplicated(keep='last')]
        
        return df
        
    except Exception as e:
        st.error(f"Error fetching BTC data: {e}")
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def get_binance_usdt_symbols():
    """Get all available USDT spot trading pairs from Binance via CCXT."""
    try:
        exchange = get_exchange()
        markets = exchange.load_markets()
        
        # Stablecoins to exclude
        stablecoins = {'USDT', 'USDC', 'BUSD', 'DAI', 'TUSD', 'USDP', 'FDUSD', 'USDD', 'GUSD', 'PAX', 'UST'}
        
        usdt_pairs = {}
        for symbol, market in markets.items():
            if (market['quote'] == 'USDT' and 
                market['active'] and 
                market['spot'] and
                market['base'] not in stablecoins):
                base = market['base']
                usdt_pairs[base] = symbol
        
        return usdt_pairs
    except Exception as e:
        st.error(f"Error fetching Binance symbols: {e}")
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_all_crypto_data(days=365):
    """
    Fetch historical data for ALL available USDT pairs on Binance.
    Returns dict of {symbol: DataFrame with close, volume, quote_volume}
    """
    try:
        exchange = get_exchange()
        
        # Get all USDT pairs
        usdt_pairs = get_binance_usdt_symbols()
        
        if not usdt_pairs:
            st.error("Could not fetch USDT pairs from Binance")
            return {}
        
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days + 100)  # Extra buffer for MA
        
        all_data = {}
        
        progress_bar = st.progress(0, text="Fetching crypto data from Binance...")
        total = len(usdt_pairs)
        
        for idx, (name, symbol) in enumerate(usdt_pairs.items()):
            since_ts = int(start_date.timestamp() * 1000)
            all_candles = []
            limit = 1000
            
            try:
                while True:
                    candles = exchange.fetch_ohlcv(symbol, '1d', since=since_ts, limit=limit)
                    if not candles:
                        break
                    all_candles.extend(candles)
                    since_ts = candles[-1][0] + 1
                    if len(candles) < limit:
                        break
                    time.sleep(exchange.rateLimit / 1000)
                
                if all_candles and len(all_candles) > 50:  # Need enough history
                    df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
                    df.set_index('timestamp', inplace=True)
                    df.index = df.index.normalize().tz_localize(None)
                    df = df[~df.index.duplicated(keep='last')]
                    
                    # Calculate quote volume (price * volume) as market cap proxy
                    df['quote_volume'] = df['close'] * df['volume']
                    all_data[name] = df[['close', 'volume', 'quote_volume']]
                    
            except Exception as e:
                # Skip assets that fail (delisted, etc.)
                pass
            
            progress_bar.progress((idx + 1) / total, text=f"Fetching {name}... ({idx+1}/{total})")
            time.sleep(0.02)  # Small delay
        
        progress_bar.empty()
        st.success(f"✅ Loaded {len(all_data)} assets from Binance")
        return all_data
        
    except Exception as e:
        st.error(f"Error fetching crypto data: {e}")
        return {}


# =============================================================================
# SEASONAL PERFORMANCE ANALYZER
# =============================================================================

def create_seasonal_chart(df, selected_month, years_to_show, excluded_years, normalize=True):
    """Create seasonal performance comparison chart."""
    
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    
    # Filter data for selected month
    df_month = df[df.index.month == selected_month].copy()
    df_month['year'] = df_month.index.year
    df_month['day'] = df_month.index.day
    
    # Get available years
    available_years = sorted(df_month['year'].unique())
    
    # Filter to requested years (excluding excluded ones)
    years_to_plot = [y for y in available_years[-years_to_show:] if y not in excluded_years]
    
    if not years_to_plot:
        return None, None
    
    # Create figure
    fig = go.Figure()
    
    # Color gradient from oldest to newest
    n_years = len(years_to_plot)
    colors_gradient = []
    for i in range(n_years):
        ratio = i / max(1, n_years - 1)
        r = int(100 * (1 - ratio) + 6 * ratio)
        g = int(181 * (1 - ratio) + 182 * ratio)
        b = int(246 * (1 - ratio) + 212 * ratio)
        colors_gradient.append(f'rgb({r},{g},{b})')
    
    # Track data for average calculation
    all_normalized = {}
    max_days = 0
    
    for idx, year in enumerate(years_to_plot):
        year_data = df_month[df_month['year'] == year].sort_values('day')
        
        if len(year_data) < 2:
            continue
        
        days = year_data['day'].values
        closes = year_data['close'].values
        
        if normalize:
            normalized = (closes / closes[0]) * 100
        else:
            normalized = closes
        
        all_normalized[year] = {'days': days, 'values': normalized}
        max_days = max(max_days, len(days))
        
        # Add trace for this year
        fig.add_trace(go.Scatter(
            x=days,
            y=normalized,
            mode='lines',
            name=str(year),
            line=dict(color=colors_gradient[idx], width=1.5),
            hovertemplate=f'{year}<br>Day %{{x}}<br>Value: %{{y:.2f}}<extra></extra>'
        ))
    
    # Calculate and plot average (excluding excluded years)
    if len(all_normalized) > 1:
        avg_values = []
        for day in range(1, max_days + 1):
            day_vals = []
            for year, data in all_normalized.items():
                if day <= len(data['values']):
                    day_vals.append(data['values'][day - 1])
            if day_vals:
                avg_values.append(np.mean(day_vals))
        
        fig.add_trace(go.Scatter(
            x=list(range(1, len(avg_values) + 1)),
            y=avg_values,
            mode='lines',
            name='Average',
            line=dict(color='#f43f5e', width=3),
            hovertemplate='Average<br>Day %{x}<br>Value: %{y:.2f}<extra></extra>'
        ))
    
    # Add baseline at 100 if normalized
    if normalize:
        fig.add_hline(y=100, line=dict(color='rgba(255,255,255,0.3)', width=1, dash='dot'))
    
    # Layout
    fig.update_layout(
        title=dict(
            text=f"<b>{month_names[selected_month-1]} Performance</b>",
            font=dict(size=16, color='#f1f5f9'),
            x=0.5, xanchor='center'
        ),
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=450,
        margin=dict(l=60, r=40, t=60, b=60),
        xaxis=dict(
            title="Day of Month",
            showgrid=True,
            gridcolor='rgba(255,255,255,0.05)',
            tickfont=dict(size=10, color='#64748b'),
            dtick=5
        ),
        yaxis=dict(
            title="Normalized Value" if normalize else "Price",
            showgrid=True,
            gridcolor='rgba(255,255,255,0.05)',
            tickfont=dict(size=10, color='#64748b'),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            font=dict(size=10, color='#94a3b8'),
            bgcolor='rgba(0,0,0,0)'
        ),
        hovermode='x unified'
    )
    
    # Calculate stats
    stats = {}
    if all_normalized:
        final_values = {year: data['values'][-1] for year, data in all_normalized.items()}
        stats['best_year'] = max(final_values, key=final_values.get)
        stats['worst_year'] = min(final_values, key=final_values.get)
        stats['best_return'] = final_values[stats['best_year']] - 100
        stats['worst_return'] = final_values[stats['worst_year']] - 100
        stats['avg_return'] = np.mean([v - 100 for v in final_values.values()])
        stats['positive_years'] = sum(1 for v in final_values.values() if v > 100)
        stats['total_years'] = len(final_values)
    
    return fig, stats


# =============================================================================
# CRYPTO BREADTH INDICATOR (DYNAMIC TOP 50 BY MARKET CAP PER DAY)
# =============================================================================

def calculate_dynamic_breadth(crypto_data, ma_length=50, top_n=50, smoothing=1):
    """
    Calculate crypto breadth using dynamic top N by market cap ON EACH DAY.
    
    Critical for avoiding lookahead bias:
    - On day X, we use market cap data from X-1 to determine which assets are top 50
    - We use close prices from X-1 to determine if above/below MA
    - This ensures we only use confirmed, historical data
    
    Market cap proxy = quote_volume (close * volume) averaged over 7 days
    """
    
    if not crypto_data or len(crypto_data) < top_n:
        return None
    
    # Create aligned DataFrames
    close_df = pd.DataFrame({name: data['close'] for name, data in crypto_data.items()})
    quote_vol_df = pd.DataFrame({name: data['quote_volume'] for name, data in crypto_data.items()})
    
    # Forward fill missing data
    close_df = close_df.ffill()
    quote_vol_df = quote_vol_df.ffill().fillna(0)
    
    # Calculate market cap proxy: 7-day rolling average of quote volume
    # This smooths out daily volume spikes
    marketcap_proxy_df = quote_vol_df.rolling(7, min_periods=1).mean()
    
    # Calculate SMA for each asset (NO min_periods - must have full window)
    sma_df = close_df.rolling(ma_length).mean()
    
    # Above MA binary (1 = above, 0 = below)
    above_ma_df = (close_df > sma_df).astype(float)
    above_ma_df[sma_df.isna()] = np.nan  # Mark as NaN where SMA not ready
    
    # Calculate breadth for each day
    dates = close_df.index
    breadth_values = []
    assets_counted = []
    top_assets_per_day = []
    
    for i in range(len(dates)):
        if i < ma_length + 1:  # Need MA + 1 day buffer
            breadth_values.append(np.nan)
            assets_counted.append(0)
            top_assets_per_day.append([])
            continue
        
        # CRITICAL: Use data from X-1 to avoid lookahead bias
        # X-1 is the last CONFIRMED day
        prev_day_idx = i - 1
        
        # Get market cap rankings from X-1
        prev_mcaps = marketcap_proxy_df.iloc[prev_day_idx].dropna()
        prev_mcaps = prev_mcaps[prev_mcaps > 0]  # Remove zero market caps
        
        if len(prev_mcaps) < 10:  # Need at least 10 assets
            breadth_values.append(np.nan)
            assets_counted.append(0)
            top_assets_per_day.append([])
            continue
        
        # Select top N assets by market cap from X-1
        actual_top_n = min(top_n, len(prev_mcaps))
        top_assets = prev_mcaps.nlargest(actual_top_n).index.tolist()
        top_assets_per_day.append(top_assets)
        
        # Calculate breadth using above_ma values from X-1 (confirmed)
        above_count = 0
        valid_count = 0
        
        for asset in top_assets:
            if asset in above_ma_df.columns:
                val = above_ma_df[asset].iloc[prev_day_idx]  # X-1 data
                if not pd.isna(val):
                    above_count += val
                    valid_count += 1
        
        if valid_count > 0:
            breadth = above_count / valid_count
        else:
            breadth = np.nan
        
        breadth_values.append(breadth)
        assets_counted.append(valid_count)
    
    # Create result DataFrame
    result = pd.DataFrame({
        'breadth': breadth_values,
        'assets_counted': assets_counted
    }, index=dates)
    
    # Apply smoothing
    if smoothing > 1:
        result['breadth_smooth'] = result['breadth'].rolling(smoothing, min_periods=1).mean()
    else:
        result['breadth_smooth'] = result['breadth']
    
    return result


def create_breadth_chart(breadth_df, days_to_show=365):
    """Create crypto breadth indicator chart."""
    
    if breadth_df is None or breadth_df.empty:
        return None
    
    # Filter to recent days
    df = breadth_df.dropna().tail(days_to_show)
    
    if df.empty:
        return None
    
    # Create figure
    fig = go.Figure()
    
    # Get the breadth values
    dates = df.index
    breadth = df['breadth_smooth'].values * 100  # Convert to percentage
    
    # Add gradient fill
    fig.add_trace(go.Scatter(
        x=dates,
        y=breadth,
        fill='tozeroy',
        mode='none',
        fillcolor='rgba(34, 211, 238, 0.1)',
        showlegend=False,
        hoverinfo='skip'
    ))
    
    # Add main line with gradient coloring
    fig.add_trace(go.Scatter(
        x=dates,
        y=breadth,
        mode='lines',
        name='Breadth',
        line=dict(width=2.5),
        marker=dict(
            color=breadth,
            colorscale=[[0, '#f43f5e'], [0.5, '#a855f7'], [1, '#22d3ee']],
            showscale=False
        ),
        hovertemplate='%{x}<br>Breadth: %{y:.1f}%<extra></extra>'
    ))
    
    # Add horizontal reference lines
    fig.add_hline(y=80, line=dict(color='rgba(34, 211, 238, 0.3)', width=1, dash='dot'),
                  annotation_text="80%", annotation_position="right")
    fig.add_hline(y=50, line=dict(color='rgba(255, 255, 255, 0.4)', width=1.5),
                  annotation_text="50%", annotation_position="right")
    fig.add_hline(y=20, line=dict(color='rgba(244, 63, 94, 0.3)', width=1, dash='dot'),
                  annotation_text="20%", annotation_position="right")
    
    # Add extreme zone shading
    fig.add_hrect(y0=80, y1=100, fillcolor="rgba(34, 211, 238, 0.05)", line_width=0)
    fig.add_hrect(y0=0, y1=20, fillcolor="rgba(244, 63, 94, 0.05)", line_width=0)
    
    # Layout
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=400,
        margin=dict(l=60, r=80, t=40, b=40),
        xaxis=dict(
            showgrid=True,
            gridcolor='rgba(255,255,255,0.03)',
            tickfont=dict(size=10, color='#64748b'),
        ),
        yaxis=dict(
            range=[0, 100],
            showgrid=True,
            gridcolor='rgba(255,255,255,0.05)',
            tickfont=dict(size=10, color='#64748b'),
            ticksuffix='%',
            dtick=20
        ),
        showlegend=False,
        hovermode='x unified'
    )
    
    # Add watermark
    fig.add_annotation(
        x=0.99, y=0.02,
        xref='paper', yref='paper',
        text="AlphaNatt",
        showarrow=False,
        font=dict(size=11, color='rgba(255,255,255,0.1)'),
        xanchor='right', yanchor='bottom'
    )
    
    return fig


# =============================================================================
# MAIN APP
# =============================================================================

# --- HEADER ---
st.markdown("""
<div class="main-header">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
            <h1 style="margin: 0; font-size: 2rem; font-weight: 700;">
                <span style="background: linear-gradient(135deg, #06b6d4, #a855f7); 
                            -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                    Indicators & Metrics
                </span>
            </h1>
            <p style="color: #64748b; margin-top: 4px; font-size: 13px;">
                Technical and On-Chain Analysis Tools
            </p>
        </div>
        <div style="background: rgba(34, 211, 238, 0.15); padding: 8px 16px; border-radius: 20px; 
                    border: 1px solid rgba(34, 211, 238, 0.3);">
            <span style="color: #22d3ee; font-size: 11px; font-weight: 700;">📊 ANALYTICS</span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# =============================================================================
# INDICATOR 1: BTC SEASONAL PERFORMANCE
# =============================================================================

st.markdown("""
<div class="indicator-card">
    <div class="indicator-title">📅 BTC Seasonal Performance Analyzer</div>
    <div class="indicator-subtitle">Compare Bitcoin's historical performance across different months and years</div>
</div>
""", unsafe_allow_html=True)

# Seasonal Settings
col1, col2, col3, col4 = st.columns([1, 1, 1, 2])

with col1:
    month_names_list = ["January", "February", "March", "April", "May", "June",
                        "July", "August", "September", "October", "November", "December"]
    selected_month = st.selectbox(
        "Select Month",
        options=range(1, 13),
        format_func=lambda x: month_names_list[x-1],
        index=datetime.now().month - 1,
        key="seasonal_month"
    )

with col2:
    years_to_show = st.slider("Years to Display", 3, 12, 10, key="seasonal_years")

with col3:
    normalize_data = st.checkbox("Normalize to 100", value=True, key="seasonal_normalize")

# Fetch BTC data for seasonal analysis
with st.spinner("Loading BTC historical data..."):
    btc_df = fetch_btc_historical_data(years_back=12)

with col4:
    if btc_df is not None:
        available_years = sorted(btc_df[btc_df.index.month == selected_month].index.year.unique())
        excluded_years = st.multiselect(
            "Exclude Years",
            options=available_years,
            default=[],
            key="seasonal_exclude"
        )
    else:
        excluded_years = []

# Create seasonal chart
if btc_df is not None:
    seasonal_fig, seasonal_stats = create_seasonal_chart(
        btc_df, 
        selected_month, 
        years_to_show, 
        excluded_years, 
        normalize_data
    )
    
    if seasonal_fig:
        st.plotly_chart(seasonal_fig, use_container_width=True, config={'displayModeBar': False})
        
        # Stats row
        if seasonal_stats:
            stat_cols = st.columns(6)
            
            with stat_cols[0]:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-label">Best Year</div>
                    <div class="stat-value breadth-bullish">{seasonal_stats.get('best_year', 'N/A')}</div>
                </div>
                """, unsafe_allow_html=True)
            
            with stat_cols[1]:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-label">Best Return</div>
                    <div class="stat-value breadth-bullish">{seasonal_stats.get('best_return', 0):+.1f}%</div>
                </div>
                """, unsafe_allow_html=True)
            
            with stat_cols[2]:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-label">Worst Year</div>
                    <div class="stat-value breadth-bearish">{seasonal_stats.get('worst_year', 'N/A')}</div>
                </div>
                """, unsafe_allow_html=True)
            
            with stat_cols[3]:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-label">Worst Return</div>
                    <div class="stat-value breadth-bearish">{seasonal_stats.get('worst_return', 0):+.1f}%</div>
                </div>
                """, unsafe_allow_html=True)
            
            with stat_cols[4]:
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-label">Avg Return</div>
                    <div class="stat-value" style="color: {'#22d3ee' if seasonal_stats.get('avg_return', 0) >= 0 else '#f43f5e'};">
                        {seasonal_stats.get('avg_return', 0):+.1f}%
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with stat_cols[5]:
                positive = seasonal_stats.get('positive_years', 0)
                total = seasonal_stats.get('total_years', 1)
                pct = (positive / total * 100) if total > 0 else 0
                st.markdown(f"""
                <div class="stat-box">
                    <div class="stat-label">Win Rate</div>
                    <div class="stat-value" style="color: {'#22d3ee' if pct >= 50 else '#f43f5e'};">
                        {positive}/{total} ({pct:.0f}%)
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.warning("No data available for the selected configuration.")
else:
    st.error("Failed to fetch BTC historical data from Binance.")


st.divider()


# =============================================================================
# INDICATOR 2: CRYPTO BREADTH (DYNAMIC TOP 50 BY MARKET CAP)
# =============================================================================

st.markdown("""
<div class="indicator-card">
    <div class="indicator-title">📈 Crypto Breadth Indicator</div>
    <div class="indicator-subtitle">
        Percentage of TOP 50 cryptocurrencies (by market cap <b>on each day</b>) trading above their moving average.
        Market cap ranking is recalculated daily using historical data to avoid lookahead bias.
    </div>
</div>
""", unsafe_allow_html=True)

# Breadth Settings
bcol1, bcol2, bcol3 = st.columns([1, 1, 2])

with bcol1:
    ma_length = st.selectbox(
        "Moving Average Length",
        options=[20, 50, 100, 200],
        index=1,
        key="breadth_ma"
    )

with bcol2:
    smoothing = st.slider("Smoothing", 1, 10, 1, key="breadth_smooth")

with bcol3:
    days_to_show = st.slider("Days to Display", 90, 730, 365, key="breadth_days")

# Fetch and calculate breadth
with st.spinner("Fetching all crypto data from Binance (this may take a minute)..."):
    try:
        # Fetch ALL available USDT pairs
        crypto_data = fetch_all_crypto_data(days=days_to_show + 60 + ma_length)
        
        if crypto_data and len(crypto_data) >= 50:
            # Calculate breadth with dynamic top 50 per day
            breadth_df = calculate_dynamic_breadth(
                crypto_data, 
                ma_length=ma_length, 
                top_n=50, 
                smoothing=smoothing
            )
            
            if breadth_df is not None and not breadth_df.dropna().empty:
                # Create chart
                breadth_fig = create_breadth_chart(breadth_df, days_to_show)
                
                if breadth_fig:
                    st.plotly_chart(breadth_fig, use_container_width=True, config={'displayModeBar': False})
                    
                    # Current breadth stats
                    latest = breadth_df.dropna().iloc[-1]
                    current_breadth = latest['breadth_smooth'] * 100
                    assets_counted = int(latest['assets_counted'])
                    
                    # Determine signal
                    if current_breadth >= 80:
                        signal_text = "Strong Bullish"
                        signal_color = "#22d3ee"
                        signal_bg = "rgba(34, 211, 238, 0.15)"
                    elif current_breadth >= 50:
                        signal_text = "Bullish"
                        signal_color = "#22d3ee"
                        signal_bg = "rgba(34, 211, 238, 0.1)"
                    elif current_breadth >= 20:
                        signal_text = "Bearish"
                        signal_color = "#f43f5e"
                        signal_bg = "rgba(244, 63, 94, 0.1)"
                    else:
                        signal_text = "Strong Bearish"
                        signal_color = "#f43f5e"
                        signal_bg = "rgba(244, 63, 94, 0.15)"
                    
                    # Stats row
                    bcol1, bcol2, bcol3, bcol4 = st.columns(4)
                    
                    with bcol1:
                        st.markdown(f"""
                        <div class="stat-box">
                            <div class="stat-label">Current Breadth</div>
                            <div class="stat-value" style="color: {signal_color};">{current_breadth:.1f}%</div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with bcol2:
                        st.markdown(f"""
                        <div class="stat-box">
                            <div class="stat-label">Signal</div>
                            <div class="stat-value" style="color: {signal_color}; font-size: 16px;">{signal_text}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with bcol3:
                        st.markdown(f"""
                        <div class="stat-box">
                            <div class="stat-label">Above {ma_length}MA</div>
                            <div class="stat-value breadth-neutral">{int(current_breadth * assets_counted / 100)}/{assets_counted}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with bcol4:
                        st.markdown(f"""
                        <div class="stat-box">
                            <div class="stat-label">Total Assets Tracked</div>
                            <div class="stat-value breadth-neutral">{len(crypto_data)}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # Info box
                    st.markdown(f"""
                    <div style="background: {signal_bg}; border: 1px solid {signal_color}40; 
                                border-radius: 10px; padding: 14px; margin-top: 16px;">
                        <div style="font-size: 12px; color: #94a3b8;">
                            <span style="color: {signal_color}; font-weight: 600;">ℹ️ Interpretation:</span> 
                            When breadth is above 50%, the majority of the top 50 cryptos (by market cap) are in uptrends.
                            Extreme readings (>80% or <20%) often signal potential reversals.
                            <br><br>
                            <span style="color: #64748b;">
                                <b>Dynamic Ranking:</b> The top 50 assets are determined <b>each day</b> using the previous day's 
                                market cap (quote volume proxy). This means different assets may be included on different days,
                                reflecting the actual market composition at that time. All signals use X-1 (confirmed) data only.
                            </span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.warning("Could not create breadth chart.")
            else:
                st.warning("Could not calculate breadth indicator. Not enough data points.")
        else:
            st.warning(f"Only {len(crypto_data) if crypto_data else 0} assets loaded. Need at least 50 for dynamic top 50 breadth calculation.")
            
    except Exception as e:
        st.error(f"Error calculating breadth: {e}")
        import traceback
        st.code(traceback.format_exc())


# --- FOOTER ---
st.divider()
st.caption(f"Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} • AlphaNatt Analytics • Data: Bybit via CCXT")