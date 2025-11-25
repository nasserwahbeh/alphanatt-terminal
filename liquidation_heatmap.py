"""
Liquidation Heatmap Indicator
Based on CoinGlass Model 2 methodology - calculates all leverage levels

Liquidation Formula:
- LONG: Liquidation Price = Entry Price × (1 - 1/Leverage)
- SHORT: Liquidation Price = Entry Price × (1 + 1/Leverage)

The heatmap estimates where liquidations would cluster based on:
1. Historical price action (where positions were likely opened)
2. Common leverage levels used by traders
3. Aggregation of liquidation levels into price buckets
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


def calculate_liquidation_levels(
    symbol: str = "BTC-USD",
    days: int = 30,
    leverage_levels: list = None,
    price_buckets: int = 100,
    volume_weight: bool = True
) -> dict:
    """
    Calculate liquidation heatmap data for a given symbol.
    
    Parameters:
    -----------
    symbol : str
        Yahoo Finance ticker symbol (e.g., "BTC-USD", "ETH-USD")
    days : int
        Number of days of historical data to analyze
    leverage_levels : list
        List of leverage levels to calculate (Model 2 uses all levels)
    price_buckets : int
        Number of price levels to bucket liquidations into
    volume_weight : bool
        Whether to weight liquidation levels by volume
        
    Returns:
    --------
    dict with keys:
        - 'heatmap_data': 2D numpy array (time x price)
        - 'price_levels': array of price levels
        - 'timestamps': array of timestamps
        - 'ohlcv': DataFrame with OHLCV data
        - 'current_price': latest price
        - 'liquidation_zones': dict with key zones
    """
    
    # Default leverage levels for Model 2 (all common levels)
    if leverage_levels is None:
        leverage_levels = [2, 3, 5, 10, 15, 20, 25, 50, 75, 100, 125]
    
    # Fetch data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days + 10)  # Extra buffer
    
    df = yf.download(symbol, start=start_date, end=end_date, interval="1h", progress=False)
    
    if df.empty:
        # Try daily if hourly fails
        df = yf.download(symbol, start=start_date, end=end_date, interval="1d", progress=False)
    
    if df.empty:
        raise ValueError(f"Could not fetch data for {symbol}")
    
    # Handle multi-index columns from yfinance
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    df = df.tail(days * 24) if len(df) > days * 24 else df  # Limit to requested days
    
    close_prices = df['Close'].values
    volumes = df['Volume'].values if 'Volume' in df.columns else np.ones(len(df))
    timestamps = df.index
    
    current_price = close_prices[-1]
    
    # Define price range for heatmap
    price_min = close_prices.min() * 0.85
    price_max = close_prices.max() * 1.15
    price_levels = np.linspace(price_min, price_max, price_buckets)
    price_step = price_levels[1] - price_levels[0]
    
    # Initialize heatmap matrix
    heatmap = np.zeros((len(timestamps), price_buckets))
    
    # Calculate liquidation levels for each candle
    for i, (entry_price, volume) in enumerate(zip(close_prices, volumes)):
        weight = np.log1p(volume) if volume_weight and volume > 0 else 1.0
        
        for leverage in leverage_levels:
            # Long liquidation (price drops)
            long_liq_price = entry_price * (1 - 1/leverage)
            
            # Short liquidation (price rises)
            short_liq_price = entry_price * (1 + 1/leverage)
            
            # Leverage weight (higher leverage = more positions, but less margin)
            # Model 2 weights all leverage equally for long-term view
            lev_weight = 1.0
            
            # Add to heatmap buckets
            for liq_price in [long_liq_price, short_liq_price]:
                if price_min <= liq_price <= price_max:
                    bucket_idx = int((liq_price - price_min) / price_step)
                    bucket_idx = min(bucket_idx, price_buckets - 1)
                    
                    # Accumulate with gaussian spread for smoother heatmap
                    spread = 3  # Spread across nearby buckets
                    for offset in range(-spread, spread + 1):
                        adj_idx = bucket_idx + offset
                        if 0 <= adj_idx < price_buckets:
                            gaussian_weight = np.exp(-0.5 * (offset / (spread/2))**2)
                            heatmap[i, adj_idx] += weight * lev_weight * gaussian_weight
    
    # Apply cumulative sum with decay for "liquidation buildup" effect
    decay_factor = 0.98
    cumulative_heatmap = np.zeros_like(heatmap)
    cumulative_heatmap[0] = heatmap[0]
    
    for i in range(1, len(heatmap)):
        # Decay previous levels, add new ones
        cumulative_heatmap[i] = cumulative_heatmap[i-1] * decay_factor + heatmap[i]
        
        # Remove liquidations that have been "hit" by price
        current_bucket = int((close_prices[i] - price_min) / price_step)
        current_bucket = min(max(current_bucket, 0), price_buckets - 1)
        
        # Clear liquidations within ±2% of current price (they've been triggered)
        clear_range = int(price_buckets * 0.02)
        for j in range(max(0, current_bucket - clear_range), 
                       min(price_buckets, current_bucket + clear_range)):
            cumulative_heatmap[i, j] *= 0.3  # Reduce but don't fully clear
    
    # Normalize heatmap
    if cumulative_heatmap.max() > 0:
        cumulative_heatmap = cumulative_heatmap / cumulative_heatmap.max()
    
    # Find key liquidation zones (highest concentration areas)
    final_row = cumulative_heatmap[-1]
    
    # Find peaks above current price (short liquidations)
    above_current = int((current_price - price_min) / price_step)
    below_current = above_current
    
    short_liq_zone = None
    long_liq_zone = None
    
    if above_current < price_buckets - 1:
        above_prices = price_levels[above_current:]
        above_values = final_row[above_current:]
        if len(above_values) > 0 and above_values.max() > 0.3:
            peak_idx = np.argmax(above_values)
            short_liq_zone = {
                'price': above_prices[peak_idx],
                'intensity': above_values[peak_idx],
                'type': 'SHORT'
            }
    
    if below_current > 0:
        below_prices = price_levels[:below_current]
        below_values = final_row[:below_current]
        if len(below_values) > 0 and below_values.max() > 0.3:
            peak_idx = np.argmax(below_values)
            long_liq_zone = {
                'price': below_prices[peak_idx],
                'intensity': below_values[peak_idx],
                'type': 'LONG'
            }
    
    return {
        'heatmap_data': cumulative_heatmap,
        'price_levels': price_levels,
        'timestamps': timestamps,
        'ohlcv': df,
        'current_price': current_price,
        'liquidation_zones': {
            'short': short_liq_zone,
            'long': long_liq_zone
        }
    }


def get_liquidation_summary(data: dict) -> dict:
    """
    Get a summary of liquidation levels for display.
    """
    current = data['current_price']
    zones = data['liquidation_zones']
    
    summary = {
        'current_price': current,
        'short_liq_price': None,
        'short_liq_pct': None,
        'long_liq_price': None,
        'long_liq_pct': None,
    }
    
    if zones['short']:
        summary['short_liq_price'] = zones['short']['price']
        summary['short_liq_pct'] = ((zones['short']['price'] - current) / current) * 100
        
    if zones['long']:
        summary['long_liq_price'] = zones['long']['price']
        summary['long_liq_pct'] = ((current - zones['long']['price']) / current) * 100
    
    return summary


# Quick test
if __name__ == "__main__":
    data = calculate_liquidation_levels("BTC-USD", days=14)
    summary = get_liquidation_summary(data)
    print(f"Current Price: ${summary['current_price']:,.2f}")
    if summary['short_liq_price']:
        print(f"Short Liq Zone: ${summary['short_liq_price']:,.2f} (+{summary['short_liq_pct']:.1f}%)")
    if summary['long_liq_price']:
        print(f"Long Liq Zone: ${summary['long_liq_price']:,.2f} (-{summary['long_liq_pct']:.1f}%)")