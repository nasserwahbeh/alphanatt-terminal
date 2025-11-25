
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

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

def check_data(timeframe="3 month"):
    print(f"Checking timeframe: {timeframe}")
    TIMEFRAMES = {
        "3 month": (2160, "1h", 720),
    }
    
    if timeframe not in TIMEFRAMES:
        print("Timeframe not in test config")
        return

    total_hours, yf_interval, expected_bars = TIMEFRAMES[timeframe]
    
    end_date = datetime.now()
    start_date = end_date - timedelta(hours=total_hours + 48)
    
    print(f"Fetching {yf_interval} data from {start_date} to {end_date}")
    
    df = yf.download(
        "BTC-USD", 
        start=start_date, 
        end=end_date, 
        interval=yf_interval, 
        progress=False
    )
    
    print(f"Raw data shape: {df.shape}")
    print(f"Raw columns: {df.columns}")
    print("Last 5 rows raw:")
    print(df.tail())
    
    # Handle multi-index
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
        print(f"Columns after flattening: {df.columns}")
    
    # Resample
    if timeframe == "3 month":
        df = resample_ohlc(df, 6)
        print("Resampled to 6H")
        print(f"Resampled shape: {df.shape}")
        print("Last 5 rows resampled:")
        print(df.tail())

    # Reindexing logic
    if len(df) > 1:
        freq = pd.infer_freq(df.index)
        print(f"Inferred freq: {freq}")
        if freq is None:
            diffs = pd.Series(df.index).diff().dropna()
            median_diff = diffs.median()
            freq = median_diff
            print(f"Estimated freq: {freq}")
        
        full_index = pd.date_range(start=df.index[0], end=df.index[-1], freq=freq)
        print(f"Full index length: {len(full_index)}")
        
        df_reindexed = df.reindex(full_index)
        df_filled = df_reindexed.ffill().bfill()
        
        print("Last 10 rows after reindex and fill:")
        print(df_filled.tail(10))
        
        # Check for flat data at the end
        last_closes = df_filled['Close'].tail(10)
        if last_closes.nunique() == 1:
            print("WARNING: Last 10 closes are identical! Potential ffill issue.")

if __name__ == "__main__":
    check_data("3 month")
