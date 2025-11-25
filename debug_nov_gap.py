import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone

def inspect_gap():
    symbol = "BTC-USD"
    # Target range: Nov 15 to Nov 25 to cover the gap
    end_date = datetime(2024, 11, 25, tzinfo=timezone.utc)
    start_date = datetime(2024, 11, 15, tzinfo=timezone.utc)
    
    print(f"Fetching data for {symbol} from {start_date} to {end_date}...")
    
    # Use 1h interval as per 1-month timeframe logic
    df = yf.download(
        symbol, 
        start=start_date, 
        end=end_date, 
        interval="1h", 
        progress=False,
        auto_adjust=True
    )
    
    # Handle multi-index
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
        
    # Normalize index
    if df.index.tz is None:
        df.index = df.index.tz_localize('UTC')
    else:
        df.index = df.index.tz_convert('UTC')
        
    print("\nRaw Data around gap:")
    print(df['Close'].resample('1D').count())
    
    print("\nDetailed check for Nov 17-21:")
    gap_df = df[(df.index >= "2024-11-17") & (df.index <= "2024-11-22")]
    print(gap_df[['Close']])
    
    # Simulate the logic in liquidation_heatmap.py
    print("\n--- Simulating Logic ---")
    
    # 1. Resample to 2H (for 1 month timeframe)
    rule = '2h'
    resampled = df.resample(rule).agg({
        'Open': 'first',
        'High': 'max',
        'Low': 'min',
        'Close': 'last',
    }).dropna()
    
    print(f"\nResampled to {rule}:")
    print(resampled['Close'].tail(20))
    
    # 2. Infer freq
    freq = pd.infer_freq(resampled.index)
    print(f"\nInferred Frequency: {freq}")
    
    if freq is None:
        diffs = pd.Series(resampled.index).diff().dropna()
        median_diff = diffs.median()
        seconds = median_diff.total_seconds()
        hours = round(seconds / 3600)
        freq = f"{hours}h"
        print(f"Estimated Frequency: {freq}")
        
    # 3. Reindex
    full_index = pd.date_range(start=resampled.index[0], end=resampled.index[-1], freq=freq)
    print(f"\nFull Index Length: {len(full_index)}")
    print(f"Resampled Length: {len(resampled)}")
    
    reindexed = resampled.reindex(full_index)
    print("\nReindexed (before fill) around gap:")
    print(reindexed.loc["2024-11-17":"2024-11-22"]['Close'])
    
    filled = reindexed.ffill().bfill()
    print("\nFilled (after ffill) around gap:")
    print(filled.loc["2024-11-17":"2024-11-22"]['Close'])

if __name__ == "__main__":
    inspect_gap()
