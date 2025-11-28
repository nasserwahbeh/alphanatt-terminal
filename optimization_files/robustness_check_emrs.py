"""
EMRS Robustness Check - Updated to match daily_update_emrs.py exactly
Uses CCXT (Binance/Bybit) for data - same as production script
Correct timing logic:
  - Uses BTC as market proxy (not average of cryptos)
  - Gamma clamped to max(0.1, ...) not max(0.01, ...)
  - Signal for day X uses indicator[X-1] (yesterday's confirmed close)
  - Equity on day X = previous equity × return from close[X-2] to close[X-1]
  - Includes OPTION A/B selection block
"""

import numpy as np
import pandas as pd
import ccxt
import pandas_ta as ta
from tqdm import tqdm
import warnings
import time
from datetime import datetime, timedelta, timezone

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION & BASE PARAMETERS
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"

# Binance symbols (same as daily_update_emrs.py)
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

# Bybit for XAUT (Gold) - same as daily_update_emrs.py
BYBIT_ASSETS = {
    "GOLD": "XAUT/USDT",
}

ALL_ASSETS = {**BINANCE_ASSETS, **BYBIT_ASSETS}

# Base parameters from daily_update_emrs.py
BASE_PARAMS = {
    "HURST_LENGTH": {"value": 46, "type": int},
    "MOMENTUM_LENGTH": {"value": 22, "type": int},
    "LOOKBACK": {"value": 21, "type": int},
    "SMOOTHING": {"value": 16, "type": int},
    "LAG_GAMMA": {"value": 0.2803932015572149, "type": float},
    "LAG_ADAPTIVE": {"value": 59, "type": int}
}
#46,22,21,16,0.2803932015572149,59 # 11.57% score      1.75 Sharpe         2.4 Sortino               33.67% max DD   (50k)

# ==========================================
# 2. DATA LOADING (CCXT - matches daily_update_emrs.py)
# ==========================================

def fetch_ohlcv_full(exchange, symbol, timeframe='1d', since_date='2019-01-01'):
    """Fetch full OHLCV history by paginating."""
    since_ts = exchange.parse8601(f"{since_date}T00:00:00Z")
    all_candles = []
    limit = 1000
    
    while True:
        try:
            candles = exchange.fetch_ohlcv(symbol, timeframe, since=since_ts, limit=limit)
            if not candles:
                break
            all_candles.extend(candles)
            last_ts = candles[-1][0]
            since_ts = last_ts + 1
            if len(candles) < limit:
                break
            time.sleep(exchange.rateLimit / 1000)
        except Exception as e:
            print(f"    Error fetching {symbol}: {e}")
            break
    
    if not all_candles:
        return None
        
    df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.normalize()
    df.index = df.index.tz_localize(None)
    df = df[~df.index.duplicated(keep='last')]
    
    return df['close']


def fetch_all_data():
    """Fetch data from Binance and Bybit (same as daily_update_emrs.py)."""
    print("Initializing exchanges...")
    binance = ccxt.binance({'enableRateLimit': True})
    bybit = ccxt.bybit({'enableRateLimit': True})
    
    all_closes = {}
    
    print("\n--- Fetching from Binance ---")
    for name, symbol in BINANCE_ASSETS.items():
        try:
            print(f"  Fetching {name} ({symbol})...", end=" ")
            close_series = fetch_ohlcv_full(binance, symbol, '1d', DOWNLOAD_START)
            if close_series is not None and len(close_series) > 0:
                all_closes[name] = close_series
                print(f"{len(close_series)} candles")
            else:
                print("FAILED")
        except Exception as e:
            print(f"ERROR: {e}")
    
    print("\n--- Fetching from Bybit ---")
    for name, symbol in BYBIT_ASSETS.items():
        try:
            print(f"  Fetching {name} ({symbol})...", end=" ")
            close_series = fetch_ohlcv_full(bybit, symbol, '1d', DOWNLOAD_START)
            if close_series is not None and len(close_series) > 0:
                all_closes[name] = close_series
                print(f"{len(close_series)} candles")
            else:
                print("FAILED")
        except Exception as e:
            print(f"ERROR: {e}")
    
    return pd.DataFrame(all_closes)


