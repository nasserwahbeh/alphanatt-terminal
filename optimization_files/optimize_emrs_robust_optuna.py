"""
EMRS Robust Optimization - TOTAL Index Version
- Market Index: TOTAL (from Google Sheet)
- HYPE fetched from Bybit linear perpetual
- GOLD fetched from Bybit spot
- Market Risk calculated on TOTAL, not BTC
"""

import numpy as np
import pandas as pd
import pandas_ta as ta
import requests
import optuna
from tqdm import tqdm
import warnings
import sys
import time
from datetime import datetime, timedelta, timezone
import io

warnings.filterwarnings("ignore")
optuna.logging.set_verbosity(optuna.logging.WARNING)

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"
N_TRIALS = 100 
SHEET_URL = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo/export?format=csv"

# Binance symbols
BINANCE_ASSETS = {
    "BTC": "BTCUSDT",
    "ETH": "ETHUSDT",
    "SOL": "SOLUSDT",
    "XRP": "XRPUSDT",
    "BNB": "BNBUSDT",
    "DOGE": "DOGEUSDT",
    "ADA": "ADAUSDT",
    "LINK": "LINKUSDT",
    "SUI": "SUIUSDT",
}

# Bybit assets (spot and linear perpetuals)
BYBIT_ASSETS = {
    "GOLD": ("XAUTUSDT", "spot"),      # Gold on spot
    "HYPE": ("HYPEUSDT", "linear"),    # HYPE on linear perpetual
}

# API endpoints
BINANCE_API = "https://api.binance.com/api/v3/klines"
BYBIT_API = "https://api.bybit.com/v5/market/kline"


# ==========================================
# 2. DATA LOADING
# ==========================================

def fetch_total_data(url):
    """Fetch TOTAL market cap data from Google Sheet CSV export."""
    print(f"  TOTAL (Google Sheet)...", end=" ", flush=True)
    try:
        df = pd.read_csv(url)
        
        # Ensure required columns exist
        required_cols = ['time', 'close']
        if not all(col in df.columns for col in required_cols):
            print("FAILED (Missing columns)")
            return None

        # Convert Unix timestamp (seconds) to Datetime
        df['timestamp'] = pd.to_datetime(df['time'], unit='s', utc=True)
        
        # Set index and normalize
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize()
        df.index = df.index.tz_localize(None)
        
        # Handle duplicates
        df = df[~df.index.duplicated(keep='last')]
        
        print(f"{len(df)} rows")
        return df['close']
        
    except Exception as e:
        print(f"FAILED ({e})")
        return None

def fetch_binance_klines(symbol: str, interval: str = "1d", since_date: str = "2019-01-01") -> pd.Series:
    """Fetch daily klines from Binance REST API."""
    start_dt = datetime.strptime(since_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    start_ms = int(start_dt.timestamp() * 1000)
    end_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    
    all_candles = []
    current_start = start_ms
    
    while current_start < end_ms:
        try:
            params = {
                "symbol": symbol,
                "interval": interval,
                "startTime": current_start,
                "endTime": end_ms,
                "limit": 1000,
            }
            
            response = requests.get(BINANCE_API, params=params, timeout=30)
            response.raise_for_status()
            klines = response.json()
            
            if not klines:
                break
            
            all_candles.extend(klines)
            current_start = klines[-1][0] + 1
            
            if len(klines) < 1000:
                break
            
            time.sleep(0.1)
            
        except Exception as e:
            print(f"    Error fetching {symbol}: {e}")
            break
    
    if not all_candles:
        return None
    
    df = pd.DataFrame(all_candles, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_volume', 'trades', 'taker_buy_base',
        'taker_buy_quote', 'ignore'
    ])
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df['close'] = df['close'].astype(float)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.normalize().tz_localize(None)
    df = df[~df.index.duplicated(keep='last')]
    
    return df['close']


def fetch_bybit_klines(symbol: str, interval: str = "D", since_date: str = "2019-01-01", category: str = "spot") -> pd.Series:
    """Fetch daily klines from Bybit REST API (supports spot and linear)."""
    start_dt = datetime.strptime(since_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    start_ms = int(start_dt.timestamp() * 1000)
    end_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    
    all_candles = []
    current_end = end_ms
    
    while True:
        try:
            params = {
                "category": category,
                "symbol": symbol,
                "interval": interval,
                "end": current_end,
                "limit": 1000,
            }
            
            response = requests.get(BYBIT_API, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if data.get("retCode") != 0:
                print(f"    Bybit error: {data.get('retMsg')}")
                break
            
            klines = data.get("result", {}).get("list", [])
            
            if not klines:
                break
            
            all_candles.extend(klines)
            oldest_ts = int(klines[-1][0])
            
            if oldest_ts <= start_ms:
                break
            
            current_end = oldest_ts - 1
            
            if len(klines) < 1000:
                break
            
            time.sleep(0.1)
            
        except Exception as e:
            print(f"    Error fetching {symbol}: {e}")
            break
    
    if not all_candles:
        return None
    
    df = pd.DataFrame(all_candles, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume', 'turnover'
    ])
    
    df['timestamp'] = pd.to_datetime(df['timestamp'].astype(int), unit='ms', utc=True)
    df['close'] = df['close'].astype(float)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.normalize().tz_localize(None)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep='last')]
    df = df[df.index >= since_date]
    
    return df['close']


