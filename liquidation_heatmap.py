"""
Liquidation Heatmap - CoinGlass Model 2 Style
Horizontal streaming bands that accumulate over time
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


def calculate_liquidation_heatmap(
    symbol: str = "BTC-USD",
    days: int = 30,
    price_buckets: int = 150,
) -> dict:
    """
    Calculate liquidation heatmap with CoinGlass Model 2 style.
    Creates horizontal streaming bands that accumulate over time.
    """
    
    # Leverage levels (Model 2 = all levels)
    leverage_levels = [2, 3, 5, 10, 15, 20, 25, 50, 75, 100, 125]
    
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
    opens = df['Open'].values
    highs = df['High'].values
    lows = df['Low'].values
    closes = df['Close'].values
    volumes = df['Volume'].values if 'Volume' in df.columns else np.ones(n_candles)
    
    current_price = closes[-1]
    
    # Define price range (wider range like CoinGlass)
    price_min = lows.min() * 0.80
    price_max = highs.max() * 1.20
    price_levels = np.linspace(price_min, price_max, price_buckets)
    price_step = price_levels[1] - price_levels[0]
    
    # Initialize heatmap - this will store CUMULATIVE liquidation levels
    heatmap = np.zeros((n_candles, price_buckets))
    
    # Track active liquidation levels
    # Each entry: (price_bucket, remaining_strength)
    active_longs = {}  # bucket_idx -> strength (liquidations below entry)
    active_shorts = {}  # bucket_idx -> strength (liquidations above entry)
    
    for i in range(n_candles):
        entry_price = closes[i]
        candle_high = highs[i]
        candle_low = lows[i]
        vol = np.log1p(volumes[i]) if volumes[i] > 0 else 1.0
        
        # Calculate liquidation levels for positions opened at this candle
        for leverage in leverage_levels:
            # Weight: higher leverage = more positions but less margin
            # Model 2 weights them relatively equally
            lev_weight = 1.0 / np.sqrt(leverage)  # Slight decrease for higher lev
            
            # Long liquidation (below entry)
            long_liq = entry_price * (1 - 1/leverage)
            # Short liquidation (above entry)  
            short_liq = entry_price * (1 + 1/leverage)
            
            strength = vol * lev_weight
            
            # Add to active liquidations
            if price_min <= long_liq <= price_max:
                bucket = int((long_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                if bucket not in active_longs:
                    active_longs[bucket] = 0
                active_longs[bucket] += strength
            
            if price_min <= short_liq <= price_max:
                bucket = int((short_liq - price_min) / price_step)
                bucket = min(max(bucket, 0), price_buckets - 1)
                if bucket not in active_shorts:
                    active_shorts[bucket] = 0
                active_shorts[bucket] += strength
        
        # Clear liquidations that price has crossed
        current_bucket_low = int((candle_low - price_min) / price_step)
        current_bucket_high = int((candle_high - price_min) / price_step)
        current_bucket_low = min(max(current_bucket_low, 0), price_buckets - 1)
        current_bucket_high = min(max(current_bucket_high, 0), price_buckets - 1)
        
        # Long liquidations triggered (price went down through them)
        buckets_to_clear = []
        for bucket in active_longs:
            if bucket >= current_bucket_low and bucket <= current_bucket_high:
                buckets_to_clear.append(bucket)
        for bucket in buckets_to_clear:
            active_longs[bucket] *= 0.1  # Reduce significantly but leave trace
        
        # Short liquidations triggered (price went up through them)
        buckets_to_clear = []
        for bucket in active_shorts:
            if bucket >= current_bucket_low and bucket <= current_bucket_high:
                buckets_to_clear.append(bucket)
        for bucket in buckets_to_clear:
            active_shorts[bucket] *= 0.1
        
        # Write current state to heatmap row
        for bucket, strength in active_longs.items():
            heatmap[i, bucket] += strength
        for bucket, strength in active_shorts.items():
            heatmap[i, bucket] += strength
        
        # Apply slight decay to simulate positions closing
        for bucket in list(active_longs.keys()):
            active_longs[bucket] *= 0.995
            if active_longs[bucket] < 0.01:
                del active_longs[bucket]
        for bucket in list(active_shorts.keys()):
            active_shorts[bucket] *= 0.995
            if active_shorts[bucket] < 0.01:
                del active_shorts[bucket]
    
    # Normalize
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max()
    
    # Apply horizontal smoothing (makes the bands more continuous)
    # Simple moving average smoothing without scipy
    def smooth_2d(arr, kernel_h=3, kernel_v=2):
        result = arr.copy()
        # Horizontal smoothing
        for i in range(kernel_h, arr.shape[0] - kernel_h):
            result[i, :] = np.mean(arr[i-kernel_h:i+kernel_h+1, :], axis=0)
        # Vertical smoothing
        for j in range(kernel_v, arr.shape[1] - kernel_v):
            result[:, j] = np.mean(result[:, j-kernel_v:j+kernel_v+1], axis=1)
        return result
    
    heatmap = smooth_2d(heatmap, kernel_h=3, kernel_v=1)
    
    # Re-normalize after smoothing
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max()
    
    # Find liquidation zones
    final_col = heatmap[-1, :]
    current_bucket = int((current_price - price_min) / price_step)
    
    # Long zone (below current price)
    long_zone = None
    if current_bucket > 10:
        below = final_col[:current_bucket]
        if below.max() > 0.2:
            peak_idx = np.argmax(below)
            long_zone = {
                'price': price_levels[peak_idx],
                'intensity': below[peak_idx]
            }
    
    # Short zone (above current price)
    short_zone = None
    if current_bucket < price_buckets - 10:
        above = final_col[current_bucket:]
        if above.max() > 0.2:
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
    }


if __name__ == "__main__":
    data = calculate_liquidation_heatmap("BTC-USD", days=30)
    print(f"Heatmap shape: {data['heatmap'].shape}")
    print(f"Current: ${data['current_price']:,.2f}")
    if data['long_zone']:
        print(f"Long zone: ${data['long_zone']['price']:,.0f}")
    if data['short_zone']:
        print(f"Short zone: ${data['short_zone']['price']:,.0f}")