import numpy as np
import pandas as pd
import pandas_ta as ta
from tqdm import tqdm
import warnings
import time
from datetime import datetime, timedelta, timezone
import io
import requests
import os
import base64
import json
from dotenv import load_dotenv

load_dotenv()

warnings.filterwarnings("ignore")

# --- CONFIGURATION ---
CSV_FILENAME = "backtest_results.csv"
DOWNLOAD_START_DATE = "2019-06-01"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo/export?format=csv"

# Binance symbols (Tradable Assets)
BINANCE_ASSETS = {
    "BTC": "BTC/USDT",
    "ETH": "ETH/USDT",
    "SOL": "SOL/USDT",
    "XRP": "XRP/USDT",
    "BNB": "BNB/USDT",
    "DOGE": "DOGE/USDT",
    "ADA": "ADA/USDT",
    "LINK": "LINK/USDT",
    "HYPE": "HYPE/USDT",
    "SUI": "SUI/USDT",
}

# Bybit for XAUT (has XAUT/USDT)
BYBIT_ASSETS = {
    "GOLD": "XAUT/USDT",
}

ALL_ASSETS = {**BINANCE_ASSETS, **BYBIT_ASSETS}

# --- PARAMETERS ---
HURST_LENGTH = 20
MOMENTUM_LENGTH = 14    
LOOKBACK = 50
SMOOTHING = 1
LAG_GAMMA = 0.5
LAG_ADAPTIVE = 20

def fetch_all_data():
    """Fetch ALL data from the single Google Sheet CSV."""
    print(f"Fetching data from Google Sheets...")
    try:
        # 1. Read CSV
        df = pd.read_csv(SHEET_URL)
        
        # 2. Rename columns to match system expectations (lowercase -> UPPERCASE)
        rename_map = {
            'time': 'timestamp',
            'total': 'TOTAL',
            'gold': 'GOLD',
            'btc': 'BTC',
            'eth': 'ETH',
            'sol': 'SOL',
            'xrp': 'XRP',
            'bnb': 'BNB',
            'doge': 'DOGE',
            'ada': 'ADA',
            'link': 'LINK',
            'hype': 'HYPE',
            'sui': 'SUI'
        }
        df.rename(columns=rename_map, inplace=True)
        
        # 3. Process Timestamp
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize()
        df.index = df.index.tz_localize(None)
        
        # 4. Handle duplicates
        df = df[~df.index.duplicated(keep='last')]
        
        # 5. Ensure all expected columns exist
        print(f"    Columns found: {df.columns.tolist()}")
        
        return df
        
    except Exception as e:
        print(f"    CRITICAL ERROR fetching data: {e}")
        return pd.DataFrame()

def calc_laguerre_adaptive(close_series):
    prices = close_series.values
    n = len(prices)
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    error_cov = 1.0
    
    rolling_std = close_series.rolling(LAG_ADAPTIVE).std().values
    with np.errstate(divide='ignore', invalid='ignore'):
        volatility = np.nan_to_num(rolling_std / prices)

    for i in range(1, n):
        p = prices[i]
        L0[i] = (1 - LAG_GAMMA) * p + LAG_GAMMA * L0[i-1]
        L1[i] = -LAG_GAMMA * L0[i] + L0[i-1] + LAG_GAMMA * L1[i-1]
        L2[i] = -LAG_GAMMA * L1[i] + L1[i-1] + LAG_GAMMA * L2[i-1]
        L3[i] = -LAG_GAMMA * L2[i] + L2[i-1] + LAG_GAMMA * L3[i-1]
        lag = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        prev_est = estimate[i-1] if i > 1 else lag
        pred_err = error_cov + 0.25 
        kg = pred_err / (pred_err + 0.5)
        estimate[i] = prev_est + kg * (lag - prev_est)
        error_cov = (1 - kg) * pred_err
        
        ad_gamma = LAG_GAMMA * (1 + volatility[i] * 10)
        ad_gamma = min(0.99, max(0.1, ad_gamma))
        L0_a[i] = (1 - ad_gamma) * p + ad_gamma * L0_a[i-1]
        L1_a[i] = -ad_gamma * L0_a[i] + L0_a[i-1] + ad_gamma * L1_a[i-1]
        L2_a[i] = -ad_gamma * L1_a[i] + L1_a[i-1] + ad_gamma * L2_a[i-1]
        L3_a[i] = -ad_gamma * L2_a[i] + L2_a[i-1] + ad_gamma * L3_a[i-1]
        
        final_filter[i] = (estimate[i] + (L0_a[i] + 2*L1_a[i] + 2*L2_a[i] + L3_a[i])/6) / 2
        
    ff = pd.Series(final_filter, index=close_series.index)
    smoothed = ta.ema(ff, length=3)
    
    filter_trend = smoothed > (smoothed.shift(1) + 0.001)
    price_trend = (close_series > smoothed) & (close_series.shift(1) > smoothed.shift(1))
    return (filter_trend & price_trend).astype(int)

