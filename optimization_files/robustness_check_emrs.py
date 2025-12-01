"""
EMRS Robustness Check - TOTAL Index Version
- Uses Google Sheet CSV for all data
- Matches daily_update_emrs.py logic (Option B: Skip Top Scorer)
"""

import numpy as np
import pandas as pd
import pandas_ta as ta
from tqdm import tqdm
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo/export?format=csv"

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# Base Parameters (from daily_update_emrs.py)
BASE_PARAMS = {
    "HURST_LENGTH": {"value": 20, "type": int},
    "MOMENTUM_LENGTH": {"value": 14, "type": int},
    "LOOKBACK": {"value": 50, "type": int},
    "SMOOTHING": {"value": 1, "type": int},
    "LAG_GAMMA": {"value": 0.5, "type": float},
    "LAG_ADAPTIVE": {"value": 20, "type": int}
}

# ==========================================
# 2. DATA LOADING
# ==========================================
print("Fetching data from Google Sheets...", end=" ", flush=True)

def fetch_all_data():
    """Fetch ALL data from the single Google Sheet CSV."""
    try:
        df = pd.read_csv(SHEET_URL)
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
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize()
        df.index = df.index.tz_localize(None)
        df = df[~df.index.duplicated(keep='last')]
        return df
    except Exception as e:
        print(f"FAILED ({e})")
        return pd.DataFrame()

df_close = fetch_all_data()
print(f"Done. {len(df_close)} rows.")

if not df_close.empty:
    aligned = df_close.ffill()
    aligned = aligned[aligned.index >= DOWNLOAD_START]
else:
    print("Critical Data Error")
    aligned = pd.DataFrame()

crypto_cols = [c for c in aligned.columns if c not in ["GOLD", "TOTAL"] and c in ASSETS.keys()]
if not crypto_cols:
     crypto_cols = [c for c in aligned.columns if c not in ["GOLD", "TOTAL"]]

print(f"Data loaded: {aligned.shape}")
print(f"Crypto columns (Tradable): {crypto_cols}")
print(f"Market Index: TOTAL present? {'TOTAL' in aligned.columns}")
print(f"Date range: {aligned.index[0].date()} to {aligned.index[-1].date()}")

# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def calc_laguerre_adaptive(close_series, gamma, adaptive_len):
    prices = close_series.values
    n = len(prices)
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    
    rolling_std = close_series.rolling(adaptive_len).std().values
    with np.errstate(divide='ignore', invalid='ignore'):
        volatility = np.nan_to_num(rolling_std / prices)
    
    error_cov = 1.0

    for i in range(1, n):
        p = prices[i]
        if np.isnan(p) or p <= 0:
            L0[i], L1[i], L2[i], L3[i] = L0[i-1], L1[i-1], L2[i-1], L3[i-1]
            L0_a[i], L1_a[i], L2_a[i], L3_a[i] = L0_a[i-1], L1_a[i-1], L2_a[i-1], L3_a[i-1]
            estimate[i] = estimate[i-1]
            final_filter[i] = final_filter[i-1]
            continue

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
        
        ad_gamma = gamma * (1 + volatility[i] * 10)
        ad_gamma = min(0.99, max(0.1, ad_gamma))
        
        L0_a[i] = (1 - ad_gamma) * p + ad_gamma * L0_a[i-1]
        L1_a[i] = -ad_gamma * L0_a[i] + L0_a[i-1] + ad_gamma * L1_a[i-1]
        L2_a[i] = -ad_gamma * L1_a[i] + L1_a[i-1] + ad_gamma * L2_a[i-1]
        L3_a[i] = -ad_gamma * L2_a[i] + L2_a[i-1] + ad_gamma * L3_a[i-1]
        
        final_filter[i] = (estimate[i] + (L0_a[i] + 2*L1_a[i] + 2*L2_a[i] + L3_a[i])/6) / 2
        
    ff = pd.Series(final_filter, index=close_series.index)
    smoothed = ta.ema(ff, length=3)
    if smoothed is None:
        smoothed = ff
    
    filter_trend = smoothed > (smoothed.shift(1) + 0.001)
    price_trend = (close_series > smoothed) & (close_series.shift(1) > smoothed.shift(1))
    return (filter_trend & price_trend).astype(int).fillna(0)


def calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing):
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    for scale in range(2, 11):
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(hurst_len).mean()
        stdev_val = series.rolling(scale).std()
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        rolling_hurst_sum += val.fillna(0)
        
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    momentum = ta.roc(series, length=momentum_len)
    if momentum is None:
        momentum = series.pct_change(momentum_len) * 100
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(lookback).max()
    lowest = adj_momentum.rolling(lookback).min()
    div = highest - lowest
    div = div.replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    result = ta.ema(normalized, length=smoothing)
    return result if result is not None else normalized


def get_binary_trend(series, hurst_len, momentum_len, lookback, smoothing):
    osc = calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing)
    return (osc > 0).astype(int).fillna(0)


# ==========================================
# 4. SIMULATION LOGIC
# ==========================================

def run_simulation(hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive):
    try:
        if "TOTAL" not in aligned.columns:
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'btc_profit': 0.0}

        market_laguerre = calc_laguerre_adaptive(aligned["TOTAL"], lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0)
        
        asset_trends = {}
        for col in crypto_cols:
            asset_trends[col] = get_binary_trend(aligned[col], hurst_length, momentum_length, lookback, smoothing)
        
        if "GOLD" in aligned.columns:
            gold_series = aligned["GOLD"]
            first_valid = gold_series.first_valid_index()
            if first_valid is not None:
                gold_valid = gold_series.loc[first_valid:].ffill()
                gold_lag_valid = calc_laguerre_adaptive(gold_valid, lag_gamma, lag_adaptive)
                gold_laguerre = pd.Series(0, index=aligned.index)
                gold_laguerre.loc[first_valid:] = gold_lag_valid.values
            else:
                gold_laguerre = pd.Series(0, index=aligned.index)
        else:
            gold_laguerre = pd.Series(0, index=aligned.index)
            
        pair_scores = {asset: pd.Series(0.0, index=aligned.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b:
                    continue
                ratio = aligned[asset_a] / aligned[asset_b]
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        dates = aligned.index
        BUFFER = lookback + hurst_length + 20
        
        risk_on_arr = market_risk_on.values
        gold_lag_arr = gold_laguerre.values
        price = {col: aligned[col].values for col in aligned.columns}
        trend = {col: asset_trends[col].values for col in crypto_cols}
        score = {col: scores_df[col].values for col in crypto_cols}
        
        equity = 1.0
        btc_eq = 1.0
        prev_hold = None 
        
        system_equity = []
        btc_equity = []
        
        for i in range(len(dates)):
            if i < 2 or (i - 1) < BUFFER:
                system_equity.append(1.0)
                btc_equity.append(1.0)
                continue
            
            # EQUITY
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
            
            system_equity.append(equity)
            btc_equity.append(btc_eq)
            
            # SIGNAL
            valid_assets = []
            for a in crypto_cols:
                if i - 1 >= 50:
                    p_now = price[a][i-1]
                    p_ago = price[a][i-1-50]
                    if not np.isnan(p_now) and not np.isnan(p_ago):
                        valid_assets.append(a)
            
            if len(valid_assets) < 2:
                prev_hold = None
                continue
            
            curr_scores = {a: score[a][i-1] for a in valid_assets}
            sorted_assets = sorted(curr_scores.keys(), key=lambda x: curr_scores[x], reverse=True)
            
            risk_on = risk_on_arr[i-1]
            gold_risk_on = gold_lag_arr[i-1]
            
            if risk_on == 1:
                # STRATEGY: OPTION B (SKIP TOP SCORER)
                candidates = sorted_assets[1:]
                found_asset = False
                if len(candidates) > 0:
                    for asset in candidates:
                        if trend[asset][i-1] == 1:
                            prev_hold = asset
                            found_asset = True
                            break
                if not found_asset:
                    prev_hold = None
            else:
                if gold_risk_on == 1:
                    prev_hold = "GOLD"
                else:
                    prev_hold = None
                    
        # Stats
        sys_arr = np.array(system_equity)
        btc_arr = np.array(btc_equity)
        
        net_profit = (sys_arr[-1] - 1) * 100
        btc_profit = (btc_arr[-1] - 1) * 100
        
        peak = np.maximum.accumulate(sys_arr)
        dd = (sys_arr - peak) / peak
        max_dd = np.min(dd)
        
        returns = pd.Series(sys_arr).pct_change().dropna()
        if returns.std() == 0:
            sharpe = 0
            sortino = 0
            omega = 0
        else:
            sharpe = (returns.mean() / returns.std()) * np.sqrt(365)
            downside = returns[returns < 0]
            if len(downside) > 0:
                sortino = (returns.mean() / downside.std()) * np.sqrt(365)
            else:
                sortino = 100
            
            threshold = 0
            gains = returns[returns > threshold].sum()
            losses = abs(returns[returns < threshold].sum())
            if losses > 0:
                omega = gains / losses
            else:
                omega = 100
                
        return {
            'omega': omega,
            'net_profit': net_profit,
            'sharpe': sharpe,
            'sortino': sortino,
            'max_drawdown': max_dd,
            'btc_profit': btc_profit
        }
        
    except Exception as e:
        print(f"Simulation Error: {e}")
        return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'btc_profit': 0.0}

# ==========================================
# 5. ROBUSTNESS CHECK (Perturbation)
# ==========================================

def run_robustness_check():
    print("\n--- EMRS Robustness Check ---")
    print("Perturbing parameters around base values...\n")
    
    results = []
    
    # Base run
    base_res = run_simulation(
        BASE_PARAMS["HURST_LENGTH"]["value"],
        BASE_PARAMS["MOMENTUM_LENGTH"]["value"],
        BASE_PARAMS["LOOKBACK"]["value"],
        BASE_PARAMS["SMOOTHING"]["value"],
        BASE_PARAMS["LAG_GAMMA"]["value"],
        BASE_PARAMS["LAG_ADAPTIVE"]["value"]
    )
    base_res['type'] = 'BASE'
    results.append(base_res)
    
    print(f"BASE RUN: Profit={base_res['net_profit']:.2f}% Sharpe={base_res['sharpe']:.2f} MaxDD={base_res['max_drawdown']:.2%}")
    
    perturbations = 20
    print(f"Running {perturbations} random perturbations...")
    
    for _ in tqdm(range(perturbations)):
        p_hurst = int(BASE_PARAMS["HURST_LENGTH"]["value"] * np.random.uniform(0.9, 1.1))
        p_mom = int(BASE_PARAMS["MOMENTUM_LENGTH"]["value"] * np.random.uniform(0.9, 1.1))
        p_look = int(BASE_PARAMS["LOOKBACK"]["value"] * np.random.uniform(0.9, 1.1))
        p_smooth = int(BASE_PARAMS["SMOOTHING"]["value"] * np.random.uniform(0.9, 1.1))
        p_gamma = BASE_PARAMS["LAG_GAMMA"]["value"] * np.random.uniform(0.9, 1.1)
        p_adapt = int(BASE_PARAMS["LAG_ADAPTIVE"]["value"] * np.random.uniform(0.9, 1.1))
        
        p_hurst = max(5, p_hurst)
        p_mom = max(5, p_mom)
        p_look = max(10, p_look)
        p_smooth = max(1, p_smooth)
        p_gamma = min(0.9, max(0.1, p_gamma))
        p_adapt = max(5, p_adapt)
        
        res = run_simulation(p_hurst, p_mom, p_look, p_smooth, p_gamma, p_adapt)
        res['type'] = 'PERTURBED'
        results.append(res)
        
    df_res = pd.DataFrame(results)
    
    print("\n--- Results Summary ---")
    print(df_res.describe())
    
    sharpes = df_res['sharpe']
    cv_sharpe = sharpes.std() / sharpes.mean()
    
    print(f"\nSharpe CV: {cv_sharpe:.4f}")
    if cv_sharpe < 0.1:
        print("Robustness: EXCELLENT (Very Stable)")
    elif cv_sharpe < 0.2:
        print("Robustness: GOOD (Stable)")
    elif cv_sharpe < 0.5:
        print("Robustness: MODERATE (Some sensitivity)")
    else:
        print("Robustness: POOR (Highly sensitive to parameters)")

if __name__ == "__main__":
    run_robustness_check()