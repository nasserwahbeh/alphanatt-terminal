import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import optuna
from tqdm import tqdm
import warnings
import sys

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"
N_TRIALS = 1000  # Adjust as needed (It will be slow!)

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# ==========================================
# 2. DATA LOADING
# ==========================================
print("--- 1. Downloading Data ---")
tickers = list(ASSETS.values())

try:
    df_all = yf.download(tickers, start=DOWNLOAD_START, progress=False, threads=True)
    
    if isinstance(df_all.columns, pd.MultiIndex):
        try:
            df_close = df_all['Close']
        except KeyError:
            df_close = df_all['Adj Close']
    else:
        df_close = df_all['Close'] if 'Close' in df_all.columns else df_all['Adj Close']

    if df_close.empty:
        raise ValueError("No data downloaded")

    ticker_to_name = {v: k for k, v in ASSETS.items()}
    df_close = df_close.rename(columns=ticker_to_name)
    
    for name in ASSETS.keys():
        if name not in df_close.columns:
            df_close[name] = np.nan

except Exception as e:
    print(f"Download failed: {e}")
    sys.exit(1)

# CRITICAL: Use ffill only. No bfill (avoids look-ahead).
aligned = df_close.ffill()
aligned = aligned[aligned.index >= DOWNLOAD_START]
crypto_cols = [c for c in aligned.columns if c != "GOLD" and c in ASSETS]
market_index = aligned[crypto_cols].mean(axis=1, skipna=True)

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
        if np.isnan(p):
            L0[i], L1[i], L2[i], L3[i] = L0[i-1], L1[i-1], L2[i-1], L3[i-1]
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
        
        # Bounded Gamma (0.01 to 0.99)
        ad_gamma = gamma * (1 + volatility[i] * 10)
        ad_gamma = min(0.99, max(0.01, ad_gamma))
        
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
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(lookback).max()
    lowest = adj_momentum.rolling(lookback).min()
    div = (highest - lowest).replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    
    return ta.ema(normalized, length=smoothing)

def get_binary_trend(series, hurst_len, momentum_len, lookback, smoothing):
    osc = calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing)
    return (osc > 0).astype(int)

# ==========================================
# 4. SIMULATION LOGIC
# ==========================================

def run_simulation(hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive):
    try:
        # Indicators
        market_laguerre = calc_laguerre_adaptive(market_index, lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0)
        
        asset_trends = {}
        for col in crypto_cols:
            asset_trends[col] = get_binary_trend(aligned[col], hurst_length, momentum_length, lookback, smoothing)
            
        gold_laguerre = calc_laguerre_adaptive(aligned["GOLD"], lag_gamma, lag_adaptive) if "GOLD" in aligned.columns else pd.Series(0, index=aligned.index)
            
        # Pair Scores
        pair_scores = {asset: pd.Series(0.0, index=aligned.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b: continue
                with np.errstate(divide='ignore', invalid='ignore'):
                    ratio = aligned[asset_a] / aligned[asset_b]
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        # Loop
        dates = aligned.index
        system_equity = [1.0]
        prev_equity = 1.0
        prev_holdings = []
        BUFFER = max(lookback, hurst_length, lag_adaptive) + 50
        
        market_risk_on_np = market_risk_on.values
        gold_laguerre_np = gold_laguerre.values
        price_map = {col: aligned[col].values for col in aligned.columns}
        trend_map = {col: asset_trends[col].values for col in crypto_cols}
        score_map = {col: scores_df[col].values for col in crypto_cols}
        
        for i in range(1, len(dates)):
            # Return calc
            daily_ret = 0.0
            if prev_holdings:
                asset = prev_holdings[0]
                curr_p = price_map[asset][i]
                prev_p = price_map[asset][i-1]
                if not np.isnan(curr_p) and not np.isnan(prev_p) and prev_p != 0:
                    daily_ret = (curr_p - prev_p) / prev_p
            
            prev_equity *= (1 + daily_ret)
            system_equity.append(prev_equity)

            if i < BUFFER:
                prev_holdings = []
                continue
                
            # Selection
            current_valid = [a for a in crypto_cols if not np.isnan(price_map[a][i])]
            if len(current_valid) < 2:
                prev_holdings = []
                continue
                
            current_scores = {a: score_map[a][i] for a in current_valid}
            candidates = sorted(current_scores.keys(), key=lambda x: current_scores[x], reverse=True)[1:] if current_scores else []

            risk_on = market_risk_on_np[i]
            gold_val = price_map["GOLD"][i] if "GOLD" in price_map else np.nan
            gold_up = (gold_laguerre_np[i] == 1) if not np.isnan(gold_val) else False
            
            selected = []
            if risk_on and candidates:
                for asset in candidates:
                    if trend_map[asset][i] == 1:
                        selected = [asset]
                        break
            elif gold_up:
                selected = ["GOLD"]
            
            prev_holdings = selected
            
        # Metrics
        equity_curve = pd.Series(system_equity, index=dates)
        view = equity_curve[equity_curve.index >= OPTIMIZE_FROM]
        
        if view.empty or view.iloc[0] <= 0:
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'max_drawdown': 1.0}

        view = view / view.iloc[0]
        daily_rets = view.pct_change().dropna()
        
        pos_sum = daily_rets[daily_rets > 0].sum()
        neg_sum = abs(daily_rets[daily_rets < 0].sum())
        
        # Calculate Omega
        omega = pos_sum / neg_sum if neg_sum != 0 else 0.0
        
        net_profit = (view.iloc[-1] - 1) * 100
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
            'max_drawdown': max_drawdown
        }
        
    except Exception as e:
        return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0}

