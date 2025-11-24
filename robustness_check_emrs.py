import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
from tqdm import tqdm
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION & BASE PARAMETERS
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# Base parameters from daily_update_emrs.py
BASE_PARAMS = {
    "HURST_LENGTH": {"value": 56, "type": int},
    "MOMENTUM_LENGTH": {"value": 28, "type": int},
    "LOOKBACK": {"value": 86, "type": int},
    "SMOOTHING": {"value": 6, "type": int},
    "LAG_GAMMA": {"value": 0.36480003937535865, "type": float},
    "LAG_ADAPTIVE": {"value": 77, "type": int}
}

#{'HURST_LENGTH': 54, 'MOMENTUM_LENGTH': 24, 'LOOKBACK': 19, 'SMOOTHING': 20, 'LAG_GAMMA': 0.19060890747488138, 'LAG_ADAPTIVE': 23},
#5 is 13.72%


#{'HURST_LENGTH': 56, 'MOMENTUM_LENGTH': 28, 'LOOKBACK': 86, 'SMOOTHING': 6, 'LAG_GAMMA': 0.36480003937535865, 'LAG_ADAPTIVE': 77},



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
    df_close = pd.DataFrame()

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
# 5. ROBUSTNESS CHECK LOGIC
# ==========================================

def perturb_parameter(param_name, base_value, param_type):
    # Returns list of tuples: (step, value)
    variations = []
    if param_type == int:
        # For integers, we vary by +/- 1 to +/- 5
        offsets = list(range(-5, 6)) # -5 to +5
        for off in offsets:
            val = base_value + off
            if val < 1: continue # Skip invalid
            variations.append((off, val))
    else:
        # For floats, we vary by +/- 10% steps
        # -5 corresponds to 0.5x, 0 to 1.0x, +5 to 1.5x
        # Steps: 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5
        multipliers = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]
        steps = list(range(-5, 6))
        
        for step, m in zip(steps, multipliers):
            val = base_value * m
            variations.append((step, val))
            
    return variations

def analyze_robustness(results_df):
    # Storage for summary tables
    # param_cvs[param_name][metric_name] = cv_value
    param_cvs = {} 
    
    # 1. Per-Parameter Tables
    for param_name in results_df['Parameter'].unique():
        sub_df = results_df[results_df['Parameter'] == param_name]
        
        # Pivot: Index=Metric, Columns=Step
        # We need to handle metrics as rows.
        metrics = ['Max Drawdown', 'Sortino', 'Sharpe', 'Net Profit', 'Omega']
        
        print(f"\n[{param_name}]")
        
        # Header
        # Steps are -5 to +5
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
            
            # Get values for this metric across steps
            # Create a map step -> value
            step_map = dict(zip(sub_df['Step'], sub_df[metric]))
            
            row_vals = []
            for s in steps:
                val = step_map.get(s, np.nan)
                if np.isnan(val):
                    row_str += f" {'-':>8} |"
                else:
                    row_vals.append(val)
                    # Format: % for DD and Profit, float for others
                    if metric in ['Max Drawdown', 'Net Profit']:
                        # DD is 0.xx, Profit is 100.xx
                        if metric == 'Max Drawdown':
                            row_str += f" {val:>7.2%} |"
                        else:
                            row_str += f" {val:>8.2f} |"
                    else:
                        row_str += f" {val:>8.2f} |"
            
            # Stats
            if row_vals:
                avg = np.mean(row_vals)
                std = np.std(row_vals)
                cv = std / abs(avg) if avg != 0 else 0.0
            else:
                avg, std, cv = 0, 0, 0
                
            param_cvs[param_name][metric] = cv
            
            # Format stats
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
        # Collect CVs for this metric from all params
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
        # Average of all metric CVs for this parameter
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
    
    print("--- 2. Starting Robustness Check ---")
    
    for param_name, config in BASE_PARAMS.items():
        base_val = config["value"]
        p_type = config["type"]
        
        print(f"\nTesting {param_name} (Base: {base_val})...")
        
        # Get list of (step, value)
        variations = perturb_parameter(param_name, base_val, p_type)
        
        for step, val in tqdm(variations):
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
                "Max Drawdown": res['max_drawdown']
            })
            
    # Save Results
    results_df = pd.DataFrame(all_results)
    results_df.to_csv("robustness_results.csv", index=False)
    print("\nResults saved to robustness_results.csv")
    
    # Analyze
    analyze_robustness(results_df)
