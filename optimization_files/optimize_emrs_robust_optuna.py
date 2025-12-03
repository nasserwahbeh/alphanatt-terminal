"""
EMRS Robust Optimization - v2 (Corrected Timing)

KEY FIXES:
- Hurst uses OPEN prices
- Laguerre uses CLOSE prices  
- Return: (close[i-1] - open[i-1]) / open[i-1]
- Signal: Laguerre from [i-1], Hurst from [i]
- No lookahead bias
"""

import numpy as np
import pandas as pd
import pandas_ta as ta

import optuna
from tqdm import tqdm
import warnings
import sys
import time
from datetime import datetime, timedelta, timezone

warnings.filterwarnings("ignore")
optuna.logging.set_verbosity(optuna.logging.WARNING)

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"
N_TRIALS = 750

SHEET_ID = "1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"

CRYPTO_ASSETS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "HYPE", "SUI"]


# ==========================================
# 2. DATA LOADING
# ==========================================

def fetch_all_data():
    """
    Fetch data from Google Sheet.
    Returns df_open and df_close DataFrames.
    
    Expected columns: time, TOTAL_close, GOLD_open, GOLD_close, BTC_open, BTC_close, ...
    """
    print(f"Fetching data from Google Sheets...", end=" ", flush=True)
    try:
        df = pd.read_csv(SHEET_URL)
        print(f"Done. {len(df)} rows.")
        print(f"  Columns: {list(df.columns)}")
        
        # Process timestamp
        df['timestamp'] = pd.to_datetime(df['time'], unit='s', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize().tz_localize(None)
        df = df[~df.index.duplicated(keep='last')]
        
        # Build separate open and close DataFrames
        open_cols = {}
        close_cols = {}
        
        # TOTAL only has close
        if 'TOTAL_close' in df.columns:
            close_cols['TOTAL'] = pd.to_numeric(df['TOTAL_close'], errors='coerce')
        
        # GOLD
        if 'GOLD_open' in df.columns:
            open_cols['GOLD'] = pd.to_numeric(df['GOLD_open'], errors='coerce')
        if 'GOLD_close' in df.columns:
            close_cols['GOLD'] = pd.to_numeric(df['GOLD_close'], errors='coerce')
        
        # Crypto assets
        for asset in CRYPTO_ASSETS:
            if f'{asset}_open' in df.columns:
                open_cols[asset] = pd.to_numeric(df[f'{asset}_open'], errors='coerce')
            if f'{asset}_close' in df.columns:
                close_cols[asset] = pd.to_numeric(df[f'{asset}_close'], errors='coerce')
        
        df_open = pd.DataFrame(open_cols)
        df_close = pd.DataFrame(close_cols)
        
        print(f"  Opens:  {list(df_open.columns)}")
        print(f"  Closes: {list(df_close.columns)}")
        
        return df_open, df_close
        
    except Exception as e:
        print(f"FAILED ({e})")
        return pd.DataFrame(), pd.DataFrame()


# ==========================================
# 3. INDICATORS
# ==========================================

def calc_laguerre_adaptive(close_series, gamma, adaptive_len):
    """Calculate Laguerre filter with adaptive component (uses CLOSE)."""
    prices = close_series.values
    n = len(prices)
    
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.full(n, np.nan)
    final_filter = np.zeros(n)
    error_cov = 1.0
    
    rolling_std = close_series.rolling(adaptive_len).std(ddof=0).values
    volatility = np.where((prices > 0) & ~np.isnan(rolling_std), rolling_std / prices, 0)
    
    noise_level = 0.5
    threshold = 0.001
    
    for i in range(1, n):
        p = prices[i]
        if np.isnan(p) or p <= 0:
            final_filter[i] = final_filter[i-1]
            estimate[i] = estimate[i-1]
            continue
        
        L0[i] = (1 - gamma) * p + gamma * L0[i-1]
        L1[i] = -gamma * L0[i] + L0[i-1] + gamma * L1[i-1]
        L2[i] = -gamma * L1[i] + L1[i-1] + gamma * L2[i-1]
        L3[i] = -gamma * L2[i] + L2[i-1] + gamma * L3[i-1]
        laguerre = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        if np.isnan(estimate[i-1]):
            estimate[i] = laguerre
            error_cov = 1.0
        else:
            pred_err = error_cov + noise_level * noise_level
            kg = pred_err / (pred_err + noise_level)
            estimate[i] = estimate[i-1] + kg * (laguerre - estimate[i-1])
            error_cov = (1 - kg) * pred_err
        
        ag = min(0.99, max(0.1, gamma * (1 + volatility[i] * 10)))
        L0_a[i] = (1 - ag) * p + ag * L0_a[i-1]
        L1_a[i] = -ag * L0_a[i] + L0_a[i-1] + ag * L1_a[i-1]
        L2_a[i] = -ag * L1_a[i] + L1_a[i-1] + ag * L2_a[i-1]
        L3_a[i] = -ag * L2_a[i] + L2_a[i-1] + ag * L3_a[i-1]
        adaptive = (L0_a[i] + 2*L1_a[i] + 2*L2_a[i] + L3_a[i]) / 6
        
        final_filter[i] = (estimate[i] + adaptive) / 2
    
    ff = pd.Series(final_filter, index=close_series.index)
    smoothed = ta.ema(ff, length=3)
    if smoothed is None:
        smoothed = ff
    
    filter_trend = smoothed > (smoothed.shift(1) + threshold)
    price_trend = (close_series > smoothed) & (close_series.shift(1) > smoothed.shift(1))
    
    return (filter_trend & price_trend).astype(int).fillna(0)


def calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing):
    """Calculate Hurst-adjusted momentum oscillator (uses OPEN)."""
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    
    for scale in range(2, 11):
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(hurst_len - scale + 1).mean()
        stdev_val = series.rolling(scale).std(ddof=0)
        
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
    """Get binary trend signal from Hurst oscillator."""
    osc = calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing)
    return (osc > 0).astype(int).fillna(0)


