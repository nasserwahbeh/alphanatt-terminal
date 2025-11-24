import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
from tqdm import tqdm
import warnings
import os
from datetime import datetime

warnings.filterwarnings("ignore")

# --- CONFIGURATION ---
CSV_FILENAME = "backtest_results.csv"
DOWNLOAD_START_DATE = "2019-06-01"
TRADING_START_DATE = "2020-01-01"

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# only combo for 1st class : 25 25 60 14 0.2057018295539909 27

#{'HURST_LENGTH': 54, 'MOMENTUM_LENGTH': 24, 'LOOKBACK': 19, 'SMOOTHING': 20, 'LAG_GAMMA': 0.19060890747488138, 'LAG_ADAPTIVE': 23},
#^ is 13.72%

#49,25,32,24,0.24599580192693182,60
#^ is 12.19%

# --- PARAMETERS ---
HURST_LENGTH = 49
MOMENTUM_LENGTH = 25    
LOOKBACK = 32
SMOOTHING = 24
LAG_GAMMA = 0.24599580192693182
LAG_ADAPTIVE = 60

# --- HELPER FUNCTIONS (Vectorized) ---
def calc_laguerre_adaptive(close_series):
    # This function was already mostly vectorized but had a loop. 
    # Since it depends on previous values (recursive), it's hard to fully vectorize without Numba.
    # However, it runs once per asset, so it's not the main bottleneck.
    # We will keep it as is for now, or optimize if needed.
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
    """
    Vectorized calculation of the Hurst-based oscillator for the entire series.
    """
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    
    # Vectorized Hurst Calculation
    for scale in range(2, 11):
        # Rolling max/min/std are efficient
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(HURST_LENGTH).mean()
        stdev_val = series.rolling(scale).std()
        
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        
        rolling_hurst_sum += val.fillna(0)
        
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    
    # Momentum and Normalization
    momentum = ta.roc(series, length=MOMENTUM_LENGTH)
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(LOOKBACK).max()
    lowest = adj_momentum.rolling(LOOKBACK).min()
    
    div = highest - lowest
    div = div.replace(0, 1) # Avoid division by zero
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    
    oscillator = ta.ema(normalized, length=SMOOTHING)
    return oscillator

def get_binary_trend(series):
    # This is essentially the same as calculate_hurst_oscillator but returns binary
    osc = calculate_hurst_oscillator(series)
    return (osc > 0).astype(int)