def fetch_all_data():
    """Fetch data from Binance, Bybit, and Google Sheets."""
    all_closes = {}

    # 1. Fetch TOTAL Index
    print("\n--- Fetching TOTAL Index ---")
    total_series = fetch_total_data(SHEET_URL)
    if total_series is not None:
        all_closes['TOTAL'] = total_series
    
    # 2. Fetch Binance
    print("\n--- Fetching from Binance ---")
    for name, symbol in BINANCE_ASSETS.items():
        print(f"  {name}...", end=" ", flush=True)
        close_series = fetch_binance_klines(symbol, "1d", DOWNLOAD_START)
        if close_series is not None and len(close_series) > 0:
            all_closes[name] = close_series
            print(f"{len(close_series)} candles")
        else:
            print("FAILED")
    
    # 3. Fetch Bybit
    print("\n--- Fetching from Bybit ---")
    for name, (symbol, category) in BYBIT_ASSETS.items():
        print(f"  {name} ({category})...", end=" ", flush=True)
        close_series = fetch_bybit_klines(symbol, "D", DOWNLOAD_START, category=category)
        if close_series is not None and len(close_series) > 0:
            all_closes[name] = close_series
            print(f"{len(close_series)} candles")
        else:
            print("FAILED")
    
    return pd.DataFrame(all_closes)


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def calc_laguerre_adaptive(close_series, gamma, adaptive_len):
    """Calculate Laguerre filter with adaptive component."""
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
    """Calculate Hurst-adjusted momentum oscillator."""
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
    """Get binary trend signal from Hurst oscillator."""
    osc = calculate_hurst_oscillator(series, hurst_len, momentum_len, lookback, smoothing)
    return (osc > 0).astype(int).fillna(0)


# ==========================================
# 4. SIMULATION LOGIC (FIXED TIMING)
# ==========================================

