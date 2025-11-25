"""
Liquidation Heatmap - CoinGlass Model 2 Style
Sharp horizontal bands that stream to the right until price crosses them
Dynamic resolution based on timeframe to maintain ~365 bars
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


# Timeframe configurations
# Format: (label, hours, bar_interval_hours)
# Bar interval chosen so total bars ≈ 365
TIMEFRAMES = {
    "12 hour": (12, 1),        # 12 bars at 1H
    "24 hour": (24, 1),        # 24 bars at 1H
    "48 hour": (48, 1),        # 48 bars at 1H
    "3 day": (72, 1),          # 72 bars at 1H
    "1 week": (168, 1),        # 168 bars at 1H
    "2 week": (336, 1),        # 336 bars at 1H
    "1 month": (720, 2),       # 360 bars at 2H
    "3 month": (2160, 6),      # 360 bars at 6H
    "6 month": (4320, 12),     # 360 bars at 12H
    "1 year": (8760, 24),      # 365 bars at 24H (1D)
}


def resample_ohlc(df, interval_hours):
    """Resample OHLC data to larger intervals."""
    if interval_hours <= 1:
        return df
    
    rule = f'{interval_hours}h'
    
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
    
    total_hours, interval_hours = TIMEFRAMES[timeframe]
    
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
    
    # Fetch data - always fetch at 1H, then resample if needed
    end_date = datetime.now()
    start_date = end_date - timedelta(hours=total_hours + 48)  # Extra buffer
    
    # For longer timeframes, fetch daily data
    if interval_hours >= 24:
        df = yf.download(symbol, start=start_date, end=end_date, interval="1d", progress=False)
    else:
        df = yf.download(symbol, start=start_date, end=end_date, interval="1h", progress=False)
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # Handle multi-index
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # Ensure we have the required columns
    required_cols = ['Open', 'High', 'Low', 'Close']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")
    
    # Resample to target interval
    if interval_hours > 1 and interval_hours < 24:
        df = resample_ohlc(df, interval_hours)
    
    # Limit to target number of bars
    target_bars = int(total_hours / interval_hours)
    df = df.tail(target_bars)
    
    # Forward fill any gaps
    df = df.ffill()
    
    n_candles = len(df)
    if n_candles < 10:
        raise ValueError(f"Not enough data: only {n_candles} candles")
    
    timestamps = df.index
    
    # Get OHLCV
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
    
    # Track all liquidation events: (start_candle, end_candle, bucket, strength)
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
        # Spread across a few buckets for visibility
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
    
    return {
        'heatmap': heatmap,
        'price_levels': price_levels,
        'timestamps': timestamps,
        'ohlc': df[['Open', 'High', 'Low', 'Close']],
        'current_price': current_price,
        'long_zone': long_zone,
        'short_zone': short_zone,
        'interval': f"{interval_hours}H" if interval_hours < 24 else "1D",
        'n_bars': n_candles,
    }


if __name__ == "__main__":
    for tf in TIMEFRAMES.keys():
        try:
            data = calculate_liquidation_heatmap("BTC-USD", timeframe=tf)
            print(f"{tf}: {data['n_bars']} bars at {data['interval']}")
        except Exception as e:
            print(f"{tf}: ERROR - {e}")