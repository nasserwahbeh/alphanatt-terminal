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
    "HYPE": "AVAX-USD", "SUI": "SUI-USD", "GOLD": "GC=F"
}

# --- PARAMETERS ---
HURST_LENGTH = 20
MOMENTUM_LENGTH = 14
LOOKBACK = 50
SMOOTHING = 1
LAG_GAMMA = 0.5
LAG_ADAPTIVE = 20
SUPER_FACTOR = 4.0
SUPER_LENGTH = 50

# --- HELPER FUNCTIONS (Accurate Math) ---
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

def get_single_hurst_score(series_slice):
    if len(series_slice) < HURST_LENGTH + MOMENTUM_LENGTH + 5:
        return 0.0
    rolling_hurst_sum = pd.Series(0.0, index=series_slice.index)
    for scale in range(2, 11):
        high = series_slice.rolling(scale).max()
        low = series_slice.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(HURST_LENGTH).mean()
        stdev_val = series_slice.rolling(scale).std()
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        rolling_hurst_sum += val.fillna(0)
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    momentum = ta.roc(series_slice, length=MOMENTUM_LENGTH)
    adj_momentum = momentum * (hurst * 2)
    highest = adj_momentum.rolling(LOOKBACK).max()
    lowest = adj_momentum.rolling(LOOKBACK).min()
    div = highest - lowest
    div = div.replace(0, 1)
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    oscillator = ta.ema(normalized, length=SMOOTHING)
    return oscillator.iloc[-1]

def get_binary_trend(series):
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    for scale in range(2, 11):
        h = series.rolling(scale).max()
        l = series.rolling(scale).min()
        r = h - l
        avg_r = r.rolling(HURST_LENGTH).mean()
        std = series.rolling(scale).std()
        val = np.log(avg_r/std) / np.log(scale)
        rolling_hurst_sum += val.fillna(0)
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    mom = ta.roc(series, length=MOMENTUM_LENGTH)
    adj = mom * (hurst * 2)
    h_roll = adj.rolling(LOOKBACK).max()
    l_roll = adj.rolling(LOOKBACK).min()
    div = h_roll - l_roll
    div = div.replace(0, 1)
    norm = ((adj - l_roll)/div - 0.5) * 200
    osc = ta.ema(norm.fillna(0), length=SMOOTHING)
    return (osc > 0).astype(int)

# --- MAIN RUN LOGIC ---
def run_update():
    print(f"[{datetime.now()}] Starting Daily Update...")
    data = {}
    for name, ticker in ASSETS.items():
        try:
            df = yf.download(ticker, start=DOWNLOAD_START_DATE, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df = df.xs(ticker, axis=1, level=1)
            data[name] = df
        except: pass

    aligned_closes = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill()
    aligned_closes = aligned_closes[aligned_closes.index >= DOWNLOAD_START_DATE]
    crypto_cols = [c for c in aligned_closes.columns if c != "GOLD"]
    market_index = aligned_closes[crypto_cols].mean(axis=1, skipna=True)

    # Indicators
    market_laguerre = calc_laguerre_adaptive(market_index)
    market_risk_on = (market_laguerre > 0)
    asset_trends = {}
    for col in crypto_cols:
        temp = aligned_closes[col].fillna(method='bfill') 
        asset_trends[col] = get_binary_trend(temp)
    gold_laguerre = calc_laguerre_adaptive(aligned_closes["GOLD"].fillna(method='bfill'))

    # Simulation
    dates = aligned_closes.index
    system_equity = [1.0]
    btc_equity = [1.0]
    prev_equity = 1.0
    prev_btc_equity = 1.0
    prev_holdings = []
    state_log = ["WAIT"]
    BUFFER = LOOKBACK + HURST_LENGTH + 20 

    print("Calculating...")
    for i in tqdm(range(1, len(dates))):
        if i < BUFFER:
            system_equity.append(1.0)
            btc_equity.append(1.0)
            state_log.append("WARMUP")
            continue
        
        valid_assets = [a for a in crypto_cols if not pd.isna(aligned_closes[a].iloc[i]) and not pd.isna(aligned_closes[a].iloc[i-50])]
        
        if len(valid_assets) < 2:
            system_equity.append(prev_equity)
            btc_equity.append(prev_btc_equity)
            state_log.append("WAIT")
            continue
            
        scores = {}
        start_slice = i - BUFFER
        for asset_a in valid_assets:
            total_pair = 0.0
            p_a = aligned_closes[asset_a].iloc[start_slice : i+1]
            for asset_b in valid_assets:
                if asset_a == asset_b: continue
                p_b = aligned_closes[asset_b].iloc[start_slice : i+1]
                total_pair += get_single_hurst_score(p_a/p_b)
            scores[asset_a] = total_pair
            
        ranks = pd.Series(scores).rank(ascending=False) if scores else pd.Series()
        
        risk_on = market_risk_on.iloc[i]
        gold_exists = not pd.isna(aligned_closes["GOLD"].iloc[i])
        gold_up = (gold_laguerre.iloc[i] == 1) if gold_exists else False
        
        selected = []
        curr_state = "CASH"
        
        if risk_on and len(ranks) > 0:
            candidates = ranks.sort_values().index.tolist()[1:]
            for asset in candidates:
                if asset_trends[asset].iloc[i] == 1:
                    selected = [asset]
                    curr_state = asset
                    break
        elif True and gold_up:
            selected = ["GOLD"]
            curr_state = "GOLD"
            
        state_log.append(curr_state)
        
        daily_ret = 0.0
        if prev_holdings:
            curr = aligned_closes[prev_holdings[0]].iloc[i]
            prev = aligned_closes[prev_holdings[0]].iloc[i-1]
            daily_ret = (curr - prev) / prev
        
        prev_equity *= (1 + daily_ret)
        system_equity.append(prev_equity)
        prev_holdings = selected
        
        b_curr = aligned_closes["BTC"].iloc[i]
        b_prev = aligned_closes["BTC"].iloc[i-1]
        prev_btc_equity *= (1 + ((b_curr - b_prev)/b_prev))
        btc_equity.append(prev_btc_equity)

    # Fix Lengths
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