print("--- 1. Downloading Data ---")
df_close = fetch_all_data()

if df_close.empty:
    print("ERROR: No data downloaded!")
    import sys
    sys.exit(1)

# CRITICAL: Use ffill only. No bfill (avoids look-ahead).
aligned = df_close.ffill()
aligned = aligned[aligned.index >= DOWNLOAD_START]
crypto_cols = [c for c in aligned.columns if c != "GOLD" and c in ALL_ASSETS]

print(f"\nData loaded: {aligned.shape}")
print(f"Crypto columns: {crypto_cols}")
print(f"Date range: {aligned.index[0].date()} to {aligned.index[-1].date()}")
if "GOLD" in aligned.columns:
    gold_first = aligned["GOLD"].first_valid_index()
    print(f"GOLD first valid: {gold_first}")

# ==========================================
# 3. HELPER FUNCTIONS (matches daily_update_emrs.py exactly)
# ==========================================

def calc_laguerre_adaptive(close_series, gamma, adaptive_len):
    """Laguerre filter with adaptive component - matches daily_update_emrs.py exactly."""
    prices = close_series.values
    n = len(prices)
    
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    
    rolling_std = close_series.rolling(adaptive_len).std().values  # NO min_periods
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
        
        # CRITICAL: Bounded Gamma (0.1 to 0.99) - NOT 0.01!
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
    """Hurst-adjusted momentum oscillator - matches daily_update_emrs.py exactly."""
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    
    for scale in range(2, 11):
        high = series.rolling(scale).max()  # NO min_periods
        low = series.rolling(scale).min()   # NO min_periods
        rng = high - low
        avg_range = rng.rolling(hurst_len).mean()  # NO min_periods
        stdev_val = series.rolling(scale).std()    # NO min_periods
        
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        
        rolling_hurst_sum += val.fillna(0)
        
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    
    momentum = ta.roc(series, length=momentum_len)
    if momentum is None:
        momentum = series.pct_change(momentum_len) * 100
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(lookback).max()  # NO min_periods
    lowest = adj_momentum.rolling(lookback).min()   # NO min_periods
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
# 4. SIMULATION LOGIC (MATCHES daily_update_emrs.py EXACTLY)
# ==========================================