# ==========================================
# 5. ROBUSTNESS ENGINE
# ==========================================

def perturb_parameter(base_value, param_type):
    # Returns list of values
    variations = []
    if param_type == int:
        offsets = list(range(-5, 6)) # -5 to +5
        for off in offsets:
            val = base_value + off
            if val < 1: continue 
            variations.append(val)
    else:
        multipliers = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
        for m in multipliers:
            val = base_value * m
            variations.append(val)
    return sorted(list(set(variations)))

def get_robustness_score(params):
    # params: dict of {name: value}
    # param_types: dict of {name: type}
    
    param_types = {
        "HURST_LENGTH": int,
        "MOMENTUM_LENGTH": int,
        "LOOKBACK": int,
        "SMOOTHING": int,
        "LAG_GAMMA": float,
        "LAG_ADAPTIVE": int
    }
    
    param_cvs = []
    
    for param_name, base_val in params.items():
        p_type = param_types[param_name]
        variations = perturb_parameter(base_val, p_type)
        
        results = []
        for val in variations:
            # Construct args
            args = params.copy()
            args[param_name] = val
            
            res = run_simulation(
                hurst_length=args["HURST_LENGTH"],
                momentum_length=args["MOMENTUM_LENGTH"],
                lookback=args["LOOKBACK"],
                smoothing=args["SMOOTHING"],
                lag_gamma=args["LAG_GAMMA"],
                lag_adaptive=args["LAG_ADAPTIVE"]
            )
            results.append(res)
            
        # Calculate CVs for this parameter
        df = pd.DataFrame(results)
        metrics = ['omega', 'sharpe', 'sortino', 'net_profit', 'max_drawdown']
        
        metric_cvs = []
        for m in metrics:
            mean_val = df[m].mean()
            std_val = df[m].std()
            if mean_val != 0:
                cv = abs(std_val / mean_val)
            else:
                cv = 0.0
            metric_cvs.append(cv)
            
        # Parameter Average CV
        param_avg_cv = np.mean(metric_cvs)
        param_cvs.append(param_avg_cv)
        
    # Final Score (Average of Parameter Average CVs)
    final_score = np.mean(param_cvs)
    return final_score

# ==========================================
# 6. OPTUNA OBJECTIVE
# ==========================================