def calculate_ranks(scores_dict):
    """Pine-style ranking where ties get same rank."""
    assets = list(scores_dict.keys())
    ranks = {}
    for i, asset_i in enumerate(assets):
        rank = 1
        score_i = scores_dict[asset_i]
        for j, asset_j in enumerate(assets):
            if i != j and score_i < scores_dict[asset_j]:
                rank += 1
        ranks[asset_i] = rank
    return ranks


# ==========================================
# 4. SIMULATION (CORRECTED TIMING)
# ==========================================

def run_simulation(df_open, df_close, crypto_cols, hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive, debug=False):
    """
    Run simulation with CORRECT timing:
    - Hurst uses OPEN prices
    - Laguerre uses CLOSE prices
    - At iteration i (bar OPEN of day i):
        - Equity: (close[i-1] - open[i-1]) / open[i-1]
        - Signal: Laguerre[i-1], Hurst[i]
    """
    try:
        if "TOTAL" not in df_close.columns:
            if debug: print("CRITICAL ERROR: TOTAL index missing.")
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'vs_btc': 0.0}

        # --- LAGUERRE on CLOSES ---
        market_laguerre = calc_laguerre_adaptive(df_close["TOTAL"].ffill(), lag_gamma, lag_adaptive)
        
        # Gold Laguerre
        if "GOLD" in df_close.columns:
            gold_series = df_close["GOLD"].copy()
            first_valid = gold_series.first_valid_index()
            if first_valid is not None:
                gold_valid = gold_series.loc[first_valid:].ffill()
                gold_lag_valid = calc_laguerre_adaptive(gold_valid, lag_gamma, lag_adaptive)
                gold_laguerre = pd.Series(0, index=df_close.index, dtype=int)
                gold_laguerre.loc[gold_lag_valid.index] = gold_lag_valid.values
            else:
                gold_laguerre = pd.Series(0, index=df_close.index, dtype=int)
        else:
            gold_laguerre = pd.Series(0, index=df_close.index, dtype=int)
        
        # --- HURST TRENDS on OPENS ---
        asset_trends = {}
        for col in crypto_cols:
            if col in df_open.columns:
                asset_trends[col] = get_binary_trend(df_open[col].ffill(), hurst_length, momentum_length, lookback, smoothing)
            else:
                asset_trends[col] = pd.Series(0, index=df_open.index)
        
        # --- PAIR SCORES on OPENS ---
        pair_scores = {asset: pd.Series(0.0, index=df_open.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b:
                    continue
                if asset_a in df_open.columns and asset_b in df_open.columns:
                    ratio = df_open[asset_a].ffill() / df_open[asset_b].ffill()
                    score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                    pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
        
        scores_df = pd.DataFrame(pair_scores)
        
        # Convert to numpy arrays
        dates = df_close.index
        n_days = len(dates)
        BUFFER = 60
        
        open_price = {c: df_open[c].values if c in df_open.columns else np.full(n_days, np.nan) 
                      for c in crypto_cols + ["GOLD"]}
        close_price = {c: df_close[c].values if c in df_close.columns else np.full(n_days, np.nan) 
                       for c in crypto_cols + ["GOLD", "TOTAL"]}
        
        trend = {c: asset_trends[c].values for c in crypto_cols}
        score = {c: scores_df[c].values for c in crypto_cols}
        market_lag = market_laguerre.values
        gold_lag = gold_laguerre.values
        
        equity = 1.0
        btc_eq = 1.0
        
        prev_in_position = False
        prev_risk_off_gold = False
        prev_winners = []
        
        equity_curve = np.ones(n_days)
        btc_curve = np.ones(n_days)
        
        for i in range(n_days):
            # BTC Benchmark - yesterday's return
            if i > 0 and "BTC" in open_price and "BTC" in close_price:
                btc_o = open_price["BTC"][i-1]
                btc_c = close_price["BTC"][i-1]
                if btc_o > 0 and not np.isnan(btc_o) and not np.isnan(btc_c):
                    btc_eq *= (1 + (btc_c - btc_o) / btc_o)
            
            if i < BUFFER:
                equity_curve[i] = 1.0
                btc_curve[i] = btc_eq
                continue
            
            # EQUITY - yesterday's position return: (close[i-1] - open[i-1]) / open[i-1]
            if (prev_in_position or prev_risk_off_gold) and len(prev_winners) > 0:
                total_ret = 0.0
                for winner in prev_winners:
                    o = open_price[winner][i-1] if winner in open_price else np.nan
                    c = close_price[winner][i-1] if winner in close_price else np.nan
                    if o > 0 and not np.isnan(o) and not np.isnan(c):
                        total_ret += (c - o) / o
                if len(prev_winners) > 0:
                    equity *= (1 + total_ret / len(prev_winners))
            
            equity_curve[i] = equity
            btc_curve[i] = btc_eq
            
            # SIGNAL - Laguerre uses [i-1], Hurst uses [i]
            if i > 0:
                in_position = (market_lag[i-1] > 0)
                gold_risk_on = (gold_lag[i-1] == 1)
            else:
                in_position = False
                gold_risk_on = False
            
            risk_off_gold = (not in_position) and gold_risk_on
            
            current_winners = []
            
            if risk_off_gold:
                current_winners = ["GOLD"]
            else:
                # Valid assets based on today's open data
                valid = []
                for a in crypto_cols:
                    o = open_price[a][i] if a in open_price else np.nan
                    if not np.isnan(o) and o > 0:
                        valid.append(a)
                
                if len(valid) >= 2 and in_position:
                    # Hurst uses today's opens -> use [i]
                    curr_scores = {a: score[a][i] for a in valid}
                    ranks = calculate_ranks(curr_scores)
                    
                    # Skip rank 1, find first with trend == 1
                    for target_rank in range(2, 11):
                        for asset in valid:
                            if ranks[asset] == target_rank and trend[asset][i] == 1:
                                current_winners.append(asset)
                                break
                        if len(current_winners) >= 1:
                            break
            
            if len(current_winners) == 0:
                in_position = False
                risk_off_gold = False
            
            # Save state
            prev_in_position = in_position
            prev_risk_off_gold = risk_off_gold
            prev_winners = current_winners.copy()
        
        # Calculate metrics
        eq_series = pd.Series(equity_curve, index=dates)
        btc_series = pd.Series(btc_curve, index=dates)
        
        eq_view = eq_series[eq_series.index >= OPTIMIZE_FROM]
        btc_view = btc_series[btc_series.index >= OPTIMIZE_FROM]
        
        if eq_view.empty or eq_view.iloc[0] <= 0:
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'vs_btc': 0.0}

        eq_norm = eq_view / eq_view.iloc[0]
        btc_norm = btc_view / btc_view.iloc[0]
        
        daily_rets = eq_norm.pct_change().dropna()
        
        pos_sum = daily_rets[daily_rets > 0].sum()
        neg_sum = abs(daily_rets[daily_rets < 0].sum())
        omega = pos_sum / neg_sum if neg_sum > 0 else 0.0
        
        net_profit = (eq_norm.iloc[-1] - 1) * 100
        btc_profit = (btc_norm.iloc[-1] - 1) * 100
        vs_btc = net_profit - btc_profit
        
        std_dev = daily_rets.std()
        sharpe = (daily_rets.mean() / std_dev) * np.sqrt(365) if std_dev > 1e-9 else 0.0
        
        downside_rets = daily_rets[daily_rets < 0]
        downside_std = downside_rets.std() if len(downside_rets) > 0 else 0
        sortino = (daily_rets.mean() / downside_std) * np.sqrt(365) if downside_std > 1e-9 else 0.0
        
        running_max = eq_norm.cummax()
        drawdown = (eq_norm - running_max) / running_max
        max_drawdown = abs(drawdown.min())
        
        if debug:
            print(f"\n  System Equity: {eq_norm.iloc[-1]:.2f}x | BTC Equity: {btc_norm.iloc[-1]:.2f}x")
            print(f"  System Profit: {net_profit:.1f}% | BTC Profit: {btc_profit:.1f}%")
            print(f"  vs BTC: {vs_btc:+.1f}% | Max DD: {max_drawdown:.1%} | Sharpe: {sharpe:.2f}")
        
        return {
            'omega': omega,
            'net_profit': net_profit,
            'sharpe': sharpe,
            'sortino': sortino,
            'max_drawdown': max_drawdown,
            'vs_btc': vs_btc
        }
        
    except Exception as e:
        import traceback
        print(f"Simulation error: {e}")
        traceback.print_exc()
        return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'vs_btc': 0.0}


