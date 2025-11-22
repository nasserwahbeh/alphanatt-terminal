import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
from bayes_opt import BayesianOptimization
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
# We download data from 2019 to let indicators "warm up"
DOWNLOAD_START = "2019-06-01"
# We ONLY score the strategy performance starting from this date
OPTIMIZE_FROM = "2020-01-01"

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "AVAX-USD", "SUI": "SUI-USD", "GOLD": "GC=F"
}

print("--- 1. Downloading Data for Optimization ---")
data = {}
for name, ticker in ASSETS.items():
    try:
        df = yf.download(ticker, start=DOWNLOAD_START, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df = df.xs(ticker, axis=1, level=1)
        data[name] = df
    except: pass

# Align data to a single timeline
aligned_closes = pd.DataFrame({k: v['Close'] for k, v in data.items()}).ffill()
# Cut off any data before download start
aligned_closes = aligned_closes[aligned_closes.index >= DOWNLOAD_START]

crypto_cols = [c for c in aligned_closes.columns if c != "GOLD"]
market_index_raw = aligned_closes[crypto_cols].mean(axis=1, skipna=True)
dates = aligned_closes.index

print("Data loaded. Starting optimizer engine...")

# ==========================================
# 2. MATH FUNCTIONS (The Logic)
# ==========================================

def calc_laguerre_adaptive(close_series, gamma, adaptive_period):
    prices = close_series.values
    n = len(prices)
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    error_cov = 1.0
    
    rolling_std = close_series.rolling(adaptive_period).std().values
    with np.errstate(divide='ignore', invalid='ignore'):
        volatility = np.nan_to_num(rolling_std / prices)

    for i in range(1, n):
        p = prices[i]
        L0[i] = (1 - gamma) * p + gamma * L0[i-1]
        L1[i] = -gamma * L0[i] + L0[i-1] + gamma * L1[i-1]
        L2[i] = -gamma * L1[i] + L1[i-1] + gamma * L2[i-1]
        L3[i] = -gamma * L2[i] + L2[i-1] + gamma * L3[i-1]
        lag = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        prev_est = estimate[i-1] if i > 1 else lag
        pred_err = error_cov + 0.25 
        kg = pred_err / (pred_err + 0.5)
        estimate[i] = prev_est + kg * (lag - prev_est)
        error_cov = (1 - kg) * pred_err
        
        ad_gamma = min(0.99, max(0.1, gamma * (1 + volatility[i] * 10)))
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

def get_single_hurst_score(series_slice, hurst_len, mom_len, lookback):
    if len(series_slice) < hurst_len + mom_len + 5: return 0.0
    
    rolling_hurst_sum = pd.Series(0.0, index=series_slice.index)
    for scale in range(2, 11):
        high = series_slice.rolling(scale).max()
        low = series_slice.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(hurst_len).mean()
        stdev_val = series_slice.rolling(scale).std()
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        rolling_hurst_sum += val.fillna(0)
        
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    momentum = ta.roc(series_slice, length=mom_len)
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(lookback).max()
    lowest = adj_momentum.rolling(lookback).min()
    div = (highest - lowest).replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    oscillator = ta.ema(normalized.fillna(0), length=1)
    return oscillator.iloc[-1]

def get_binary_trend(series, hurst_len, mom_len, lookback):
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    for scale in range(2, 11):
        h = series.rolling(scale).max()
        l = series.rolling(scale).min()
        r = h - l
        avg_r = r.rolling(hurst_len).mean()
        std = series.rolling(scale).std()
        val = np.log(avg_r/std) / np.log(scale)
        rolling_hurst_sum += val.fillna(0)
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    mom = ta.roc(series, length=mom_len)
    adj = mom * (hurst * 2)
    h_roll = adj.rolling(lookback).max()
    l_roll = adj.rolling(lookback).min()
    div = (h_roll - l_roll).replace(0, 1)
    norm = ((adj - l_roll)/div - 0.5) * 200
    osc = ta.ema(norm.fillna(0), length=1)
    return (osc > 0).astype(int)

# ==========================================
# 3. STRATEGY SIMULATION (Black Box)
# ==========================================

def run_strategy(hurst_length, momentum_length, lookback, lag_gamma, lag_adaptive):
    # Cast float inputs to int
    hurst_length = int(hurst_length)
    momentum_length = int(momentum_length)
    lookback = int(lookback)
    lag_adaptive = int(lag_adaptive)
    
    try:
        # A. GLOBAL INDICATORS
        m_lag = calc_laguerre_adaptive(market_index_raw, lag_gamma, lag_adaptive)
        m_risk_on = (m_lag > 0)
        
        gold_clean = aligned_closes["GOLD"].fillna(method='bfill')
        gold_lag = calc_laguerre_adaptive(gold_clean, lag_gamma, lag_adaptive)
        
        # Asset trends
        asset_trends = {}
        for c in crypto_cols:
            clean_series = aligned_closes[c].fillna(method='bfill')
            asset_trends[c] = get_binary_trend(clean_series, hurst_length, momentum_length, lookback)

        # B. SIMULATION LOOP
        equity = 1.0
        prev_holdings = []
        BUFFER = lookback + hurst_length + 20
        
        equity_curve = [] 
        
        for i in range(1, len(dates)):
            # Warmup
            if i < BUFFER:
                equity_curve.append(1.0)
                continue
            
            # Asset Availability Check
            valid_assets = []
            for asset in crypto_cols:
                if not pd.isna(aligned_closes[asset].iloc[i]) and not pd.isna(aligned_closes[asset].iloc[i-50]):
                    valid_assets.append(asset)

            if len(valid_assets) < 2:
                equity_curve.append(equity)
                continue

            # Scoring (O(N^2) - The Heavy Calculation)
            scores = {}
            start_slice = i - BUFFER
            
            for asset_a in valid_assets:
                total_pair_score = 0.0
                p_a_series = aligned_closes[asset_a].iloc[start_slice : i+1]
                
                for asset_b in valid_assets:
                    if asset_a == asset_b: continue
                    p_b_series = aligned_closes[asset_b].iloc[start_slice : i+1]
                    
                    ratio = p_a_series / p_b_series
                    val = get_single_hurst_score(ratio, hurst_length, momentum_length, lookback)
                    total_pair_score += val
                    
                scores[asset_a] = total_pair_score
                
            # Ranking
            ranks_idx = []
            if scores:
                s_series = pd.Series(scores)
                ranks = s_series.rank(ascending=False)
                sorted_assets = ranks.sort_values().index.tolist()
                ranks_idx = sorted_assets[1:] # Skip Rank 1 (Rotation Logic)

            # Selection
            is_risk = m_risk_on.iloc[i]
            is_gold = False
            if not pd.isna(aligned_closes["GOLD"].iloc[i]):
                is_gold = (gold_lag.iloc[i] == 1)
                
            selected = []
            
            if is_risk and len(ranks_idx) > 0:
                for asset in ranks_idx:
                    if asset_trends[asset].iloc[i] == 1:
                        selected = [asset]
                        break
            elif is_gold:
                selected = ["GOLD"]
                
            # Returns
            ret = 0.0
            if len(prev_holdings) > 0:
                asset_name = prev_holdings[0]
                curr = aligned_closes[asset_name].iloc[i]
                prev = aligned_closes[asset_name].iloc[i-1]
                if not pd.isna(curr) and not pd.isna(prev):
                    ret = (curr - prev) / prev
            
            equity = equity * (1 + ret)
            equity_curve.append(equity)
            prev_holdings = selected

        # C. METRIC CALCULATION
        # Align dates
        min_len = min(len(dates), len(equity_curve))
        eq_series = pd.Series(equity_curve[:min_len], index=dates[:min_len])
        
        # Slice to Optimization Window (e.g. 2020 onwards)
        eq_view = eq_series[eq_series.index >= OPTIMIZE_FROM]
        
        if len(eq_view) < 10: return 0.0
        
        returns = eq_view.pct_change().dropna()
        if returns.std() == 0: return 0.0
        
        sharpe = (returns.mean() / returns.std()) * np.sqrt(365)
        
        return sharpe

    except Exception as e:
        return -99.0

# ==========================================
# 4. RUN OPTIMIZER
# ==========================================

# Define bounds to search within
pbounds = {
    'hurst_length': (15, 30),
    'momentum_length': (10, 20),
    'lookback': (40, 60),
    'lag_gamma': (0.3, 0.7),
    'lag_adaptive': (15, 30),
}

optimizer = BayesianOptimization(
    f=run_strategy,
    pbounds=pbounds,
    random_state=42,
    verbose=2
)

print("--- 2. Starting Bayesian Optimization (30 Runs) ---")
print(f"Goal: Maximize Sharpe Ratio from {OPTIMIZE_FROM}")
print("⚠️ WARNING: This uses O(N^2) pairwise math.")
print("Estimated Time: ~90 Minutes")

# 10 Random Starts + 20 Guided Improvements
optimizer.maximize(init_points=10, n_iter=20)

print("\n==========================================")
print("✅ OPTIMIZATION COMPLETE")
print("==========================================")
print(f"Best Sharpe: {optimizer.max['target']:.4f}")
print("Best Parameters:")
for k, v in optimizer.max['params'].items():
    if k in ['hurst_length', 'momentum_length', 'lookback', 'lag_adaptive']:
        print(f"  {k} = {int(v)}")
    else:
        print(f"  {k} = {v:.4f}")