def run_simulation(hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive):
    """
    Run simulation with CORRECT timing logic (matches daily_update_emrs.py):
    - Uses BTC as market proxy (NOT average of cryptos)
    - Signal for day X uses indicator[X-1] (yesterday's confirmed close)
    - Equity on day X = previous equity × return from close[X-2] to close[X-1]
    """
    try:
        # Calculate indicators on BTC (market proxy) - matches daily_update_emrs.py
        market_laguerre = calc_laguerre_adaptive(aligned["BTC"], lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0)
        
        asset_trends = {}
        for col in crypto_cols:
            asset_trends[col] = get_binary_trend(aligned[col], hurst_length, momentum_length, lookback, smoothing)
        
        # Gold indicator - handle first_valid_index properly (same as daily_update_emrs.py)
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
            
        # Pair Scores - NO .replace() or .ffill() on ratio
        pair_scores = {asset: pd.Series(0.0, index=aligned.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b:
                    continue
                ratio = aligned[asset_a] / aligned[asset_b]  # NO replace, NO ffill
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        # Convert to numpy for speed
        dates = aligned.index
        BUFFER = lookback + hurst_length + 20
        
        risk_on_arr = market_risk_on.values
        gold_lag_arr = gold_laguerre.values
        price = {col: aligned[col].values for col in aligned.columns}
        trend = {col: asset_trends[col].values for col in crypto_cols}
        score = {col: scores_df[col].values for col in crypto_cols}
        
        # =====================================================================
        # SIMULATION LOOP - MATCHES daily_update_emrs.py EXACTLY
        # =====================================================================
        equity = 1.0
        btc_eq = 1.0
        prev_hold = None  # What was held YESTERDAY -> generates today's return
        
        system_equity = []
        btc_equity = []
        
        for i in range(len(dates)):
            # Need i >= 2 to calculate returns (need i-1 and i-2)
            # Need i-1 >= BUFFER to have valid indicators at i-1
            if i < 2 or (i - 1) < BUFFER:
                system_equity.append(1.0)
                btc_equity.append(1.0)
                continue
            
            # ==================================================================
            # EQUITY: Return from what we held yesterday (prev_hold)
            # Return realized today = (close[i-1] - close[i-2]) / close[i-2]
            # ==================================================================
            if prev_hold is not None:
                p1 = price[prev_hold][i-1]  # Yesterday's close
                p2 = price[prev_hold][i-2]  # Day before yesterday's close
                if p2 > 0 and not np.isnan(p1) and not np.isnan(p2):
                    ret = (p1 - p2) / p2
                    equity *= (1 + ret)
            
            # BTC benchmark
            bp1 = price["BTC"][i-1]
            bp2 = price["BTC"][i-2]
            if bp2 > 0 and not np.isnan(bp1) and not np.isnan(bp2):
                btc_eq *= (1 + (bp1 - bp2) / bp2)
            
            system_equity.append(equity)
            btc_equity.append(btc_eq)
            
            # ==================================================================
            # SIGNAL: Use indicators at [i-1] (yesterday's CONFIRMED close)
            # This determines what to hold TODAY
            # ==================================================================
            
            # Valid assets check (using yesterday's data for 50-day lookback)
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
            
            # Get scores at i-1 and rank assets (highest score = best)
            curr_scores = {a: score[a][i-1] for a in valid_assets}
            sorted_assets = sorted(curr_scores.keys(), key=lambda x: curr_scores[x], reverse=True)
            
            # Risk on/off at i-1
            risk_on = risk_on_arr[i-1]
            
            # Gold signal at i-1
            gold_val = price["GOLD"][i-1] if "GOLD" in price else np.nan
            gold_up = (gold_lag_arr[i-1] == 1) if not np.isnan(gold_val) else False
            
            # ==================================================================
            # TARGET ASSET SELECTION - Choose ONE option below
            # ==================================================================
            
            hold_today = None
            
            # -----------------------------------------------------------------
            # OPTION A: TOP SCORER - Allocate to #1 ranked asset if in uptrend
            # -----------------------------------------------------------------
            # top_scorer = sorted_assets[0] if len(sorted_assets) > 0 else None
            # if risk_on and top_scorer is not None:
            #     if trend[top_scorer][i-1] == 1:
            #         hold_today = top_scorer
            # elif gold_up:
            #     hold_today = "GOLD"
            # -----------------------------------------------------------------
            
            # -----------------------------------------------------------------
            # OPTION B: SKIP TOP (current) - Skip #1, pick first in uptrend
            # -----------------------------------------------------------------
            candidates = sorted_assets[1:]  # Exclude top scorer
            if risk_on and len(candidates) > 0:
                for asset in candidates:
                    if trend[asset][i-1] == 1:
                        hold_today = asset
                        break
            elif gold_up:
                hold_today = "GOLD"
            # -----------------------------------------------------------------
            
            # Update for next iteration
            prev_hold = hold_today
        
        # =====================================================================
        # METRICS CALCULATION
        # =====================================================================
        equity_curve = pd.Series(system_equity, index=dates)
        btc_curve = pd.Series(btc_equity, index=dates)
        
        view = equity_curve[equity_curve.index >= OPTIMIZE_FROM]
        btc_view = btc_curve[btc_curve.index >= OPTIMIZE_FROM]
        
        if view.empty or view.iloc[0] <= 0:
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'btc_profit': 0.0}

        view = view / view.iloc[0]
        btc_view = btc_view / btc_view.iloc[0]
        
        daily_rets = view.pct_change().dropna()
        
        pos_sum = daily_rets[daily_rets > 0].sum()
        neg_sum = abs(daily_rets[daily_rets < 0].sum())
        
        # Calculate Omega
        omega = pos_sum / neg_sum if neg_sum != 0 else 0.0
        
        net_profit = (view.iloc[-1] - 1) * 100
        btc_profit = (btc_view.iloc[-1] - 1) * 100
        
        std_dev = daily_rets.std()
        sharpe = (daily_rets.mean() / std_dev) * np.sqrt(365) if std_dev > 1e-9 else 0.0
        
        # Sortino
        downside_rets = daily_rets[daily_rets < 0]
        downside_std = downside_rets.std()
        sortino = (daily_rets.mean() / downside_std) * np.sqrt(365) if downside_std > 1e-9 else 0.0
        
        running_max = view.cummax()
        drawdown = (view - running_max) / running_max
        max_drawdown = abs(drawdown.min())
        
        return {
            'omega': omega,
            'net_profit': net_profit,
            'sharpe': sharpe,
            'sortino': sortino,
            'max_drawdown': max_drawdown,
            'btc_profit': btc_profit
        }
        
    except Exception as e:
        print(f"Simulation error: {e}")
        import traceback
        traceback.print_exc()
        return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'btc_profit': 0.0}


