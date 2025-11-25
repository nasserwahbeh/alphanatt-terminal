"""
Liquidation Heatmap - CoinGlass Model 2 Style
Sharp horizontal bands that stream to the right until price crosses them
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


def calculate_liquidation_heatmap(
    symbol: str = "BTC-USD",
    days: int = 30,
    price_buckets: int = 200,
) -> dict:
    """
    Calculate liquidation heatmap with CoinGlass Model 2 style.
    Sharp horizontal bands that persist until price crosses them.
    """
    
    # Leverage levels (Model 2 = all levels, weighted)
    leverage_configs = [
        (2, 0.05),    # 2x - very few people use this
        (3, 0.08),
        (5, 0.15),
        (10, 0.25),   # 10x - popular
        (15, 0.20),
        (20, 0.25),   # 20x - very popular
        (25, 0.30),   # 25x - popular
        (50, 0.35),   # 50x - popular for degens
        (75, 0.20),
        (100, 0.25),  # 100x - popular max leverage
        (125, 0.15),
    ]
    
    # Fetch hourly data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days + 5)
    
    df = yf.download(symbol, start=start_date, end=end_date, interval="1h", progress=False)
    
    if df.empty or len(df) < 50:
        df = yf.download(symbol, start=start_date, end=end_date, interval="1d", progress=False)
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # Handle multi-index
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    # Limit data
    max_candles = days * 24
    df = df.tail(max_candles) if len(df) > max_candles else df
    
    n_candles = len(df)
    timestamps = df.index
    
    # Get OHLCV
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    
    current_price = closes[-1]
    
    # Define price range - tighter around actual price action
    price_min = lows.min() * 0.90
    price_max = highs.max() * 1.10
    price_levels = np.linspace(price_min, price_max, price_buckets)
    price_step = price_levels[1] - price_levels[0]
    
    # Initialize heatmap
    heatmap = np.zeros((n_candles, price_buckets))
    
    # Track liquidation levels that are "active" (haven't been hit by price yet)
    # Structure: list of (bucket_idx, strength, start_candle)
    active_liquidations = []
    
    for i in range(n_candles):
        candle_close = closes[i]
        candle_high = highs[i]
        candle_low = lows[i]
        
        # Add new liquidation levels based on positions opened at this candle
        for leverage, weight in leverage_configs:
            # Long liquidation (below entry price)
            long_liq = candle_close * (1 - 1/leverage)
            # Short liquidation (above entry price)
            short_liq = candle_close * (1 + 1/leverage)
            
            # Add long liquidation level
            if price_min <= long_liq <= price_max:
                bucket = int((long_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                active_liquidations.append({
                    'bucket': bucket,
                    'strength': weight,
                    'start': i,
                    'type': 'long'
                })
            
            # Add short liquidation level
            if price_min <= short_liq <= price_max:
                bucket = int((short_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                active_liquidations.append({
                    'bucket': bucket,
                    'strength': weight,
                    'start': i,
                    'type': 'short'
                })
        
        # Check which liquidations have been triggered by price crossing them
        surviving = []
        for liq in active_liquidations:
            bucket_price = price_levels[liq['bucket']]
            
            # Check if price crossed this level
            triggered = False
            if liq['type'] == 'long' and candle_low <= bucket_price:
                triggered = True
            elif liq['type'] == 'short' and candle_high >= bucket_price:
                triggered = True
            
            if not triggered:
                surviving.append(liq)
        
        active_liquidations = surviving
        
        # Write active liquidations to heatmap
        # Each liquidation creates a horizontal band from its start to current candle
        for liq in active_liquidations:
            # Only draw from start candle to current
            bucket = liq['bucket']
            strength = liq['strength']
            
            # Accumulate strength at this bucket for current time
            heatmap[i, bucket] += strength
    
    # Now we need to create the "streaming" effect
    # Each liquidation should appear as a horizontal line from when it was created
    # until now (or until it was triggered)
    
    # Re-process to create proper horizontal bands
    heatmap_final = np.zeros((n_candles, price_buckets))
    
    # Track all liquidation events
    liq_events = []  # (start_candle, end_candle, bucket, strength)
    
    for i in range(n_candles):
        candle_close = closes[i]
        candle_high = highs[i]
        candle_low = lows[i]
        
        for leverage, weight in leverage_configs:
            # Long liquidation
            long_liq = candle_close * (1 - 1/leverage)
            if price_min <= long_liq <= price_max:
                bucket = int((long_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                
                # Find when this liquidation gets triggered
                end_candle = n_candles  # Default: never triggered
                for j in range(i + 1, n_candles):
                    if lows[j] <= long_liq:
                        end_candle = j
                        break
                
                liq_events.append((i, end_candle, bucket, weight))
            
            # Short liquidation
            short_liq = candle_close * (1 + 1/leverage)
            if price_min <= short_liq <= price_max:
                bucket = int((short_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                
                # Find when this liquidation gets triggered
                end_candle = n_candles
                for j in range(i + 1, n_candles):
                    if highs[j] >= short_liq:
                        end_candle = j
                        break
                
                liq_events.append((i, end_candle, bucket, weight))
    
    # Draw horizontal bands for each liquidation event
    for start, end, bucket, strength in liq_events:
        # Spread across a few buckets for visibility
        for b_offset in [-1, 0, 1]:
            b = bucket + b_offset
            if 0 <= b < price_buckets:
                # Strength decreases with offset
                s = strength if b_offset == 0 else strength * 0.5
                heatmap_final[start:end, b] += s
    
    # Apply decay - older liquidations fade slightly
    for i in range(n_candles):
        decay = 0.995 ** (n_candles - i)
        heatmap_final[i, :] *= (0.3 + 0.7 * decay)
    
    # Normalize
    if heatmap_final.max() > 0:
        heatmap_final = heatmap_final / heatmap_final.max()
    
    # Apply power transform for more contrast (make darks darker, brights brighter)
    heatmap_final = np.power(heatmap_final, 0.7)
    
    # Find liquidation zones (strongest current levels)
    final_col = heatmap_final[-1, :]
    current_bucket = int((current_price - price_min) / price_step)
    current_bucket = min(max(current_bucket, 0), price_buckets - 1)
    
    # Long zone (below current price)
    long_zone = None
    if current_bucket > 5:
        below = final_col[:current_bucket]
        if len(below) > 0 and below.max() > 0.1:
            peak_idx = np.argmax(below)
            long_zone = {
                'price': price_levels[peak_idx],
                'intensity': below[peak_idx]
            }
    
    # Short zone (above current price)
    short_zone = None
    if current_bucket < price_buckets - 5:
        above = final_col[current_bucket:]
        if len(above) > 0 and above.max() > 0.1:
            peak_idx = np.argmax(above) + current_bucket
            short_zone = {
                'price': price_levels[peak_idx],
                'intensity': final_col[peak_idx]
            }
    
    return {
        'heatmap': heatmap_final,
        'price_levels': price_levels,
        'timestamps': timestamps,
        'ohlc': df[['Open', 'High', 'Low', 'Close']],
        'current_price': current_price,
        'long_zone': long_zone,
        'short_zone': short_zone,
    }


if __name__ == "__main__":
    data = calculate_liquidation_heatmap("BTC-USD", days=30)
    print(f"Heatmap shape: {data['heatmap'].shape}")
    print(f"Current: ${data['current_price']:,.2f}")
    if data['long_zone']:
        print(f"Long zone: ${data['long_zone']['price']:,.0f}")
    if data['short_zone']:
        print(f"Short zone: ${data['short_zone']['price']:,.0f}")