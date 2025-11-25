"""
Liquidation Heatmap - CoinGlass Model 2 Style
Sharp horizontal bands that stream to the right until price crosses them
Dynamic resolution based on timeframe to maintain ~365 bars
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta, timezone


# Timeframe configurations
# Format: (label, total_hours, yfinance_interval, expected_bars)
# Intervals: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d
TIMEFRAMES = {
    "12 hour": (12, "2m", 360),
    "24 hour": (24, "5m", 288),
    "48 hour": (48, "5m", 576),
    "3 day": (72, "15m", 288),
    "1 week": (168, "30m", 336),
    "2 week": (336, "1h", 336),
    "1 month": (720, "1h", 720),
    "3 month": (2160, "1h", 720),
    "6 month": (4320, "1h", 720),
    "1 year": (8760, "1d", 365),
}


def resample_ohlc(df, target_interval_hours):
    """Resample OHLC data to larger intervals."""
    if target_interval_hours <= 1:
        return df
    
    rule = f'{target_interval_hours}h'
    
    resampled = df.resample(rule).agg({
        'Open': 'first',
        'High': 'max',
        'Low': 'min',
        'Close': 'last',
    }).dropna()
    
    return resampled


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
    
    total_hours, yf_interval, expected_bars = TIMEFRAMES[timeframe]
    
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
    
    # Fetch data
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(hours=total_hours + 48)
    
    try:
        df = yf.download(
            symbol, 
            start=start_date, 
            end=end_date, 
            interval=yf_interval, 
            progress=False,
            auto_adjust=True
        )
    except Exception as e:
        raise ValueError(f"Error fetching data: {e}")
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # Handle multi-index columns (yfinance update)
    if isinstance(df.columns, pd.MultiIndex):
        try:
            # Try to get the specific symbol level
            if symbol in df.columns.get_level_values(1):
                df = df.xs(symbol, axis=1, level=1)
            else:
                # Fallback: just drop the top level if it's the only one
                df.columns = df.columns.get_level_values(0)
        except Exception:
            # Last resort: just take the first level
            df.columns = df.columns.get_level_values(0)
            
    # Normalize index to UTC
    if df.index.tz is None:
        df.index = df.index.tz_localize('UTC')
    else:
        df.index = df.index.tz_convert('UTC')
    
    # Ensure we have required columns
    required_cols = ['Open', 'High', 'Low', 'Close']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")
            
    # Clean data: replace 0s with NaN
    df[required_cols] = df[required_cols].replace(0, np.nan)
    df = df.dropna(subset=['Close'])
    
    # For longer timeframes with 1h data, resample
    if timeframe == "1 month":
        df = resample_ohlc(df, 2)  # 2H bars
    elif timeframe == "3 month":
        df = resample_ohlc(df, 6)  # 6H bars
    elif timeframe == "6 month":
        df = resample_ohlc(df, 12)  # 12H bars
    
    # Limit data
    target_bars = min(expected_bars, len(df))
    df = df.tail(target_bars)
    
    # CRITICAL: Create complete datetime index and reindex to fill gaps
    if len(df) > 1:
        # Infer frequency from data
        freq = pd.infer_freq(df.index)
        if freq is None:
            # Estimate frequency from median diff
            diffs = pd.Series(df.index).diff().dropna()
            median_diff = diffs.median()
            # Round to nearest minute/hour to be clean
            seconds = median_diff.total_seconds()
            if seconds >= 3600:
                hours = round(seconds / 3600)
                freq = f"{hours}h"
            else:
                minutes = round(seconds / 60)
                freq = f"{minutes}min"
        
        # Create complete index
        full_index = pd.date_range(start=df.index[0], end=df.index[-1], freq=freq)
        
        # Reindex and forward fill
        df = df.reindex(full_index)
        # CRITICAL: Use unbounded ffill to handle large data gaps (e.g. yfinance missing days)
        # This prevents "broken" charts by drawing a flat line during gaps.
        df = df.ffill().bfill()
        
        # Drop any remaining NaNs (large gaps)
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
    if timeframe == "1 month":
        interval_str = "2H"
    elif timeframe == "3 month":
        interval_str = "6H"
    elif timeframe == "6 month":
        interval_str = "12H"
    elif timeframe == "1 year":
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