def objective(trial):
    # Suggest Parameters
    hurst_length = trial.suggest_int('HURST_LENGTH', 10, 60)
    momentum_length = trial.suggest_int('MOMENTUM_LENGTH', 1, 30)
    lookback = trial.suggest_int('LOOKBACK', 10, 100)
    smoothing = trial.suggest_int('SMOOTHING', 1, 30)
    lag_gamma = trial.suggest_float('LAG_GAMMA', 0.1, 0.99)
    lag_adaptive = trial.suggest_int('LAG_ADAPTIVE', 10, 100)
    
    params = {
        "HURST_LENGTH": hurst_length,
        "MOMENTUM_LENGTH": momentum_length,
        "LOOKBACK": lookback,
        "SMOOTHING": smoothing,
        "LAG_GAMMA": lag_gamma,
        "LAG_ADAPTIVE": lag_adaptive
    }
    
    # 1. Base Simulation
    base_res = run_simulation(**{k.lower(): v for k, v in params.items()})
    net_profit = base_res['net_profit']
    max_drawdown = base_res['max_drawdown']
    
    # Filter: If not profitable, don't waste time on robustness check
    if net_profit <= 0:
        #return -1.0
        return -1000.0, 1.0 #Bad profit, bad robustness
    
    # Constraint: Max Drawdown must be 40% or below
    if max_drawdown > 0.40:
        print(f"Trial {trial.number}: Rejected due to Max Drawdown {max_drawdown:.2%} > 40%")
        return -1000.0, 1.0  # Bad drawdown, not acceptable
        
    # 2. Robustness Check
    print(f"Trial {trial.number}: Checking Robustness for Profit {net_profit:.2f}%...")
    score = get_robustness_score(params)
    print(f"Trial {trial.number}: Robustness Score = {score:.2%}")
    
    # Constraint: Must be 1st Class (< 10%)
    #if score > 0.10:
    #    # Penalize
    #    return -1.0
        
    #return net_profit
    return net_profit, score

# ==========================================
# 7. MAIN EXECUTION & REPORTING
# ==========================================