# ==========================================
# 5. ROBUSTNESS
# ==========================================

def get_robustness_score(df_open, df_close, crypto_cols, params):
    """Calculate robustness score by perturbing each parameter."""
    param_ranges = {
        "hurst_length": [params["hurst_length"] + d for d in [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5] if params["hurst_length"] + d > 0],
        "momentum_length": [params["momentum_length"] + d for d in [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5] if params["momentum_length"] + d > 0],
        "lookback": [params["lookback"] + d for d in [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5] if params["lookback"] + d > 0],
        "smoothing": [params["smoothing"] + d for d in [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5] if params["smoothing"] + d > 0],
        "lag_gamma": [params["lag_gamma"] * m for m in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]],
        "lag_adaptive": [params["lag_adaptive"] + d for d in [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5] if params["lag_adaptive"] + d > 0],
    }
    
    all_profits = []
    
    for param_name, variations in param_ranges.items():
        for val in variations:
            test_params = params.copy()
            test_params[param_name] = val
            
            if param_name == "lag_gamma":
                test_params[param_name] = max(0.1, min(0.99, test_params[param_name]))
            
            res = run_simulation(df_open, df_close, crypto_cols, **test_params)
            all_profits.append(res['net_profit'])
    
    profits = np.array(all_profits)
    mean_profit = profits.mean()
    std_profit = profits.std()
    
    if mean_profit > 0:
        cv = std_profit / mean_profit
    else:
        cv = 1.0
    
    return cv