def calculate_hurst_oscillator(series):
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    
    for scale in range(2, 11):
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(HURST_LENGTH).mean()
        stdev_val = series.rolling(scale).std()
        
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        
        rolling_hurst_sum += val.fillna(0)
        
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    momentum = ta.roc(series, length=MOMENTUM_LENGTH)
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(LOOKBACK).max()
    lowest = adj_momentum.rolling(LOOKBACK).min()
    div = highest - lowest
    div = div.replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    return ta.ema(normalized, length=SMOOTHING)

def get_binary_trend(series):
    return (calculate_hurst_oscillator(series) > 0).astype(int)

def update_github_file(file_path, content_str):
    """Updates a file on GitHub using the API."""
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("WARNING: No GITHUB_TOKEN found. Cannot push to GitHub.")
        return

    repo = "nasserwahbeh/alphanatt-terminal"
    path = file_path
    url = f"https://api.github.com/repos/{repo}/contents/{path}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

    # 1. Get current SHA
    r = requests.get(url, headers=headers)
    if r.status_code != 200:
        print(f"Error fetching file info: {r.status_code} {r.text}")
        return
    sha = r.json().get("sha")

    # 2. Prepare payload
    content_b64 = base64.b64encode(content_str.encode("utf-8")).decode("utf-8")
    data = {
        "message": f"Auto-update {file_path}",
        "content": content_b64,
        "sha": sha,
        "branch": "main"
    }

    # 3. Push update
    r = requests.put(url, headers=headers, json=data)
    if r.status_code == 200:
        print(f"Successfully pushed {file_path} to GitHub.")
    else:
        print(f"Error pushing to GitHub: {r.status_code} {r.text}")