# ==========================================
# 5. ROBUSTNESS CHECK LOGIC
# ==========================================

def perturb_parameter(param_name, base_value, param_type):
    """Returns list of tuples: (step, value)"""
    variations = []
    if param_type == int:
        # For integers, we vary by +/- 1 to +/- 5
        offsets = list(range(-5, 6))  # -5 to +5
        for off in offsets:
            val = base_value + off
            if val < 1:
                continue  # Skip invalid
            variations.append((off, val))
    else:
        # For floats, we vary by +/- 10% steps
        # -5 corresponds to 0.5x, 0 to 1.0x, +5 to 1.5x
        multipliers = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
        steps = list(range(-5, 6))
        
        for step, m in zip(steps, multipliers):
            val = base_value * m
            variations.append((step, val))
            
    return variations


def analyze_robustness(results_df):
    """Analyze robustness results and print formatted tables."""
    param_cvs = {} 
    
    # 1. Per-Parameter Tables
    for param_name in results_df['Parameter'].unique():
        sub_df = results_df[results_df['Parameter'] == param_name]
        metrics = ['Max Drawdown', 'Sortino', 'Sharpe', 'Net Profit', 'Omega']
        
        print(f"\n[{param_name}]")
        
        steps = list(range(-5, 6))
        header_str = f"{'Metric':<15} |"
        for s in steps:
            header_str += f" {s:>8} |"
        header_str += "  Average |  StDev  |  CV   |"
        
        print("-" * len(header_str))
        print(header_str)
        print("-" * len(header_str))
        
        param_cvs[param_name] = {}
        
        for metric in metrics:
            row_str = f"{metric:<15} |"
            step_map = dict(zip(sub_df['Step'], sub_df[metric]))
            
            row_vals = []
            for s in steps:
                val = step_map.get(s, np.nan)
                if np.isnan(val):
                    row_str += f" {'-':>8} |"
                else:
                    row_vals.append(val)
                    if metric in ['Max Drawdown', 'Net Profit']:
                        if metric == 'Max Drawdown':
                            row_str += f" {val:>7.2%} |"
                        else:
                            row_str += f" {val:>8.2f} |"
                    else:
                        row_str += f" {val:>8.2f} |"
            
            if row_vals:
                avg = np.mean(row_vals)
                std = np.std(row_vals)
                cv = std / abs(avg) if avg != 0 else 0.0
            else:
                avg, std, cv = 0, 0, 0
                
            param_cvs[param_name][metric] = cv
            
            if metric == 'Max Drawdown':
                row_str += f" {avg:>7.2%} | {std:>6.2%} | {cv:>5.2%} |"
            elif metric == 'Net Profit':
                row_str += f" {avg:>8.2f} | {std:>7.2f} | {cv:>5.2%} |"
            else:
                row_str += f" {avg:>8.2f} | {std:>7.2f} | {cv:>5.2%} |"
                
            print(row_str)
        print("-" * len(header_str))
            
    # 2. Variable Average CoV Table
    print("\n\n" + "="*40)
    print("Variable Average CoV")
    print("="*40)
    print(f"{'Variable':<20} | {'Average CV':<10}")
    print("-" * 35)
    
    metrics = ['Max Drawdown', 'Sortino', 'Sharpe', 'Net Profit', 'Omega']
    
    for m in metrics:
        m_cvs = [param_cvs[p][m] for p in param_cvs]
        avg_cv = np.mean(m_cvs)
        print(f"{m:<20} | {avg_cv:>9.2%}")
        
    # 3. Parameter Average CoV Table
    print("\n\n" + "="*40)
    print("Parameter Average CoV")
    print("="*40)
    print(f"{'Parameter':<20} | {'Average CV':<10}")
    print("-" * 35)
    
    param_final_scores = []
    
    for p in param_cvs:
        p_cvs = list(param_cvs[p].values())
        avg_p_cv = np.mean(p_cvs)
        param_final_scores.append(avg_p_cv)
        print(f"{p:<20} | {avg_p_cv:>9.2%}")
        
    # 4. Final Classification
    final_score = np.mean(param_final_scores)
    print("\n" + "="*40)
    print(f"Parameter Final: {final_score:.2%}")
    
    if final_score < 0.10:
        cls = "1st Class"
    elif final_score < 0.20:
        cls = "2nd Class"
    elif final_score < 0.30:
        cls = "3rd Class"
    else:
        cls = "Economy Class"
        
    print(f"Class: {cls}")
    print("="*40)