# ==========================================
# 6. MAIN
# ==========================================

if __name__ == "__main__":
    print("=" * 60)
    print("EMRS Robust Optimization - v2 (Corrected Timing)")
    print("=" * 60)
    print("Hurst: OPEN prices | Laguerre: CLOSE prices")
    print("Return: (close - open) / open")
    print("=" * 60)
    
    # Load data
    print("\n--- 1. Downloading Data ---")
    df_open, df_close = fetch_all_data()

    if df_open.empty or df_close.empty:
        print("ERROR: No data downloaded!")
        sys.exit(1)

    # Fill and filter
    df_open = df_open.ffill()
    df_close = df_close.ffill()
    df_open = df_open[df_open.index >= DOWNLOAD_START]
    df_close = df_close[df_close.index >= DOWNLOAD_START]
    
    # Tradeable crypto columns (exclude GOLD and TOTAL)
    crypto_cols = [c for c in CRYPTO_ASSETS if c in df_open.columns]

    print(f"\nData loaded:")
    print(f"  Opens shape: {df_open.shape}")
    print(f"  Closes shape: {df_close.shape}")
    print(f"  Crypto columns (Tradable): {crypto_cols}")
    print(f"  Market Index: TOTAL present? {'TOTAL' in df_close.columns}")
    print(f"  Date range: {df_open.index[0].date()} to {df_open.index[-1].date()}")
    
    # Sanity test
    print("\n--- 2. Sanity Test ---")
    test_params = {
        "hurst_length": 20,
        "momentum_length": 14,
        "lookback": 50,
        "smoothing": 1,
        "lag_gamma": 0.5,
        "lag_adaptive": 20
    }

    print(f"Running test with known-good params: {test_params}")
    test_result = run_simulation(df_open, df_close, crypto_cols, **test_params, debug=True)
    print(f"Test result: {test_result}")
    
    if test_result['net_profit'] <= 0:
        print("\n⚠️  Known-good params show no profit - check data!")
    
    # Optimization
    print("\n--- 3. Starting Optimization ---")
    
    def objective(trial):
        params = {
            "hurst_length": trial.suggest_int('hurst_length', 5, 60),
            "momentum_length": trial.suggest_int('momentum_length', 5, 100),
            "lookback": trial.suggest_int('lookback', 5, 100),
            "smoothing": trial.suggest_int('smoothing', 1, 50),
            "lag_gamma": trial.suggest_float('lag_gamma', 0.1, 0.99),
            "lag_adaptive": trial.suggest_int('lag_adaptive', 5, 100),
        }
        
        res = run_simulation(df_open, df_close, crypto_cols, **params)
        net_profit = res['net_profit']
        max_dd = res['max_drawdown']
        
        if net_profit <= 0:
            return -1000.0, 1.0, 1.0
        
        if max_dd > 0.99:
            return -1000.0, 1.0, 1.0
        
        if net_profit > 0:
            cv = get_robustness_score(df_open, df_close, crypto_cols, params)
            print(f"  Trial {trial.number}: {net_profit:.1f}% profit, {max_dd:.1%} DD, CV={cv:.2%}")
        else:
            cv = 0.5
        
        return net_profit, cv, max_dd
    
    study = optuna.create_study(directions=['maximize', 'minimize', 'minimize'])
    study.optimize(objective, n_trials=N_TRIALS, show_progress_bar=True)
    
    # Results
    pareto_trials = study.best_trials
    
    print(f"\n--- 4. Results ---")
    print(f"Found {len(pareto_trials)} Pareto-optimal solutions")
    
    if pareto_trials:
        sorted_trials = sorted(pareto_trials, key=lambda t: t.values[0], reverse=True)
        
        print("\nTop 10 solutions:")
        for i, trial in enumerate(sorted_trials[:10]):
            profit, cv, max_dd = trial.values[0], trial.values[1], trial.values[2]
            print(f"  {i+1}. Trial {trial.number}: {profit:.1f}% profit, CV={cv:.2%}, DD={max_dd:.1%}")
            print(f"     Params: {trial.params}")
        
        best = sorted_trials[0]
        print(f"\n✅ Best Solution: Trial {best.number}")
        print(f"   Profit: {best.values[0]:.1f}%")
        print(f"   CV: {best.values[1]:.2%}")
        print(f"   DD: {best.values[2]:.1%}")
        print(f"   Params: {best.params}")
        
        results_df = pd.DataFrame([
            {'Trial': t.number, 'Profit': t.values[0], 'CV': t.values[1], 'DD': t.values[2], **t.params}
            for t in sorted_trials
        ])
        results_df.to_csv('emrs_pareto_solutions.csv', index=False)
        print("\nSaved to emrs_pareto_solutions.csv")
    else:
        print("\n❌ No profitable solutions found!")