if __name__ == "__main__":
    print("--- Starting Robust Optimization ---")
    print("Multi-Objective: Max profit, Min robustness CV")
    
    study = optuna.create_study(directions=['maximize', 'minimize'])
    study.optimize(objective, n_trials=N_TRIALS, n_jobs=-1)
    
    print("\n" + "="*50)
    print("OPTIMIZATION COMPLETE")
    print("="*50)
    
    # Get Pareto-optimal solutions
    pareto_trials = study.best_trials
    
    if not pareto_trials:
        print("No profitable solutions found.")
        sys.exit(0)
    
    print(f"\nFound {len(pareto_trials)} Pareto-optimal solutions:")
    print(f"{'Trial':<8} {'Profit %':<12} {'CV Score':<12} {'Class':<15}")
    print("-" * 50)
    
    for trial in pareto_trials:
        profit = trial.values[0]
        cv = trial.values[1]
        
        if cv < 0.10: cls = "1st Class"
        elif cv < 0.20: cls = "2nd Class"
        elif cv < 0.30: cls = "3rd Class"
        else: cls = "Economy"
        
        print(f"{trial.number:<8} {profit:<12.2f} {cv:<12.2%} {cls:<15}")
    
    # Pick best solution based on class hierarchy
    first_class = [t for t in pareto_trials if t.values[1] < 0.10]
    second_class = [t for t in pareto_trials if 0.10 <= t.values[1] < 0.20]
    
    if first_class:
        best_trial = max(first_class, key=lambda t: t.values[0])
        print(f"\n✅ Best 1st Class Solution: Trial {best_trial.number}")
    elif second_class:
        best_trial = max(second_class, key=lambda t: t.values[0])
        print(f"\n⚠️ No 1st Class found. Best 2nd Class: Trial {best_trial.number}")
    else:
        best_trial = min(pareto_trials, key=lambda t: t.values[1])
        print(f"\n⚠️ No 1st/2nd Class found. Best robustness: Trial {best_trial.number}")
    
    best_params = best_trial.params
    best_profit = best_trial.values[0]
    best_cv = best_trial.values[1]
    
    print(f"\nProfit: {best_profit:.2f}%")
    print(f"CV Score: {best_cv:.2%}")
    print(f"Parameters: {best_params}")
    
    print("\n" + "="*50)
    print("Running Final Robustness Report for Best Parameters...")
    print("="*50)
    
    # Generate detailed results for best params
    all_results = []
    param_types = {
        "HURST_LENGTH": int, "MOMENTUM_LENGTH": int, "LOOKBACK": int,
        "SMOOTHING": int, "LAG_GAMMA": float, "LAG_ADAPTIVE": int
    }
    
    for param_name, base_val in best_params.items():
        p_type = param_types[param_name]
        
        # Get variations with steps
        variations = []
        if p_type == int:
            offsets = list(range(-5, 6))
            for off in offsets:
                val = base_val + off
                if val < 1: continue
                variations.append((off, val))
        else:
            multipliers = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
            steps = list(range(-5, 6))
            for step, m in zip(steps, multipliers):
                val = base_val * m
                variations.append((step, val))
        
        for step, val in variations:
            args = best_params.copy()
            args[param_name] = val
            
            res = run_simulation(**{k.lower(): v for k, v in args.items()})
            
            all_results.append({
                "Parameter": param_name,
                "Step": step,
                "Value": val,
                "Omega": res['omega'],
                "Sharpe": res['sharpe'],
                "Sortino": res['sortino'],
                "Net Profit": res['net_profit'],
                "Max Drawdown": res['max_drawdown']
            })
            
    results_df = pd.DataFrame(all_results)
    
    # PRINT REPORT
    param_cvs = {} 
    for param_name in results_df['Parameter'].unique():
        sub_df = results_df[results_df['Parameter'] == param_name]
        metrics = ['Max Drawdown', 'Sortino', 'Sharpe', 'Net Profit', 'Omega']
        print(f"\n[{param_name}]")
        steps = list(range(-5, 6))
        header_str = f"{'Metric':<15} |"
        for s in steps: header_str += f" {s:>8} |"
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
                if np.isnan(val): row_str += f" {'-':>8} |"
                else:
                    row_vals.append(val)
                    if metric in ['Max Drawdown', 'Net Profit']:
                        if metric == 'Max Drawdown': row_str += f" {val:>7.2%} |"
                        else: row_str += f" {val:>8.2f} |"
                    else: row_str += f" {val:>8.2f} |"
            if row_vals:
                avg = np.mean(row_vals)
                std = np.std(row_vals)
                cv = std / abs(avg) if avg != 0 else 0.0
            else: avg, std, cv = 0, 0, 0
            param_cvs[param_name][metric] = cv
            if metric == 'Max Drawdown': row_str += f" {avg:>7.2%} | {std:>6.2%} | {cv:>5.2%} |"
            elif metric == 'Net Profit': row_str += f" {avg:>8.2f} | {std:>7.2f} | {cv:>5.2%} |"
            else: row_str += f" {avg:>8.2f} | {std:>7.2f} | {cv:>5.2%} |"
            print(row_str)
        print("-" * len(header_str))
        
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
        
    final_score = np.mean(param_final_scores)
    print("\n" + "="*40)
    print(f"Parameter Final: {final_score:.2%}")
    if final_score < 0.10: cls = "1st Class"
    elif final_score < 0.20: cls = "2nd Class"
    elif final_score < 0.30: cls = "3rd Class"
    else: cls = "Economy Class"
    print(f"Class: {cls}")
    print("="*40)
    
    # Optional: Save all Pareto solutions to file
    print("\n" + "="*50)
    print("Saving all Pareto solutions to 'pareto_solutions.csv'")
    print("="*50)
    pareto_data = []
    for trial in pareto_trials:
        row = {
            'Trial': trial.number,
            'Profit': trial.values[0],
            'CV_Score': trial.values[1],
            **trial.params
        }
        pareto_data.append(row)
    pd.DataFrame(pareto_data).to_csv('pareto_solutions.csv', index=False)
    print("Done!")