# --- MAIN RUN LOGIC ---
def run_update():
    print(f"[{datetime.now()}] Starting Daily Update (NO LOOK-AHEAD)...")
    
    # 1. Batch Data Fetching
    tickers_list = list(ASSETS.values())
    print("Downloading data...")
    
    raw_data = yf.download(tickers_list, start=DOWNLOAD_START_DATE, progress=True, threads=True)
    
    if isinstance(raw_data.columns, pd.MultiIndex):
        try:
            df_close = raw_data['Close']
        except KeyError:
            df_close = raw_data['Adj Close']
    else:
        df_close = raw_data

    inv_map = {v: k for k, v in ASSETS.items()}
    df_close = df_close.rename(columns=inv_map)
    
    for name in ASSETS.keys():
        if name not in df_close.columns:
            df_close[name] = np.nan

    if "GOLD" in df_close.columns:
        df_close["GOLD"] = df_close["GOLD"].bfill().ffill()            
    
    # CRITICAL FIX: ONLY FFILL. NO BFILL.
    aligned_closes = df_close.ffill()
    aligned_closes = aligned_closes[aligned_closes.index >= DOWNLOAD_START_DATE]
    
    crypto_cols = [c for c in aligned_closes.columns if c != "GOLD" and c in ASSETS]
    market_index = aligned_closes[crypto_cols].mean(axis=1, skipna=True)

    # 2. Pre-calculate Indicators
    print("Calculating Indicators...")
    
    market_laguerre = calc_laguerre_adaptive(market_index)
    market_risk_on = (market_laguerre > 0)
    
    asset_trends = {}
    for col in crypto_cols:
        # FIX: Do not bfill. Pass the raw series.
        # The indicator functions handle NaNs by propagating them or resulting in 0/NaN.
        asset_trends[col] = get_binary_trend(aligned_closes[col])
        
    if "GOLD" in aligned_closes.columns:
        # FIX: Do not bfill Gold either
        gold_laguerre = calc_laguerre_adaptive(aligned_closes["GOLD"])
    else:
        gold_laguerre = pd.Series(0, index=aligned_closes.index)

    # 3. Pre-calculate Pair Scores
    print("Calculating Pair Scores...")
    pair_scores = {asset: pd.Series(0.0, index=aligned_closes.index) for asset in crypto_cols}
    
    for asset_a in tqdm(crypto_cols, desc="Pairs"):
        for asset_b in crypto_cols:
            if asset_a == asset_b: continue
            
            # NaNs here are fine. operations with NaN result in NaN.
            with np.errstate(divide='ignore', invalid='ignore'):
                ratio = aligned_closes[asset_a] / aligned_closes[asset_b]
            
            score_series = calculate_hurst_oscillator(ratio)
            
            # We only add scores where we actually have data
            pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)

    scores_df = pd.DataFrame(pair_scores)

    # 4. Simulation Loop
    print("Running Simulation...")
    
    dates = aligned_closes.index
    system_equity = [1.0]
    btc_equity = [1.0]
    prev_equity = 1.0
    prev_btc_equity = 1.0
    prev_holdings = []
    state_log = ["WAIT"]
    
    BUFFER = LOOKBACK + HURST_LENGTH + 20 
    
    market_risk_on_np = market_risk_on.values
    gold_laguerre_np = gold_laguerre.values
    
    price_map = {col: aligned_closes[col].values for col in aligned_closes.columns}
    trend_map = {col: asset_trends[col].values for col in crypto_cols}
    score_map = {col: scores_df[col].values for col in crypto_cols}
    
    for i in tqdm(range(1, len(dates))):
        if i < BUFFER:
            system_equity.append(1.0)
            btc_equity.append(1.0)
            state_log.append("WARMUP")
            continue
            
        # Check valid assets (Must have price NOW and Price 50 days ago)
        current_valid_assets = []
        for a in crypto_cols:
            p_now = price_map[a][i]
            p_prev = price_map[a][i-50] if i >= 50 else np.nan
            
            # STRICT CHECK: Ensure data exists
            if not np.isnan(p_now) and not np.isnan(p_prev):
                current_valid_assets.append(a)
        
        if len(current_valid_assets) < 2:
            system_equity.append(prev_equity)
            btc_equity.append(prev_btc_equity)
            state_log.append("WAIT")
            continue
            
        current_scores = {}
        for a in current_valid_assets:
            current_scores[a] = score_map[a][i]
            
        candidates = []
        if current_scores:
            sorted_assets = sorted(current_scores.keys(), key=lambda x: current_scores[x], reverse=True)
            candidates = sorted_assets[1:] 

        risk_on = market_risk_on_np[i]
        gold_val = price_map["GOLD"][i] if "GOLD" in price_map else np.nan
        gold_up = (gold_laguerre_np[i] == 1) if not np.isnan(gold_val) else False
        
        selected = []
        curr_state = "CASH"
        
        if risk_on and len(candidates) > 0:
            for asset in candidates:
                if trend_map[asset][i] == 1:
                    selected = [asset]
                    curr_state = asset
                    break
        elif gold_up:
            selected = ["GOLD"]
            curr_state = "GOLD"
            
        state_log.append(curr_state)
        
        daily_ret = 0.0
        if prev_holdings:
            asset = prev_holdings[0]
            curr_p = price_map[asset][i]
            prev_p = price_map[asset][i-1]
            # Safety check to prevent NaN propagation
            if not np.isnan(curr_p) and not np.isnan(prev_p) and prev_p != 0:
                daily_ret = (curr_p - prev_p) / prev_p
        
        prev_equity *= (1 + daily_ret)
        system_equity.append(prev_equity)
        prev_holdings = selected
        
        b_curr = price_map["BTC"][i]
        b_prev = price_map["BTC"][i-1]
        if not np.isnan(b_curr) and not np.isnan(b_prev) and b_prev != 0:
            prev_btc_equity *= (1 + ((b_curr - b_prev)/b_prev))
        btc_equity.append(prev_btc_equity)

    min_len = min(len(dates), len(system_equity), len(state_log))
    export_df = pd.DataFrame({
        'Date': dates[:min_len],
        'System_Equity': system_equity[:min_len],
        'BTC_Equity': btc_equity[:min_len],
        'State': state_log[:min_len]
    })
    export_df.set_index('Date', inplace=True)
    export_df.to_csv(CSV_FILENAME)
    print(f"Successfully updated {CSV_FILENAME}")

if __name__ == "__main__":
    run_update()
