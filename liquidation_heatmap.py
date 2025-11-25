"""
Liquidation Heatmap - CoinGlass Model 2 Style
Sharp horizontal bands that stream to the right until price crosses them
Dynamic resolution based on timeframe to maintain ~365 bars
FIXED: Robust gap filling for missing data
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


# Timeframe configurations
# Format: (total_hours, yfinance_interval, resample_to_hours)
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


def fill_gaps(df: pd.DataFrame, interval_str: str) -> pd.DataFrame:
    """
    Fill gaps in OHLC data by creating a complete datetime index
    and forward-filling missing values.
    """
    if len(df) < 2:
        return df
    
    # Determine frequency from interval string
    freq_map = {
        '1m': '1min', '2m': '2min', '5m': '5min', '15m': '15min', '30m': '30min',
        '60m': '1h', '90m': '90min', '1h': '1h', '1d': '1D',
    }
    
    freq = freq_map.get(interval_str, '1h')
    
    # Create complete datetime index
    try:
        full_index = pd.date_range(
            start=df.index[0],
            end=df.index[-1],
            freq=freq
        )
        
        # Reindex and fill
        df = df.reindex(full_index)
        
        # Forward fill, then backward fill for any remaining NaNs at start
        df = df.ffill()
        df = df.bfill()
        
    except Exception as e:
        # If date_range fails, just ffill/bfill the existing data
        df = df.ffill().bfill()
    
    return df


def calculate_liquidation_heatmap(
    symbol: str = "BTC-USD",
    timeframe: str = "1 month",
    price_buckets: int = 200,
) -> dict:
    """
    Calculate liquidation heatmap with CoinGlass Model 2 style.
    """
    
    if timeframe not in TIMEFRAMES:
        timeframe = "1 month"
    
    total_hours, yf_interval, resample_hours = TIMEFRAMES[timeframe]
    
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
    
    # Fetch data with extra buffer
    end_date = datetime.now()
    start_date = end_date - timedelta(hours=total_hours + 72)
    
    df = yf.download(
        symbol,
        start=start_date,
        end=end_date,
        interval=yf_interval,
        progress=False
    )
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # Handle multi-index
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # Ensure required columns
    required_cols = ['Open', 'High', 'Low', 'Close']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")
    
    # Keep only OHLC
    df = df[required_cols].copy()
    
    # STEP 1: Fill gaps in raw data BEFORE resampling
    df = fill_gaps(df, yf_interval)
    
    # STEP 2: Resample if needed
    if resample_hours is not None:
        df = resample_ohlc(df, resample_hours)
        # Fill any gaps created by resampling
        df = df.ffill().bfill()
    
    # STEP 3: Limit to target number of bars
    target_bars = int(total_hours / (resample_hours if resample_hours else 1))
    if yf_interval == '1d':
        target_bars = int(total_hours / 24)
    elif yf_interval in ['5m', '15m', '30m']:
        mins = int(yf_interval.replace('m', ''))
        target_bars = int(total_hours * 60 / mins)
    
    df = df.tail(min(target_bars, len(df)))
    
    # STEP 4: Final gap fill and validation
    df = df.ffill().bfill()
    
    # Remove any remaining NaN rows
    df = df.dropna()
    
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
        
        # Skip if still NaN somehow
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
    elif yf_interval == '1d':
        interval_str = "1D"
    else:
        interval_str = yf_interval.upper()
    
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
    for tf in TIMEFRAMES.keys():
        try:
            data = calculate_liquidation_heatmap("BTC-USD", timeframe=tf)
            print(f"{tf}: {data['n_bars']} bars at {data['interval']}")
        except Exception as e:
            print(f"{tf}: ERROR - {e}")