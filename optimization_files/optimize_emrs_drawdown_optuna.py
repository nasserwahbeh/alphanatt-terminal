import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import optuna
import warnings
from tqdm import tqdm

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"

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
    
    # Handle MultiIndex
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
    
    # Ensure all columns exist
    for name in ASSETS.keys():
        if name not in df_close.columns:
            df_close[name] = np.nan

except Exception as e:
    print(f"Download failed: {e}")
    df_close = pd.DataFrame()

# CRITICAL FIX: Do NOT use bfill (backfill). It leaks future data.
# Only use ffill (forward fill) to propagate last known price.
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
    
    # Arrays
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
    
    # Pre-calculate volatility
    rolling_std = close_series.rolling(adaptive_len).std().values
    
    # Avoid divide by zero/NaN in volatility calc
    with np.errstate(divide='ignore', invalid='ignore'):
        volatility = np.nan_to_num(rolling_std / prices)

    # Initialize error covariance
    error_cov = 1.0

    for i in range(1, n):
        p = prices[i]
        
        # Skip calculation if price is NaN
        if np.isnan(p):
            L0[i], L1[i], L2[i], L3[i] = L0[i-1], L1[i-1], L2[i-1], L3[i-1]
            final_filter[i] = final_filter[i-1]
            continue

        # Standard Laguerre
        L0[i] = (1 - gamma) * p + gamma * L0[i-1]
        L1[i] = -gamma * L0[i] + L0[i-1] + gamma * L1[i-1]
        L2[i] = -gamma * L1[i] + L1[i-1] + gamma * L2[i-1]
        L3[i] = -gamma * L2[i] + L2[i-1] + gamma * L3[i-1]
        
        lag = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        # Kalman-like Adjustment
        prev_est = estimate[i-1] if i > 1 else lag
        pred_err = error_cov + 0.25 
        kg = pred_err / (pred_err + 0.5)
        estimate[i] = prev_est + kg * (lag - prev_est)
        error_cov = (1 - kg) * pred_err
        
        # Adaptive Laguerre
        ad_gamma = gamma * (1 + volatility[i] * 10)
        ad_gamma = min(0.99, max(0.01, ad_gamma)) # CRITICAL: Ensure bounded 0-1
        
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
    
    div = highest - lowest
    div = div.replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    
    oscillator = ta.ema(normalized, length=smoothing)
    return oscillator

def get_binary_trend(series, hurst_len, momentum_len, lookback, smoothing):
    osc = calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing)
    return (osc > 0).astype(int)

# ==========================================
# 4. SIMULATION LOGIC
# ==========================================

