"""
Liquidation Heatmap - CoinGlass Model 2 Style
Uses direct Binance REST API (no CCXT dependency)
More reliable than yfinance with no data gaps
"""

import numpy as np
import pandas as pd
import requests
from datetime import datetime, timedelta, timezone
import time


# Timeframe configurations
# Format: (total_hours, binance_interval, resample_to_hours)
TIMEFRAMES = {
    "12 hour": (12, "5m", None),       # 5m native, ~144 bars
    "24 hour": (24, "5m", None),       # 5m native, ~288 bars
    "48 hour": (48, "15m", None),      # 15m native, ~192 bars
    "3 day": (72, "15m", None),        # 15m native, ~288 bars
    "1 week": (168, "1h", None),       # 1h native, ~168 bars
    "2 week": (336, "1h", None),       # 1h native, ~336 bars
    "1 month": (720, "1h", 2),         # 1h -> 2h, ~360 bars
    "3 month": (2160, "1h", 6),        # 1h -> 6h, ~360 bars
    "6 month": (4320, "1h", 12),       # 1h -> 12h, ~360 bars
    "1 year": (8760, "1d", None),      # 1d native, ~365 bars
}

# Symbol mapping (display name -> Binance symbol)
SYMBOLS = {
    "BTC": "BTCUSDT",
    "ETH": "ETHUSDT",
    "SOL": "SOLUSDT",
    "XRP": "XRPUSDT",
    "BNB": "BNBUSDT",
    "DOGE": "DOGEUSDT",
    "ADA": "ADAUSDT",
    "LINK": "LINKUSDT",
    "AVAX": "AVAXUSDT",
    "MATIC": "MATICUSDT",
    "SUI": "SUIUSDT",
    "HYPE": "HYPEUSDT",
}

# Binance API base URL
BINANCE_API = "https://api.binance.com/api/v3/klines"


def fetch_binance_klines(symbol: str, interval: str, start_time: int, end_time: int = None, limit: int = 1000) -> list:
    """
    Fetch klines (candlestick) data directly from Binance REST API.
    No API key needed for public market data.
    
    Args:
        symbol: Binance symbol (e.g., "BTCUSDT")
        interval: Binance interval (e.g., "1h", "15m", "1d")
        start_time: Start timestamp in milliseconds
        end_time: End timestamp in milliseconds (optional)
        limit: Max candles per request (max 1000)
    
    Returns:
        List of kline data
    """
    params = {
        "symbol": symbol,
        "interval": interval,
        "startTime": start_time,
        "limit": limit,
    }
    
    if end_time:
        params["endTime"] = end_time
    
    response = requests.get(BINANCE_API, params=params, timeout=30)
    response.raise_for_status()
    
    return response.json()


def fetch_ohlcv_binance(symbol: str, interval: str, since_hours: int) -> pd.DataFrame:
    """
    Fetch complete OHLCV history from Binance using pagination.
    
    Args:
        symbol: Binance symbol (e.g., "BTCUSDT")
        interval: Binance interval string
        since_hours: How many hours of history to fetch
    
    Returns:
        DataFrame with Open, High, Low, Close columns
    """
    # Calculate timestamps
    end_dt = datetime.now(timezone.utc)
    start_dt = end_dt - timedelta(hours=since_hours + 24)
    
    start_ms = int(start_dt.timestamp() * 1000)
    end_ms = int(end_dt.timestamp() * 1000)
    
    all_candles = []
    current_start = start_ms
    
    # Paginate through all data
    max_iterations = 50  # Safety limit
    iteration = 0
    
    while current_start < end_ms and iteration < max_iterations:
        iteration += 1
        
        try:
            klines = fetch_binance_klines(
                symbol=symbol,
                interval=interval,
                start_time=current_start,
                end_time=end_ms,
                limit=1000
            )
            
            if not klines:
                break
            
            all_candles.extend(klines)
            
            # Move start to after last candle
            last_timestamp = klines[-1][0]
            current_start = last_timestamp + 1
            
            # If we got less than limit, we're done
            if len(klines) < 1000:
                break
            
            # Small delay to be nice to the API
            time.sleep(0.1)
            
        except requests.exceptions.RequestException as e:
            print(f"Binance API error: {e}")
            raise
    
    if not all_candles:
        raise ValueError(f"No data returned from Binance for {symbol}")
    
    # Convert to DataFrame
    # Binance kline format: [open_time, open, high, low, close, volume, close_time, ...]
    df = pd.DataFrame(all_candles, columns=[
        'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
        'close_time', 'quote_volume', 'trades', 'taker_buy_base',
        'taker_buy_quote', 'ignore'
    ])
    
    # Convert types
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df['Open'] = df['Open'].astype(float)
    df['High'] = df['High'].astype(float)
    df['Low'] = df['Low'].astype(float)
    df['Close'] = df['Close'].astype(float)
    
    # Set index and remove timezone
    df.set_index('timestamp', inplace=True)
    df.index = df.index.tz_localize(None)
    
    # Remove duplicates
    df = df[~df.index.duplicated(keep='last')]
    
    return df[['Open', 'High', 'Low', 'Close']]


