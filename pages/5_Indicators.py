"""
Indicators & Metrics Dashboard
==============================
Technical and on-chain indicators for crypto analysis

Contains:
1. BTC Seasonal Performance Analyzer
2. Crypto Breadth Indicator (Dynamic Top 50 by Market Cap)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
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
# DATA FETCHING FUNCTIONS
# =============================================================================

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_btc_historical_data(years_back=12):
    """Fetch BTC historical daily data from Binance."""
    url = "https://api.binance.com/api/v3/klines"
    
    # Calculate start date
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=years_back * 365)
    
    all_candles = []
    current_start = int(start_date.timestamp() * 1000)
    end_ms = int(end_date.timestamp() * 1000)
    
    while current_start < end_ms:
        params = {
            "symbol": "BTCUSDT",
            "interval": "1d",
            "startTime": current_start,
            "endTime": end_ms,
            "limit": 1000,
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            klines = response.json()
            
            if not klines:
                break
            
            all_candles.extend(klines)
            current_start = klines[-1][0] + 1
            
            if len(klines) < 1000:
                break
                
            time.sleep(0.1)
            
        except Exception as e:
            st.error(f"Error fetching BTC data: {e}")
            break
    
    if not all_candles:
        return None
    
    df = pd.DataFrame(all_candles, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 'taker_buy_base',
        'taker_buy_quote', 'ignore'
    ])
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df['close'] = df['close'].astype(float)
    df['open'] = df['open'].astype(float)
    df['high'] = df['high'].astype(float)
    df['low'] = df['low'].astype(float)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.tz_localize(None)
    df = df[~df.index.duplicated(keep='last')]
    
    return df


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_top_coins_by_marketcap(top_n=100):
    """Fetch top coins by market cap from CoinGecko."""
    url = "https://api.coingecko.com/api/v3/coins/markets"
    
    all_coins = []
    per_page = 100
    pages_needed = (top_n // per_page) + 1
    
    for page in range(1, pages_needed + 1):
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page,
            "sparkline": False
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.status_code == 429:
                time.sleep(60)
                response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            coins = response.json()
            all_coins.extend(coins)
            time.sleep(1.5)  # Rate limiting
        except Exception as e:
            st.warning(f"CoinGecko API error (page {page}): {e}")
            break
    
    return all_coins[:top_n]


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_binance_symbols():
    """Get all available USDT pairs from Binance."""
    url = "https://api.binance.com/api/v3/exchangeInfo"
    
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        usdt_symbols = {}
        for s in data['symbols']:
            if s['quoteAsset'] == 'USDT' and s['status'] == 'TRADING':
                base = s['baseAsset']
                usdt_symbols[base] = s['symbol']
        
        return usdt_symbols
    except Exception as e:
        st.error(f"Error fetching Binance symbols: {e}")
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_crypto_data_for_breadth(symbols_dict, days=365):
    """Fetch historical data for multiple cryptos from Binance."""
    url = "https://api.binance.com/api/v3/klines"
    
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days + 60)  # Extra buffer for MA
    start_ms = int(start_date.timestamp() * 1000)
    end_ms = int(end_date.timestamp() * 1000)
    
    all_data = {}
    
    for name, symbol in symbols_dict.items():
        all_candles = []
        current_start = start_ms
        
        while current_start < end_ms:
            params = {
                "symbol": symbol,
                "interval": "1d",
                "startTime": current_start,
                "endTime": end_ms,
                "limit": 1000,
            }
            
            try:
                response = requests.get(url, params=params, timeout=10)
                if response.status_code != 200:
                    break
                klines = response.json()
                
                if not klines:
                    break
                
                all_candles.extend(klines)
                current_start = klines[-1][0] + 1
                
                if len(klines) < 1000:
                    break
                    
            except:
                break
        
        if all_candles:
            df = pd.DataFrame(all_candles, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignore'
            ])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(float)
            df['quote_volume'] = df['quote_volume'].astype(float)
            df.set_index('timestamp', inplace=True)
            df.index = df.index.tz_localize(None)
            df = df[~df.index.duplicated(keep='last')]
            all_data[name] = df[['close', 'quote_volume']]
        
        time.sleep(0.05)  # Rate limiting
    
    return all_data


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
# CRYPTO BREADTH INDICATOR
# =============================================================================

def calculate_dynamic_breadth(crypto_data, ma_length=50, top_n=50, smoothing=1):
    """
    Calculate crypto breadth using dynamic top N by market cap.
    Uses data from X-1 to determine asset pool for day X (avoids lookahead bias).
    """
    
    if not crypto_data:
        return None
    
    # Create aligned DataFrame of closes
    close_df = pd.DataFrame({name: data['close'] for name, data in crypto_data.items()})
    volume_df = pd.DataFrame({name: data['quote_volume'] for name, data in crypto_data.items()})
    
    # Forward fill missing data
    close_df = close_df.ffill()
    volume_df = volume_df.ffill()
    
    # Calculate market cap proxy (price * rolling volume as proxy)
    # In reality, we'd want circulating supply, but volume is a reasonable proxy
    # For each asset, use 7-day average volume * price as market cap proxy
    marketcap_df = close_df * volume_df.rolling(7, min_periods=1).mean()
    
    # Calculate SMA for each asset
    sma_df = close_df.rolling(ma_length, min_periods=ma_length).mean()
    
    # Above MA binary
    above_ma_df = (close_df > sma_df).astype(int)
    
    # Calculate breadth for each day
    dates = close_df.index
    breadth_values = []
    assets_counted = []
    
    for i in range(len(dates)):
        if i < ma_length + 1:  # Need MA + 1 day buffer
            breadth_values.append(np.nan)
            assets_counted.append(0)
            continue
        
        # CRITICAL: Use market cap from X-1 to select assets for day X
        # This avoids lookahead bias
        prev_day = i - 1
        
        # Get market caps from previous day
        prev_mcaps = marketcap_df.iloc[prev_day].dropna()
        
        if len(prev_mcaps) < top_n:
            # Use all available if less than top_n
            top_assets = prev_mcaps.index.tolist()
        else:
            # Select top N by market cap from PREVIOUS day
            top_assets = prev_mcaps.nlargest(top_n).index.tolist()
        
        # Calculate breadth using above_ma values at X-1 (confirmed data)
        # We use X-1 for the breadth signal because X is today (incomplete)
        above_count = 0
        valid_count = 0
        
        for asset in top_assets:
            if asset in above_ma_df.columns:
                val = above_ma_df[asset].iloc[prev_day]  # Use X-1 (confirmed)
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
    
    # Create color array based on value
    colors = ['#22d3ee' if b >= 50 else '#f43f5e' for b in breadth]
    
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
    # Use a scatter plot with color gradient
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

with col4:
    # Get available years for exclusion
    btc_df = fetch_btc_historical_data(years_back=12)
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
    st.error("Failed to fetch BTC historical data.")


st.divider()


# =============================================================================
# INDICATOR 2: CRYPTO BREADTH
# =============================================================================

st.markdown("""
<div class="indicator-card">
    <div class="indicator-title">📈 Crypto Breadth Indicator</div>
    <div class="indicator-subtitle">Percentage of top 50 cryptocurrencies (by market cap) trading above their moving average</div>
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
with st.spinner("Fetching crypto data from Binance..."):
    try:
        # Get top coins from CoinGecko
        top_coins = fetch_top_coins_by_marketcap(100)
        
        if top_coins:
            # Get Binance symbols
            binance_symbols = fetch_binance_symbols()
            
            # Map CoinGecko symbols to Binance
            symbols_to_fetch = {}
            for coin in top_coins:
                symbol = coin.get('symbol', '').upper()
                if symbol in binance_symbols and symbol not in ['USDT', 'USDC', 'BUSD', 'DAI', 'TUSD', 'USDP']:
                    symbols_to_fetch[symbol] = binance_symbols[symbol]
            
            # Fetch data
            crypto_data = fetch_crypto_data_for_breadth(symbols_to_fetch, days=days_to_show + 60 + ma_length)
            
            if crypto_data:
                # Calculate breadth
                breadth_df = calculate_dynamic_breadth(
                    crypto_data, 
                    ma_length=ma_length, 
                    top_n=50, 
                    smoothing=smoothing
                )
                
                if breadth_df is not None:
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
                                <div class="stat-label">MA Length</div>
                                <div class="stat-value breadth-neutral">{ma_length} Days</div>
                            </div>
                            """, unsafe_allow_html=True)
                        
                        # Info box
                        st.markdown(f"""
                        <div style="background: {signal_bg}; border: 1px solid {signal_color}40; 
                                    border-radius: 10px; padding: 14px; margin-top: 16px;">
                            <div style="font-size: 12px; color: #94a3b8;">
                                <span style="color: {signal_color}; font-weight: 600;">ℹ️ Interpretation:</span> 
                                When breadth is above 50%, the majority of top 50 cryptos are in uptrends.
                                Extreme readings (>80% or <20%) often signal potential reversals.
                                <br><br>
                                <span style="color: #64748b;">
                                    <b>Note:</b> Asset ranking is determined using market cap from the PREVIOUS day 
                                    to avoid lookahead bias. Breadth signal uses confirmed (yesterday's) closes only.
                                </span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.warning("Could not create breadth chart.")
                else:
                    st.warning("Could not calculate breadth indicator.")
            else:
                st.warning("No crypto data available from Binance.")
        else:
            st.warning("Could not fetch top coins from CoinGecko.")
            
    except Exception as e:
        st.error(f"Error calculating breadth: {e}")


# --- FOOTER ---
st.divider()
st.caption(f"Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} • AlphaNatt Analytics")