def run_simulation(aligned, crypto_cols, hurst_length, momentum_length, lookback, smoothing, lag_gamma, lag_adaptive, debug=False):
    """
    Run simulation with TOTAL index logic.
    """
    try:
        # Check for TOTAL
        if "TOTAL" not in aligned.columns:
            if debug: print("CRITICAL ERROR: TOTAL index missing.")
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'vs_btc': 0.0}

        # --- LOGIC CHANGE: Calculate Market Risk using TOTAL ---
        market_laguerre = calc_laguerre_adaptive(aligned["TOTAL"], lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0).astype(int)
        
        asset_trends = {}
        for col in crypto_cols:
            asset_trends[col] = get_binary_trend(aligned[col], hurst_length, momentum_length, lookback, smoothing)
        
        # Gold Laguerre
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
            
        # Pair scores
        pair_scores = {asset: pd.Series(0.0, index=aligned.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b:
                    continue
                ratio = aligned[asset_a] / aligned[asset_b] 
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        # Convert to numpy
        dates = aligned.index
        n_days = len(dates)
        BUFFER = lookback + hurst_length + 20
        
        price = {col: aligned[col].values for col in aligned.columns}
        trend = {col: asset_trends[col].values for col in crypto_cols}
        score = {col: scores_df[col].values for col in crypto_cols}
        risk_on_arr = market_risk_on.values
        gold_lag_arr = gold_laguerre.values
        
        equity = 1.0
        btc_eq = 1.0
        prev_hold = None
        
        equity_curve = np.ones(n_days)
        btc_curve = np.ones(n_days)
        
        for i in range(n_days):
            if i < 2 or (i - 1) < BUFFER:
                equity_curve[i] = 1.0
                btc_curve[i] = 1.0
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
            
            equity_curve[i] = equity
            btc_curve[i] = btc_eq
            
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
            
            risk_on = risk_on_arr[i-1] == 1
            
            gold_val = price["GOLD"][i-1] if "GOLD" in price else np.nan
            gold_up = (gold_lag_arr[i-1] == 1) if not np.isnan(gold_val) else False
            
            hold_today = None
            
            # --- STRATEGY: OPTION B (SKIP TOP) ---
            candidates = sorted_assets[1:] 
            if risk_on and len(candidates) > 0:
                for asset in candidates:
                    if trend[asset][i-1] == 1:
                        hold_today = asset
                        break
            
            if (hold_today == None and gold_up):
                hold_today = "GOLD"

            elif gold_up:
                hold_today = "GOLD"
            
            prev_hold = hold_today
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
# 5. ROBUSTNESS (SIMPLIFIED)
# ==========================================

def get_robustness_score(aligned, crypto_cols, params):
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
            
            # Clamp gamma
            if param_name == "lag_gamma":
                test_params[param_name] = max(0.1, min(0.99, test_params[param_name]))
            
            res = run_simulation(aligned, crypto_cols, **test_params)
            all_profits.append(res['net_profit'])
    
    # CV of profits across perturbations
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
    print("EMRS Robust Optimization - TOTAL Index Version")
    print("=" * 60)
    
    # Load data
    print("\n--- 1. Downloading Data ---")
    df_close = fetch_all_data()

    if df_close.empty:
        print("ERROR: No data downloaded!")
        sys.exit(1)

    aligned = df_close.ffill()
    aligned = aligned[aligned.index >= DOWNLOAD_START]
    
    # --- CHANGE: Exclude TOTAL from crypto_cols so we don't buy it ---
    crypto_cols = [c for c in aligned.columns if c not in ["GOLD", "TOTAL"]]

    print(f"\nData loaded: {aligned.shape}")
    print(f"Crypto columns (Tradable): {crypto_cols}")
    print(f"Market Index: TOTAL present? {'TOTAL' in aligned.columns}")
    print(f"Date range: {aligned.index[0].date()} to {aligned.index[-1].date()}")
    
    # Quick sanity test with user's known-good parameters
    print("\n--- 2. Sanity Test ---")
    test_params = {
        "hurst_length": 53,
        "momentum_length": 26,
        "lookback": 28,
        "smoothing": 18,
        "lag_gamma": 0.19584249210273288,
        "lag_adaptive": 55
    }


    print(f"Running test with known-good params: {test_params}")
    test_result = run_simulation(aligned, crypto_cols, **test_params, debug=True)
    print(f"Test result: {test_result}")
    
    if test_result['net_profit'] <= 0:
        print("\n⚠️  Known-good params show no profit - something is wrong with data or logic!")
        print("Check that all assets are loading correctly.")
    
    # Optimization
    print("\n--- 3. Starting Optimization ---")
    
    def objective(trial):
        # Search around the known-good parameters
        params = {
            "hurst_length": trial.suggest_int('hurst_length', 30, 60),
            "momentum_length": trial.suggest_int('momentum_length', 15, 35),
            "lookback": trial.suggest_int('lookback', 20, 50),
            "smoothing": trial.suggest_int('smoothing', 15, 35),
            "lag_gamma": trial.suggest_float('lag_gamma', 0.15, 0.40),
            "lag_adaptive": trial.suggest_int('lag_adaptive', 40, 80),
        }
        
        res = run_simulation(aligned, crypto_cols, **params)
        net_profit = res['net_profit']
        max_dd = res['max_drawdown']
        
        # Relaxed constraints
        if net_profit <= 0:
            return -1000.0, 1.0
        
        if max_dd > 0.99: 
            return -1000.0, 1.0
        
        # Only check robustness for promising solutions
        if net_profit > 0: 
            cv = get_robustness_score(aligned, crypto_cols, params)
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
        # Sort by profit
        sorted_trials = sorted(pareto_trials, key=lambda t: t.values[0], reverse=True)
        
        print("\nTop 10 solutions:")
        for i, trial in enumerate(sorted_trials[:10]):
            profit, cv, max_dd = trial.values[0], trial.values[1], trial.values[2]
            print(f"  {i+1}. Trial {trial.number}: {profit:.1f}% profit, CV={cv:.2%}, DD={max_dd:.1%}")
            print(f"     Params: {trial.params}")
        
        # Best overall
        best = sorted_trials[0]
        print(f"\n✅ Best Solution: Trial {best.number}")
        print(f"   Profit: {best.values[0]:.1f}%")
        print(f"   CV: {best.values[1]:.2%}")
        print(f"   DD: {best.values[2]:.1%}")
        print(f"   Params: {best.params}")
        
        # Save results
        results_df = pd.DataFrame([
            {'Trial': t.number, 'Profit': t.values[0], 'CV': t.values[1], 'DD': t.values[2], **t.params} 
            for t in sorted_trials
        ])
        results_df.to_csv('emrs_pareto_solutions.csv', index=False)
        print("\nSaved to emrs_pareto_solutions.csv")
    else:
        print("\n❌ No profitable solutions found!")
        print("This might indicate the strategy doesn't work on this data, or needs different parameter ranges.")