def run_simulation(hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive):
    try:
        # --- Indicators ---
        market_laguerre = calc_laguerre_adaptive(market_index, lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0)
        
        asset_trends = {}
        for col in crypto_cols:
            # FIX: Remove bfill. If data doesn't exist, trend is 0.
            temp = aligned[col]
            asset_trends[col] = get_binary_trend(temp, hurst_length, momentum_length, lookback, smoothing)
            
        if "GOLD" in aligned.columns:
            gold_laguerre = calc_laguerre_adaptive(aligned["GOLD"], lag_gamma, lag_adaptive)
        else:
            gold_laguerre = pd.Series(0, index=aligned.index)
            
        # --- Pair Scores ---
        pair_scores = {asset: pd.Series(0.0, index=aligned.index) for asset in crypto_cols}
        
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b: continue
                # FIX: Handle division by zero or NaN
                with np.errstate(divide='ignore', invalid='ignore'):
                    ratio = aligned[asset_a] / aligned[asset_b]
                
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        # --- Simulation Loop ---
        dates = aligned.index
        system_equity = [1.0]
        prev_equity = 1.0
        prev_holdings = []
        
        # Ensure buffer covers indicator warmup
        BUFFER = max(lookback, hurst_length, lag_adaptive) + 50
        
        market_risk_on_np = market_risk_on.values
        gold_laguerre_np = gold_laguerre.values
        
        price_map = {col: aligned[col].values for col in aligned.columns}
        trend_map = {col: asset_trends[col].values for col in crypto_cols}
        score_map = {col: scores_df[col].values for col in crypto_cols}
        
        for i in range(1, len(dates)):
            # 1. Update Equity based on PREVIOUS holdings (The trade made yesterday)
            daily_ret = 0.0
            if prev_holdings:
                asset = prev_holdings[0]
                curr_p = price_map[asset][i]
                prev_p = price_map[asset][i-1]
                
                # Only calculate return if both prices are valid
                if not np.isnan(curr_p) and not np.isnan(prev_p) and prev_p != 0:
                    daily_ret = (curr_p - prev_p) / prev_p
            
            prev_equity *= (1 + daily_ret)
            system_equity.append(prev_equity)

            # 2. Skip Trading during Warmup
            if i < BUFFER:
                prev_holdings = [] # Stay cash during warmup
                continue
                
            # 3. Determine NEW Signals for Tomorrow
            current_valid_assets = []
            for a in crypto_cols:
                p_now = price_map[a][i]
                # Only consider asset if price exists TODAY
                if not np.isnan(p_now):
                    current_valid_assets.append(a)
            
            if len(current_valid_assets) < 2:
                prev_holdings = []
                continue
                
            current_scores = {a: score_map[a][i] for a in current_valid_assets}
            
            candidates = []
            if current_scores:
                sorted_assets = sorted(current_scores.keys(), key=lambda x: current_scores[x], reverse=True)
                candidates = sorted_assets[1:] # Top 1 excluded as per logic

            risk_on = market_risk_on_np[i]
            gold_val = price_map["GOLD"][i] if "GOLD" in price_map else np.nan
            gold_up = (gold_laguerre_np[i] == 1) if not np.isnan(gold_val) else False
            
            selected = []
            
            if risk_on and len(candidates) > 0:
                for asset in candidates:
                    if trend_map[asset][i] == 1:
                        selected = [asset]
                        break
            elif gold_up: # Fallback to Gold
                selected = ["GOLD"]
            
            # Store selection for tomorrow's return calculation
            prev_holdings = selected
            
        # --- Metrics ---
        equity_curve = pd.Series(system_equity, index=dates)
        view = equity_curve[equity_curve.index >= OPTIMIZE_FROM]
        
        if view.empty or view.iloc[0] <= 0:
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'max_drawdown': 1.0}

        # Normalize view to start at 1.0 for correct DD calc
        view = view / view.iloc[0]
            
        daily_rets = view.pct_change().dropna()
        
        pos_sum = daily_rets[daily_rets > 0].sum()
        neg_sum = abs(daily_rets[daily_rets < 0].sum())
        omega = pos_sum / neg_sum if neg_sum != 0 else 0.0
        
        net_profit = (view.iloc[-1] - 1) * 100
        
        std_dev = daily_rets.std()
        sharpe = (daily_rets.mean() / std_dev) * np.sqrt(365) if std_dev > 1e-9 else 0.0
        
        running_max = view.cummax()
        drawdown = (view - running_max) / running_max
        max_drawdown = abs(drawdown.min())
        
        return {
            'omega': omega,
            'net_profit': net_profit,
            'sharpe': sharpe,
            'max_drawdown': max_drawdown
        }
        
    except Exception as e:
        return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'max_drawdown': 1.0}

# ==========================================
# 5. OPTUNA OBJECTIVE
# ==========================================

def objective(trial):
    hurst_length = trial.suggest_int('hurst_length', 5, 60)
    momentum_length = trial.suggest_int('momentum_length', 5, 60)
    lookback = trial.suggest_int('lookback', 10, 100)
    smoothing = trial.suggest_int('smoothing', 1, 15)
    
    # CRITICAL FIX: Gamma MUST be between 0 and 1.
    lag_gamma = trial.suggest_float('lag_gamma', 0.1, 0.95) 
    lag_adaptive = trial.suggest_int('lag_adaptive', 5, 100)
    
    metrics = run_simulation(hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive)
    return metrics['max_drawdown']

# ==========================================
# 6. RUN OPTIMIZATION
# ==========================================

if __name__ == "__main__":
    print("--- Optimizing EMRS (Corrected Logic) ---")
    
    study = optuna.create_study(direction='minimize', sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(objective, n_trials=100, show_progress_bar=True)
    
    print("\n" + "="*50)
    print("OPTIMIZATION COMPLETE")
    print("="*50)
    
    best_trial = study.best_trial
    best_metrics = run_simulation(**best_trial.params)
    
    print(f"\nBest Max Drawdown: {best_trial.value:.2f}")
    print("="*50)
    print("Performance Metrics:")
    print(f"  Omega Ratio:    {best_metrics['omega']:.2f}")
    print(f"  Sharpe Ratio:   {best_metrics['sharpe']:.2f}")
    print(f"  Max Drawdown:   {best_metrics['max_drawdown']*100:.2f}%")
    print(f"  Net Profit:     {best_metrics['net_profit']:.2f}%")
    print("="*50)
    print("Optimized Parameters:")
    for k, v in best_trial.params.items():
        print(f"  {k}: {v}")
    print("="*50)