# ==========================================
# 6. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":
    all_results = []
    
    print("\n--- 2. Starting Robustness Check ---")
    print(f"Optimization period: {OPTIMIZE_FROM} onwards")
    
    # First, run base parameters to show baseline
    print("\n--- Baseline Results ---")
    base_args = {k: v["value"] for k, v in BASE_PARAMS.items()}
    base_res = run_simulation(
        hurst_length=base_args["HURST_LENGTH"],
        momentum_length=base_args["MOMENTUM_LENGTH"],
        lookback=base_args["LOOKBACK"],
        smoothing=base_args["SMOOTHING"],
        lag_gamma=base_args["LAG_GAMMA"],
        lag_adaptive=base_args["LAG_ADAPTIVE"]
    )
    print(f"  System Profit: {base_res['net_profit']:.2f}%")
    print(f"  BTC Profit:    {base_res['btc_profit']:.2f}%")
    print(f"  vs BTC:        {base_res['net_profit'] - base_res['btc_profit']:+.2f}%")
    print(f"  Sharpe:        {base_res['sharpe']:.2f}")
    print(f"  Sortino:       {base_res['sortino']:.2f}")
    print(f"  Max Drawdown:  {base_res['max_drawdown']:.2%}")
    
    print("\n--- 3. Parameter Perturbation ---")
    
    for param_name, config in BASE_PARAMS.items():
        base_val = config["value"]
        p_type = config["type"]
        
        print(f"\nTesting {param_name} (Base: {base_val})...")
        
        # Get list of (step, value)
        variations = perturb_parameter(param_name, base_val, p_type)
        
        for step, val in tqdm(variations, desc=param_name):
            # Construct args
            args = {k: v["value"] for k, v in BASE_PARAMS.items()}
            args[param_name] = val
            
            # Map args to function params
            res = run_simulation(
                hurst_length=args["HURST_LENGTH"],
                momentum_length=args["MOMENTUM_LENGTH"],
                lookback=args["LOOKBACK"],
                smoothing=args["SMOOTHING"],
                lag_gamma=args["LAG_GAMMA"],
                lag_adaptive=args["LAG_ADAPTIVE"]
            )
            
            all_results.append({
                "Parameter": param_name,
                "Step": step,
                "Value": val,
                "Omega": res['omega'],
                "Sharpe": res['sharpe'],
                "Sortino": res['sortino'],
                "Net Profit": res['net_profit'],
                "Max Drawdown": res['max_drawdown'],
                "BTC Profit": res['btc_profit']
            })
            
    # Save Results
    results_df = pd.DataFrame(all_results)
    results_df.to_csv("robustness_results.csv", index=False)
    print("\nResults saved to robustness_results.csv")
    
    # Analyze
    analyze_robustness(results_df)