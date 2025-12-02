import numpy as np
import pandas as pd
import pandas_ta as ta
import os
import requests
import base64
import json
from datetime import datetime, timedelta, timezone
from tqdm import tqdm
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START_DATE = "2019-06-01"
SIMULATION_START_DATE = "2020-01-01"
CSV_FILENAME = "backtest_results.csv"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo/export?format=csv"

# Trading System Parameters (Match Pine Script EXACTLY)
HURST_LENGTH = 20
MOMENTUM_LENGTH = 14
LOOKBACK = 50
SMOOTHING = 1
LAG_GAMMA = 0.5
LAG_ADAPTIVE = 20
NOISE_LEVEL = 0.5
THRESHOLD = 0.001

ALL_ASSETS = [
    "BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "HYPE", "SUI", "GOLD"
]

CRYPTO_ASSETS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "HYPE", "SUI"]

# ==========================================
# 2. DATA LOADING
# ==========================================

def fetch_all_data():
    """Fetch ALL data from the single Google Sheet CSV."""
    print(f"Fetching data from Google Sheets...", end=" ", flush=True)
    try:
        df = pd.read_csv(SHEET_URL)
        
        # Rename columns - IMPORTANT: Check if you have TOTALES or TOTAL
        # Pine uses CRYPTOCAP:TOTALES (excluding stablecoins)
        rename_map = {
            'time': 'timestamp',
            'totales': 'TOTALES',  # Make sure your CSV has TOTALES, not TOTAL!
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
        
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize()
        df.index = df.index.tz_localize(None)
        
        df = df[~df.index.duplicated(keep='last')]
        
        print(f"OK - Columns: {df.columns.tolist()}")
        
        return df
        
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        return pd.DataFrame()


# ==========================================
# 3. LAGUERRE FILTER (Match Pine EXACTLY)
# ==========================================

def calc_laguerre_adaptive(close_series):
    """
    Matches Pine Script Laguerre Filter with Adaptive Gamma EXACTLY.
    Returns: Series of 0/1 signals
    """
    prices = close_series.values
    n = len(prices)
    
    # Initialize arrays
    L0 = np.zeros(n)
    L1 = np.zeros(n)
    L2 = np.zeros(n)
    L3 = np.zeros(n)
    
    L0_a = np.zeros(n)
    L1_a = np.zeros(n)
    L2_a = np.zeros(n)
    L3_a = np.zeros(n)
    
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    
    # Kalman state
    error_cov = 1.0
    
    # Pre-calculate volatility: ta.stdev(close, adaptivePeriod) / close
    rolling_std = close_series.rolling(LAG_ADAPTIVE).std(ddof=0).values
    with np.errstate(divide='ignore', invalid='ignore'):
        volatility = np.where(prices > 0, rolling_std / prices, 0)
        volatility = np.nan_to_num(volatility)
    
    for i in range(1, n):
        p = prices[i]
        
        # === Standard Laguerre Filter ===
        # Pine: L0 := (1 - gamma) * close + gamma * nz(L0[1])
        L0[i] = (1 - LAG_GAMMA) * p + LAG_GAMMA * L0[i-1]
        L1[i] = -LAG_GAMMA * L0[i] + L0[i-1] + LAG_GAMMA * L1[i-1]
        L2[i] = -LAG_GAMMA * L1[i] + L1[i-1] + LAG_GAMMA * L2[i-1]
        L3[i] = -LAG_GAMMA * L2[i] + L2[i-1] + LAG_GAMMA * L3[i-1]
        
        laguerre_filter = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        # === Kalman-like Adaptive Smoothing ===
        # Pine: predictedError = errorCovariance + noiseLevel * noiseLevel
        # Pine: kalmanGain = predictedError / (predictedError + noiseLevel)
        if i == 1:
            estimate[i] = laguerre_filter
        else:
            pred_error = error_cov + NOISE_LEVEL * NOISE_LEVEL
            kalman_gain = pred_error / (pred_error + NOISE_LEVEL)
            estimate[i] = estimate[i-1] + kalman_gain * (laguerre_filter - estimate[i-1])
            error_cov = (1 - kalman_gain) * pred_error
        
        # === Adaptive Gamma ===
        # Pine: adaptiveGamma = gamma * (1 + volatility * 10)
        ad_gamma = LAG_GAMMA * (1 + volatility[i] * 10)
        ad_gamma = min(0.99, max(0.1, ad_gamma))
        
        # === Adaptive Laguerre ===
        L0_a[i] = (1 - ad_gamma) * p + ad_gamma * L0_a[i-1]
        L1_a[i] = -ad_gamma * L0_a[i] + L0_a[i-1] + ad_gamma * L1_a[i-1]
        L2_a[i] = -ad_gamma * L1_a[i] + L1_a[i-1] + ad_gamma * L2_a[i-1]
        L3_a[i] = -ad_gamma * L2_a[i] + L2_a[i-1] + ad_gamma * L3_a[i-1]
        
        adaptive_filter = (L0_a[i] + 2*L1_a[i] + 2*L2_a[i] + L3_a[i]) / 6
        
        # Pine: finalFilter = (estimate + adaptiveFilter) / 2
        final_filter[i] = (estimate[i] + adaptive_filter) / 2
    
    # Pine: smoothed = ta.ema(finalFilter, 3)
    ff_series = pd.Series(final_filter, index=close_series.index)
    smoothed = ta.ema(ff_series, length=3)
    
    # Pine: filterTrend = smoothed > smoothed[1] + threshold
    # Pine: priceTrend = close > smoothed and close[1] > smoothed[1]
    filter_trend = smoothed > (smoothed.shift(1) + THRESHOLD)
    price_trend = (close_series > smoothed) & (close_series.shift(1) > smoothed.shift(1))
    
    signal = (filter_trend & price_trend).astype(int)
    return signal


# ==========================================
# 4. HURST OSCILLATOR (Match Pine EXACTLY)
# ==========================================

def calculate_hurst_oscillator(series):
    """
    Matches Pine Script calcHurst function.
    
    Pine logic:
    for scale = 2 to min(length/2, 10)
        for i = 0 to length - scale
            maxVal = ta.highest(src[i], scale)
            minVal = ta.lowest(src[i], scale)
        avgRange = rangeSum / count
        stdevVal = ta.stdev(src, scale)
        totalRange += log(avgRange / stdevVal) / log(scale)
    hurst = totalRange / 9
    """
    n = len(series)
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    
    # Pine: for scale = 2 to math.min(length/2, 10) 
    # With length=20, min(20/2, 10) = 10, so scale goes 2,3,4,5,6,7,8,9,10
    for scale in range(2, 11):
        # Pine calculates rolling max/min over scale periods
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        
        # Pine: avgRange = rangeSum / count where count varies
        # The Pine nested loop averages over (length - scale + 1) values
        # But in vectorized form, we use rolling mean
        window = HURST_LENGTH - scale + 1
        if window < 1:
            window = 1
        avg_range = rng.rolling(window).mean()
        
        # Pine: stdevVal = ta.stdev(src, scale) - uses population std
        stdev_val = series.rolling(scale).std(ddof=0)
        
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        
        rolling_hurst_sum += val.fillna(0)
    
    # Pine: hurst1 = totalRange / 9
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    
    # Pine: momentum = ta.roc(src, momentumLength)
    momentum = ta.roc(series, length=MOMENTUM_LENGTH)
    
    # Pine: hurstMultiplier = hurst * 2
    # Pine: adjustedMomentum = momentum * hurstMultiplier
    adj_momentum = momentum * (hurst * 2)
    
    # Pine: Normalize to -100 to 100
    highest = adj_momentum.rolling(LOOKBACK).max()
    lowest = adj_momentum.rolling(LOOKBACK).min()
    div = highest - lowest
    div = div.replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    
    # Pine: oscillator = ta.ema(normalized, smoothing)
    return ta.ema(normalized, length=SMOOTHING)


def get_binary_trend(series):
    """Returns 1 if Hurst oscillator > 0, else 0"""
    osc = calculate_hurst_oscillator(series)
    return (osc > 0).astype(int)


# ==========================================
# 5. SIMULATION (Match Pine EXACTLY)
# ==========================================

def run_simulation(aligned, crypto_cols):
    """
    Pine Script Equity Logic:
    
    if time >= startTimestamp and barstate.isconfirmed
        if ((inPosition[1] or riskOffGoldPrev[1]) and (array.size(final_winners_prev) > 0))
            # Calculate return from CURRENT bar's open to close
            prev_first_winner_previous_price = array.get(asset_prices, idx)  # open[0]
            prev_first_winner_current_price  = array.get(asset_closes, idx)  # close
    
    Key insight: Pine uses open[0] and close of SAME bar for the asset held.
    The signal is generated at bar confirmation, and return is calculated
    from that bar's open to close.
    
    In daily data where close[1] = open[0], this means:
    - Signal generated using data up to bar i-1
    - Return = (close[i] - close[i-1]) / close[i-1]  (since close[i-1] = open[i])
    """
    
    print("\nCalculating indicators...")
    
    # === Market Risk: Use TOTALES not TOTAL ===
    # Check if TOTALES exists, otherwise fall back to TOTAL with warning
    if "TOTALES" in aligned.columns:
        market_series = aligned["TOTALES"]
        print("Using TOTALES (excluding stablecoins) for market risk - CORRECT")
    elif "TOTAL" in aligned.columns:
        market_series = aligned["TOTAL"]
        print("WARNING: Using TOTAL instead of TOTALES - signals may differ!")
    else:
        raise ValueError("No TOTAL/TOTALES column found!")
    
    market_laguerre = calc_laguerre_adaptive(market_series)
    
    # === Asset Trends ===
    asset_trends = {col: get_binary_trend(aligned[col]) for col in crypto_cols}
    
    # === Gold Laguerre ===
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
    
    # === Pair Scores ===
    print("Calculating pair scores...")
    pair_scores = {a: pd.Series(0.0, index=aligned.index) for a in crypto_cols}
    for a in tqdm(crypto_cols, desc="Pairs"):
        for b in crypto_cols:
            if a != b:
                ratio = aligned[a] / aligned[b]
                pair_scores[a] += calculate_hurst_oscillator(ratio).fillna(0)
    scores_df = pd.DataFrame(pair_scores)
    
    # === Convert to arrays for speed ===
    dates = aligned.index
    price = {c: aligned[c].values for c in aligned.columns}
    trend = {c: asset_trends[c].values for c in crypto_cols}
    score = {c: scores_df[c].values for c in crypto_cols}
    market_risk = market_laguerre.values
    gold_lag = gold_laguerre.values
    
    # === Simulation State ===
    BUFFER = 60  # Warmup period
    equity = 1.0
    btc_eq = 1.0
    
    # Pine uses previous bar's state
    prev_in_position = False
    prev_risk_off_gold = False
    prev_winner = None  # The asset held from previous bar's signal
    
    rows = []
    
    print("\nRunning simulation...")
    for i in tqdm(range(len(dates)), desc="Sim"):
        date = dates[i]
        
        # === BTC Benchmark ===
        if i > 0 and "BTC" in price:
            btc_ret = (price["BTC"][i] - price["BTC"][i-1]) / price["BTC"][i-1]
            if not np.isnan(btc_ret):
                btc_eq *= (1 + btc_ret)
        
        # === Warmup Period ===
        if i < BUFFER:
            rows.append({
                'Date': date,
                'System_Equity': 1.0,
                'BTC_Equity': btc_eq,
                'State': 'WARMUP',
                'Debug_MarketRisk': int(market_risk[i]) if i > 0 else 0
            })
            continue
        
        # === EQUITY CALCULATION ===
        # Pine: if ((inPosition[1] or riskOffGoldPrev[1]) and (array.size(final_winners_prev) > 0))
        # This uses the PREVIOUS bar's position state and winner
        if (prev_in_position or prev_risk_off_gold) and prev_winner is not None:
            # Pine calculates return from open to close of CURRENT bar
            # Since close[t-1] = open[t], return = (close[t] - close[t-1]) / close[t-1]
            p_now = price[prev_winner][i]
            p_prev = price[prev_winner][i-1]
            if p_prev > 0 and not np.isnan(p_now) and not np.isnan(p_prev):
                ret = (p_now - p_prev) / p_prev
                equity *= (1 + ret)
        
        # === SIGNAL GENERATION (using current bar's confirmed data) ===
        # Pine generates signals at barstate.isconfirmed
        
        # Market risk from current bar
        in_position = (market_risk[i] > 0)
        
        # Gold signal
        gold_val = price["GOLD"][i] if "GOLD" in price else np.nan
        gold_risk_on = (gold_lag[i] == 1) if not np.isnan(gold_val) else False
        risk_off_gold = (not in_position) and gold_risk_on
        
        # Winner selection
        current_winner = None
        signal = "CASH"
        
        if risk_off_gold:
            # Pine: if riskOffGold then array.push(final_winners, 11)
            current_winner = "GOLD"
            signal = "GOLD"
        elif in_position:
            # Pine: for rank = 2 to 10 (skip top scorer)
            # Get valid assets and their scores
            valid_assets = []
            for a in crypto_cols:
                p_val = price[a][i]
                if not np.isnan(p_val) and p_val > 0:
                    valid_assets.append(a)
            
            if len(valid_assets) >= 2:
                curr_scores = {a: score[a][i] for a in valid_assets}
                sorted_assets = sorted(curr_scores.keys(), key=lambda x: curr_scores[x], reverse=True)
                
                # Skip top scorer (rank 1), look for first in uptrend
                candidates = sorted_assets[1:]  # rank 2 onwards
                for asset in candidates:
                    if trend[asset][i] == 1:
                        current_winner = asset
                        signal = asset
                        break
        
        # If still no winner and gold is up, use gold
        if current_winner is None and gold_risk_on:
            current_winner = "GOLD"
            signal = "GOLD"
        
        # Record state
        if current_winner is not None:
            state = signal
        else:
            state = "CASH"
            in_position = False
            risk_off_gold = False
        
        rows.append({
            'Date': date,
            'System_Equity': equity,
            'BTC_Equity': btc_eq,
            'State': state,
            'Debug_MarketRisk': int(market_risk[i])
        })
        
        # === Update previous state for next iteration ===
        prev_in_position = in_position
        prev_risk_off_gold = risk_off_gold
        prev_winner = current_winner
    
    return pd.DataFrame(rows)


# ==========================================
# 6. MAIN
# ==========================================

def run_update():
    now_utc = datetime.now(timezone.utc)
    today_utc = now_utc.date()
    
    print(f"[{now_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC] Starting Daily Update")
    
    # 1. Fetch Data
    df_close = fetch_all_data()
    if df_close.empty:
        print("ERROR: No data!")
        return
    
    print(f"\nData shape: {df_close.shape}")
    print(f"Date range: {df_close.index[0].date()} to {df_close.index[-1].date()}")
    print(f"Columns: {df_close.columns.tolist()}")
    
    # 2. Fill missing dates
    full_range = pd.date_range(start=df_close.index[0], end=today_utc, freq='D')
    df_close = df_close.reindex(full_range).ffill()
    
    # 3. Filter to download start date
    aligned = df_close[df_close.index >= DOWNLOAD_START_DATE].copy()
    crypto_cols = [c for c in CRYPTO_ASSETS if c in aligned.columns]
    
    print(f"\nCrypto columns: {crypto_cols}")
    
    # 4. Run simulation
    export_df = run_simulation(aligned, crypto_cols)
    export_df.set_index('Date', inplace=True)
    
    # 5. Rebase to simulation start date
    print(f"\nRebasing equity to start from {SIMULATION_START_DATE}...")
    export_df = export_df[export_df.index >= SIMULATION_START_DATE].copy()
    
    if not export_df.empty:
        start_eq = export_df['System_Equity'].iloc[0]
        export_df['System_Equity'] = export_df['System_Equity'] / start_eq
        
        start_btc = export_df['BTC_Equity'].iloc[0]
        export_df['BTC_Equity'] = export_df['BTC_Equity'] / start_btc
    
    # 6. Save
    export_df.to_csv(CSV_FILENAME)
    
    # 7. Stats
    print(f"\n{'='*50}")
    print(f"RESULTS (Since {SIMULATION_START_DATE})")
    print(f"{'='*50}")
    
    states = export_df['State'].value_counts()
    print(f"\nAllocation Summary:")
    for state, count in states.items():
        print(f"  {state}: {count} days")
    
    print(f"\nLast 10 rows:")
    print(export_df.tail(10))
    
    print(f"\nFinal Equity: {export_df['System_Equity'].iloc[-1]:.4f}x")
    print(f"BTC Equity:   {export_df['BTC_Equity'].iloc[-1]:.4f}x")
    
    print(f"\nSaved to: {CSV_FILENAME}")


if __name__ == "__main__":
    run_update()