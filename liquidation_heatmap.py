"""
Liquidation Heatmap - CoinGlass Model 2 Style
Sharp horizontal bands that stream to the right until price crosses them
Dynamic resolution based on timeframe to maintain ~365 bars
Uses CCXT/Binance for data, with yfinance fallback
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta, timezone
import time


# Timeframe configurations
# Format: (total_hours, ccxt_timeframe, resample_to_hours)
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
    "BTC": "BTC/USDT",
    "ETH": "ETH/USDT",
    "SOL": "SOL/USDT",
    "XRP": "XRP/USDT",
    "BNB": "BNB/USDT",
    "DOGE": "DOGE/USDT",
    "ADA": "ADA/USDT",
    "LINK": "LINK/USDT",
    "AVAX": "AVAX/USDT",
    "MATIC": "MATIC/USDT",
}

# yfinance symbol mapping (for fallback)
YF_SYMBOLS = {
    "BTC": "BTC-USD",
    "ETH": "ETH-USD",
    "SOL": "SOL-USD",
    "XRP": "XRP-USD",
    "BNB": "BNB-USD",
    "DOGE": "DOGE-USD",
    "ADA": "ADA-USD",
    "LINK": "LINK-USD",
    "AVAX": "AVAX-USD",
    "MATIC": "MATIC-USD",
}


def fetch_ohlcv_binance(symbol: str, timeframe: str, since_hours: int) -> pd.DataFrame:
    """
    Fetch OHLCV data from Binance using CCXT.
    """
    import ccxt
    
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'timeout': 30000,
    })
    
    # Calculate start timestamp
    since_dt = datetime.now(timezone.utc) - timedelta(hours=since_hours + 24)
    since_ms = int(since_dt.timestamp() * 1000)
    
    all_candles = []
    limit = 1000
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            while True:
                candles = exchange.fetch_ohlcv(symbol, timeframe, since=since_ms, limit=limit)
                
                if not candles:
                    break
                
                all_candles.extend(candles)
                
                # Move to next batch
                last_ts = candles[-1][0]
                since_ms = last_ts + 1
                
                # If we got less than limit, we've reached the end
                if len(candles) < limit:
                    break
                
                # Rate limiting
                time.sleep(exchange.rateLimit / 1000)
            
            break  # Success, exit retry loop
            
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"Binance attempt {attempt + 1} failed: {e}, retrying...")
                time.sleep(2)
            else:
                raise e
    
    if not all_candles:
        raise ValueError(f"No data returned from Binance for {symbol}")
    
    # Convert to DataFrame
    df = pd.DataFrame(all_candles, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.tz_localize(None)  # Remove timezone for consistency
    
    # Remove duplicates
    df = df[~df.index.duplicated(keep='last')]
    
    return df[['Open', 'High', 'Low', 'Close']]


def fetch_ohlcv_yfinance(symbol: str, timeframe: str, since_hours: int) -> pd.DataFrame:
    """
    Fallback: Fetch OHLCV data using yfinance.
    """
    import yfinance as yf
    
    # Map CCXT timeframes to yfinance intervals
    tf_map = {
        '1m': '1m', '3m': '5m', '5m': '5m', '15m': '15m', '30m': '30m',
        '1h': '1h', '2h': '1h', '4h': '1h', '1d': '1d',
    }
    yf_interval = tf_map.get(timeframe, '1h')
    
    end_date = datetime.now()
    start_date = end_date - timedelta(hours=since_hours + 24)
    
    df = yf.download(
        symbol,
        start=start_date,
        end=end_date,
        interval=yf_interval,
        progress=False
    )
    
    if df.empty:
        raise ValueError(f"No data returned from yfinance for {symbol}")
    
    # Handle multi-index columns
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # Ensure timezone-naive index
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    
    return df[['Open', 'High', 'Low', 'Close']]


def fetch_ohlcv(asset: str, timeframe: str, since_hours: int) -> pd.DataFrame:
    """
    Fetch OHLCV data, trying Binance first then yfinance as fallback.
    """
    # Get symbols
    binance_symbol = SYMBOLS.get(asset, f"{asset}/USDT")
    yf_symbol = YF_SYMBOLS.get(asset, f"{asset}-USD")
    
    # Try Binance first
    try:
        print(f"Trying Binance for {asset}...")
        df = fetch_ohlcv_binance(binance_symbol, timeframe, since_hours)
        print(f"  Success: {len(df)} candles from Binance")
        return df
    except Exception as e:
        print(f"  Binance failed: {e}")
    
    # Fallback to yfinance
    try:
        print(f"Trying yfinance for {asset}...")
        df = fetch_ohlcv_yfinance(yf_symbol, timeframe, since_hours)
        print(f"  Success: {len(df)} candles from yfinance")
        return df
    except Exception as e:
        print(f"  yfinance failed: {e}")
        raise ValueError(f"Could not fetch data for {asset} from any source")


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


def fill_gaps(df: pd.DataFrame, freq: str) -> pd.DataFrame:
    """
    Fill gaps in OHLC data by creating a complete datetime index
    and forward-filling missing values.
    """
    if len(df) < 2:
        return df
    
    # Map CCXT timeframes to pandas frequencies
    freq_map = {
        '1m': '1min', '3m': '3min', '5m': '5min', '15m': '15min', '30m': '30min',
        '1h': '1h', '2h': '2h', '4h': '4h', '6h': '6h', '12h': '12h',
        '1d': '1D', '1w': '1W',
    }
    
    pd_freq = freq_map.get(freq, '1h')
    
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
        symbol: Asset symbol (e.g., "BTC", "ETH") - NOT the full pair
        timeframe: One of the TIMEFRAMES keys
        price_buckets: Number of price levels for the heatmap
    
    Returns:
        Dictionary with heatmap data, price levels, timestamps, etc.
    """
    
    if timeframe not in TIMEFRAMES:
        timeframe = "1 month"
    
    total_hours, ccxt_tf, resample_hours = TIMEFRAMES[timeframe]
    
    # Clean up symbol format (handle both "BTC" and "BTC-USD" formats)
    clean_symbol = symbol.replace("-USD", "").replace("/USDT", "").upper()
    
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
    
    # Fetch data (with automatic fallback)
    df = fetch_ohlcv(clean_symbol, ccxt_tf, total_hours + 72)
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # STEP 1: Fill gaps in raw data BEFORE resampling
    df = fill_gaps(df, ccxt_tf)
    
    # STEP 2: Resample if needed
    if resample_hours is not None:
        df = resample_ohlc(df, resample_hours)
        df = df.ffill().bfill()
    
    # STEP 3: Limit to target number of bars
    if resample_hours:
        target_bars = int(total_hours / resample_hours)
    elif ccxt_tf == '1d':
        target_bars = int(total_hours / 24)
    elif ccxt_tf.endswith('m'):
        mins = int(ccxt_tf.replace('m', ''))
        target_bars = int(total_hours * 60 / mins)
    elif ccxt_tf.endswith('h'):
        hrs = int(ccxt_tf.replace('h', ''))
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
    elif ccxt_tf == '1d':
        interval_str = "1D"
    else:
        interval_str = ccxt_tf.upper()
    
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
    # Test all timeframes
    for tf in ["1 week", "1 month"]:
        try:
            data = calculate_liquidation_heatmap("BTC", timeframe=tf)
            print(f"{tf}: {data['n_bars']} bars at {data['interval']}, price=${data['current_price']:,.2f}")
        except Exception as e:
            print(f"{tf}: ERROR - {e}")