def resample_ohlc(df: pd.DataFrame, hours: int) -> pd.DataFrame:
    """Resample OHLC data to larger intervals."""
    rule = f'{hours}h'
    
    resampled = df.resample(rule).agg({
        'Open': 'first',
        'High': 'max',
        'Low': 'min',
        'Close': 'last',
    }).dropna()
    
    return resampled


def fill_gaps(df: pd.DataFrame, interval: str) -> pd.DataFrame:
    """
    Fill gaps in OHLC data by creating a complete datetime index
    and forward-filling missing values.
    """
    if len(df) < 2:
        return df
    
    # Map Binance intervals to pandas frequencies
    freq_map = {
        '1m': '1min', '3m': '3min', '5m': '5min', '15m': '15min', '30m': '30min',
        '1h': '1h', '2h': '2h', '4h': '4h', '6h': '6h', '12h': '12h',
        '1d': '1D', '1w': '1W',
    }
    
    pd_freq = freq_map.get(interval, '1h')
    
    try:
        full_index = pd.date_range(
            start=df.index[0],
            end=df.index[-1],
            freq=pd_freq
        )
        
        df = df.reindex(full_index)
        df = df.ffill().bfill()
        
    except Exception:
        df = df.ffill().bfill()
    
    return df


def calculate_liquidation_heatmap(
    symbol: str = "BTC",
    timeframe: str = "1 month",
    price_buckets: int = 200,
) -> dict:
    """
    Calculate liquidation heatmap with CoinGlass Model 2 style.
    
    Args:
        symbol: Asset symbol (e.g., "BTC", "ETH")
        timeframe: One of the TIMEFRAMES keys
        price_buckets: Number of price levels for the heatmap
    
    Returns:
        Dictionary with heatmap data, price levels, timestamps, etc.
    """
    
    if timeframe not in TIMEFRAMES:
        timeframe = "1 month"
    
    total_hours, binance_interval, resample_hours = TIMEFRAMES[timeframe]
    
    # Clean up symbol format and get Binance symbol
    clean_symbol = symbol.replace("-USD", "").replace("/USDT", "").replace("USDT", "").upper()
    binance_symbol = SYMBOLS.get(clean_symbol, f"{clean_symbol}USDT")
    
    # Leverage levels with weights
    leverage_configs = [
        (2, 0.05),
        (3, 0.08),
        (5, 0.15),
        (10, 0.25),
        (15, 0.20),
        (20, 0.25),
        (25, 0.30),
        (50, 0.35),
        (75, 0.20),
        (100, 0.25),
        (125, 0.15),
    ]
    
    # Fetch data from Binance
    print(f"Fetching {binance_symbol} from Binance...")
    df = fetch_ohlcv_binance(binance_symbol, binance_interval, total_hours + 72)
    print(f"  Got {len(df)} candles")
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # STEP 1: Fill gaps in raw data BEFORE resampling
    df = fill_gaps(df, binance_interval)
    
    # STEP 2: Resample if needed
    if resample_hours is not None:
        df = resample_ohlc(df, resample_hours)
        df = df.ffill().bfill()
    
    # STEP 3: Limit to target number of bars
    if resample_hours:
        target_bars = int(total_hours / resample_hours)
    elif binance_interval == '1d':
        target_bars = int(total_hours / 24)
    elif binance_interval.endswith('m'):
        mins = int(binance_interval.replace('m', ''))
        target_bars = int(total_hours * 60 / mins)
    elif binance_interval.endswith('h'):
        hrs = int(binance_interval.replace('h', ''))
        target_bars = int(total_hours / hrs)
    else:
        target_bars = 365
    
    df = df.tail(min(target_bars, len(df)))
    
    # STEP 4: Final gap fill and validation
    df = df.ffill().bfill().dropna()
    
    n_candles = len(df)
    if n_candles < 10:
        raise ValueError(f"Not enough data: only {n_candles} candles")
    
    timestamps = df.index
    
    # Get OHLCV as float arrays
    highs = df['High'].values.astype(float)
    lows = df['Low'].values.astype(float)
    closes = df['Close'].values.astype(float)
    opens = df['Open'].values.astype(float)
    
    current_price = closes[-1]
    
    # Define price range
    price_min = np.nanmin(lows) * 0.90
    price_max = np.nanmax(highs) * 1.10
    price_levels = np.linspace(price_min, price_max, price_buckets)
    price_step = price_levels[1] - price_levels[0]
    
    # Initialize heatmap
    heatmap = np.zeros((n_candles, price_buckets))
    
    # Track all liquidation events
    liq_events = []
    
    for i in range(n_candles):
        candle_close = closes[i]
        
        if np.isnan(candle_close):
            continue
            
        for leverage, weight in leverage_configs:
            # Long liquidation (below entry price)
            long_liq = candle_close * (1 - 1/leverage)
            # Short liquidation (above entry price)
            short_liq = candle_close * (1 + 1/leverage)
            
            # Add long liquidation level
            if price_min <= long_liq <= price_max:
                bucket = int((long_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                
                # Find when this liquidation gets triggered
                end_candle = n_candles
                for j in range(i + 1, n_candles):
                    if not np.isnan(lows[j]) and lows[j] <= long_liq:
                        end_candle = j
                        break
                
                liq_events.append((i, end_candle, bucket, weight))
            
            # Add short liquidation level
            if price_min <= short_liq <= price_max:
                bucket = int((short_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                
                # Find when this liquidation gets triggered
                end_candle = n_candles
                for j in range(i + 1, n_candles):
                    if not np.isnan(highs[j]) and highs[j] >= short_liq:
                        end_candle = j
                        break
                
                liq_events.append((i, end_candle, bucket, weight))
    
    # Draw horizontal bands for each liquidation event
    for start, end, bucket, strength in liq_events:
        for b_offset in [-1, 0, 1]:
            b = bucket + b_offset
            if 0 <= b < price_buckets:
                s = strength if b_offset == 0 else strength * 0.5
                heatmap[start:end, b] += s
    
    # Normalize
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max()
    
    # Apply power transform for contrast
    heatmap = np.power(heatmap, 0.7)
    
    # Find liquidation zones
    final_col = heatmap[-1, :]
    current_bucket = int((current_price - price_min) / price_step)
    current_bucket = min(max(current_bucket, 0), price_buckets - 1)
    
    # Long zone (below current price)
    long_zone = None
    if current_bucket > 5:
        below = final_col[:current_bucket]
        if len(below) > 0 and np.max(below) > 0.1:
            peak_idx = np.argmax(below)
            long_zone = {
                'price': price_levels[peak_idx],
                'intensity': below[peak_idx]
            }
    
    # Short zone (above current price)
    short_zone = None
    if current_bucket < price_buckets - 5:
        above = final_col[current_bucket:]
        if len(above) > 0 and np.max(above) > 0.1:
            peak_idx = np.argmax(above) + current_bucket
            short_zone = {
                'price': price_levels[peak_idx],
                'intensity': final_col[peak_idx]
            }
    
    # Determine actual interval string for display
    if resample_hours:
        interval_str = f"{resample_hours}H"
    elif binance_interval == '1d':
        interval_str = "1D"
    else:
        interval_str = binance_interval.upper()
    
    return {
        'heatmap': heatmap,
        'price_levels': price_levels,
        'timestamps': timestamps,
        'ohlc': df[['Open', 'High', 'Low', 'Close']],
        'current_price': current_price,
        'long_zone': long_zone,
        'short_zone': short_zone,
        'interval': interval_str,
        'n_bars': n_candles,
    }


if __name__ == "__main__":
    # Test
    for tf in ["1 week", "1 month"]:
        try:
            data = calculate_liquidation_heatmap("BTC", timeframe=tf)
            print(f"{tf}: {data['n_bars']} bars at {data['interval']}, price=${data['current_price']:,.2f}")
        except Exception as e:
            print(f"{tf}: ERROR - {e}")