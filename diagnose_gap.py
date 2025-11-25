
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone

# Copy of the functions from liquidation_heatmap.py
TIMEFRAMES = {
    "3 month": (2160, "1h", 720),
}

def resample_ohlc(df, target_interval_hours):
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

def diagnose():
    symbol = "BTC-USD"
    timeframe = "3 month"
    total_hours, yf_interval, expected_bars = TIMEFRAMES[timeframe]
    
    print(f"Fetching data for {timeframe}...")
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(hours=total_hours + 48)
    
    df = yf.download(
        symbol, 
        start=start_date, 
        end=end_date, 
        interval=yf_interval, 
        progress=False,
        auto_adjust=True
    )
    
    # Handle multi-index
    if isinstance(df.columns, pd.MultiIndex):
        try:
            if symbol in df.columns.get_level_values(1):
                df = df.xs(symbol, axis=1, level=1)
            else:
                df.columns = df.columns.get_level_values(0)
        except:
            df.columns = df.columns.get_level_values(0)
            
    # Normalize index
    if df.index.tz is None:
        df.index = df.index.tz_localize('UTC')
    else:
        df.index = df.index.tz_convert('UTC')
        
    print(f"Initial data shape: {df.shape}")
    
    # Resample
    df = resample_ohlc(df, 6)
    print(f"Resampled shape: {df.shape}")
    
    # Reindex logic
    if len(df) > 1:
        freq = pd.infer_freq(df.index)
        if freq is None:
            diffs = pd.Series(df.index).diff().dropna()
            median_diff = diffs.median()
            seconds = median_diff.total_seconds()
            if seconds >= 3600:
                hours = round(seconds / 3600)
                freq = f"{hours}h"
            else:
                minutes = round(seconds / 60)
                freq = f"{minutes}min"
        
        print(f"Detected frequency: {freq}")
        full_index = pd.date_range(start=df.index[0], end=df.index[-1], freq=freq)
        print(f"Full index length: {len(full_index)}")
        
        df = df.reindex(full_index)
        
        # Check for NaNs before fill
        nans_before = df['Close'].isna().sum()
        print(f"NaNs before fill: {nans_before}")
        
        # USE UNBOUNDED FILL to handle large yfinance gaps
        df = df.ffill()
        df = df.bfill()
        
        nans_after = df['Close'].isna().sum()
        print(f"NaNs after fill: {nans_after}")
            
        df = df.dropna()
        
    print(f"Final shape: {df.shape}")
    
    # Check specific date range (Nov 16 - Nov 23 2025)
    print("\nChecking range Nov 16 - Nov 23:")
    mask = (df.index >= "2025-11-16") & (df.index <= "2025-11-24")
    gap_df = df[mask]
    print(gap_df)
    
    if gap_df.empty:
        print("NO DATA for Nov 16-23!")
    else:
        print(f"Found {len(gap_df)} rows in gap.")
        
        # Simulate logic for these rows
        closes = df['Close'].values
        lows = df['Low'].values
        highs = df['High'].values
        
        price_min = np.nanmin(lows) * 0.90
        price_max = np.nanmax(highs) * 1.10
        print(f"\nPrice Min: {price_min}, Price Max: {price_max}")
        
        # Find indices
        indices = np.where(mask)[0]
        n = len(df)
        
        print("\nSimulating logic for gap rows:")
        for i in indices:
            close = closes[i]
            date = df.index[i]
            
            # Check one leverage (e.g. 50x)
            lev = 50
            long_liq = close * (1 - 1/lev)
            
            in_bounds = price_min <= long_liq <= price_max
            
            if not in_bounds:
                 print(f"{date}: Out of bounds! Liq: {long_liq:.2f} Range: [{price_min:.2f}, {price_max:.2f}]")
            
            # Check if it terminates immediately
            end_c = n
            for j in range(i + 1, n):
                if lows[j] <= long_liq:
                    end_c = j
                    break
            
            duration = end_c - i
            if duration <= 1:
                print(f"{date}: Terminated immediately at {end_c} (Low: {lows[end_c] if end_c < n else 'N/A'})")

if __name__ == "__main__":
    diagnose()