def run_update():
    now_utc = datetime.now(timezone.utc)
    today_utc = now_utc.date()
    yesterday_utc = today_utc - timedelta(days=1)
    
    print(f"[{now_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC] Starting Daily Update")
    print(f"Today: {today_utc}, Yesterday (last confirmed): {yesterday_utc}")
    
    # 1. Fetch Data
    df_close = fetch_all_data()
    if df_close.empty:
        print("ERROR: No data!")
        return
        
    # Check if TOTAL is present
    if "TOTAL" not in df_close.columns:
        print("ERROR: TOTAL market cap data missing from DataFrame. Cannot calculate Market Risk.")
        return

    print(f"\nData: {df_close.shape}")
    print(f"Raw range: {df_close.index[0].date()} to {df_close.index[-1].date()}")
    
    # 2. Create complete date index up to TODAY
    full_range = pd.date_range(start=df_close.index[0], end=today_utc, freq='D')
    df_close = df_close.reindex(full_range).ffill()
    
    print(f"After fill: {df_close.index[0].date()} to {df_close.index[-1].date()}")
    
    aligned = df_close[df_close.index >= DOWNLOAD_START_DATE].copy()
    crypto_cols = [c for c in aligned.columns if c != "GOLD" and c != "TOTAL" and c in ALL_ASSETS]
    
    print(f"\nCrypto columns: {crypto_cols}")
    
    # 3. Calculate Indicators
    print("\nCalculating indicators...")
    
    # --- CHANGED: Use TOTAL for Market Laguerre instead of BTC ---
    print("Calculating Market Risk using TOTAL Market Cap...")
    market_laguerre = calc_laguerre_adaptive(aligned["TOTAL"])
    market_risk_on = (market_laguerre > 0)
    
    asset_trends = {col: get_binary_trend(aligned[col]) for col in crypto_cols}
    
    # Gold indicator
    if "GOLD" in aligned.columns:
        gold_series = aligned["GOLD"]
        first_valid = gold_series.first_valid_index()
        if first_valid is not None:
            gold_valid = gold_series.loc[first_valid:].ffill()
            gold_lag_valid = calc_laguerre_adaptive(gold_valid)
            gold_laguerre = pd.Series(0, index=aligned.index)
            gold_laguerre.loc[first_valid:] = gold_lag_valid.values
        else:
            gold_laguerre = pd.Series(0, index=aligned.index)
    else:
        print("WARNING: No GOLD data!")
        gold_laguerre = pd.Series(0, index=aligned.index)

    # 4. Pair Scores
    print("Calculating pair scores...")
    pair_scores = {a: pd.Series(0.0, index=aligned.index) for a in crypto_cols}
    for a in tqdm(crypto_cols, desc="Pairs"):
        for b in crypto_cols:
            if a != b:
                ratio = aligned[a] / aligned[b]
                pair_scores[a] += calculate_hurst_oscillator(ratio).fillna(0)
    scores_df = pd.DataFrame(pair_scores)

    # 5. Simulation
    print("\nRunning simulation...")
    
    dates = aligned.index
    BUFFER = LOOKBACK + HURST_LENGTH + 20
    
    risk_on_arr = market_risk_on.values
    gold_lag_arr = gold_laguerre.values
    price = {c: aligned[c].values for c in aligned.columns}
    trend = {c: asset_trends[c].values for c in crypto_cols}
    score = {c: scores_df[c].values for c in crypto_cols}
    
    equity = 1.0
    btc_eq = 1.0
    prev_hold = None 
    
    rows = []
    
    for i in tqdm(range(len(dates)), desc="Sim"):
        # Need i >= 2 to calculate returns (need i-1 and i-2)
        # Need i-1 >= BUFFER to have valid indicators at i-1
        if i < 2 or (i - 1) < BUFFER:
            rows.append({
                'Date': dates[i],
                'System_Equity': 1.0,
                'BTC_Equity': 1.0,
                'State': 'WARMUP'
            })
            continue
        
        # EQUITY Calculation
        if prev_hold is not None:
            p1 = price[prev_hold][i-1] 
            p2 = price[prev_hold][i-2] 
            if p2 > 0 and not np.isnan(p1) and not np.isnan(p2):
                ret = (p1 - p2) / p2
                equity *= (1 + ret)
        
        # BTC benchmark
        if "BTC" in price:
            bp1 = price["BTC"][i-1]
            bp2 = price["BTC"][i-2]
            if bp2 > 0 and not np.isnan(bp1) and not np.isnan(bp2):
                btc_eq *= (1 + (bp1 - bp2) / bp2)
        
        # SIGNAL GENERATION (Using i-1 data)
        valid_assets = []
        for a in crypto_cols:
            if i - 1 >= 2:
                p_now = price[a][i-1]
                p_ago = price[a][i-1-2]
                if not np.isnan(p_now) and not np.isnan(p_ago):
                    valid_assets.append(a)
        
        if len(valid_assets) < 2:
            rows.append({
                'Date': dates[i],
                'System_Equity': equity,
                'BTC_Equity': btc_eq,
                'State': 'WAIT'
            })
            prev_hold = None
            continue
        
        curr_scores = {a: score[a][i-1] for a in valid_assets}
        sorted_assets = sorted(curr_scores.keys(), key=lambda x: curr_scores[x], reverse=True)
        
        risk_on = risk_on_arr[i-1]
        
        gold_val = price["GOLD"][i-1] if "GOLD" in price else np.nan
        gold_up = (gold_lag_arr[i-1] == 1) if not np.isnan(gold_val) else False
        
        signal = "CASH"
        hold_today = None
        
        # --- STRATEGY LOGIC ---
        # OPTION B: Skip Top Scorer, Pick first in uptrend
        candidates = sorted_assets[1:] 
        if risk_on and len(candidates) > 0:
            for asset in candidates:
                if trend[asset][i-1] == 1:
                    signal = asset
                    hold_today = asset
                    break
        
        if (signal == "CASH" or signal =="GOLD") and gold_up:
            signal = "GOLD"
            hold_today = "GOLD"
        
        rows.append({
            'Date': dates[i],
            'System_Equity': equity,
            'BTC_Equity': btc_eq,
            'State': signal
        })
        
        prev_hold = hold_today

    # 6. Export
    export_df = pd.DataFrame(rows)
    export_df.set_index('Date', inplace=True)
    export_df.to_csv(CSV_FILENAME)
    
    # Stats
    states = export_df['State'].value_counts()
    print(f"\n--- Allocation Summary ---")
    for state, count in states.items():
        print(f"  {state}: {count}")
    
    print(f"\n--- Last 10 rows ---")
    print(export_df.tail(10))
    
    # Verification
    print(f"\n--- Verification ---")
    print(f"Today (UTC):       {today_utc}")
    print(f"CSV ends at:       {export_df.index[-1].date()}")
    print(f"Today's signal:    {export_df['State'].iloc[-1]}")
    print(f"Signal uses data from: {yesterday_utc} (confirmed)")
    
    # --- PUSH TO GITHUB ---
    print("\nPushing updated CSV to GitHub...")
    csv_content = export_df.to_csv()
    update_github_file(CSV_FILENAME, csv_content)

if __name__ == "__main__":
    run_update()