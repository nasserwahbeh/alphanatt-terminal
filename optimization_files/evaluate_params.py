"""
EMRS Parameter Evaluation - TOTAL Index Version
- Uses yfinance for fast data loading of tradable assets
- Uses Google Sheet CSV for TOTAL index (Market Risk)
- Matches daily_update_emrs.py timing and logic exactly
"""

import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import warnings

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
OPTIMIZE_FROM = "2020-01-01"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo/export?format=csv"

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# Parameter sets to evaluate
PARAMS_LIST = [
    {'HURST_LENGTH': 46, 'MOMENTUM_LENGTH': 22, 'LOOKBACK': 21, 'SMOOTHING': 16, 'LAG_GAMMA': 0.2803932015572149, 'LAG_ADAPTIVE': 59},
]

# ==========================================
# 2. DATA LOADING
# ==========================================
print("--- Downloading Data ---")

def fetch_total_data(url):
    """Fetch TOTAL market cap data from Google Sheet CSV export."""
    print("Fetching TOTAL index from Google Sheets...")
    try:
        df = pd.read_csv(url)
        required_cols = ['time', 'close']
        if not all(col in df.columns for col in required_cols):
            print("TOTAL Download Failed: Missing columns")
            return None

        # Convert Unix timestamp to Datetime
        df['timestamp'] = pd.to_datetime(df['time'], unit='s', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize()
        df.index = df.index.tz_localize(None) # Remove tz to match yfinance
        df = df[~df.index.duplicated(keep='last')]
        return df['close']
    except Exception as e:
        print(f"TOTAL Download Failed: {e}")
        return None

# 1. Fetch YFinance Data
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
    
    # Ensure all assets exist
    for name in ASSETS.keys():
        if name not in df_close.columns:
            df_close[name] = np.nan
            
    # Normalize index
    df_close.index = df_close.index.tz_localize(None)

except Exception as e:
    print(f"YFinance Download failed: {e}")
    df_close = pd.DataFrame()

# 2. Fetch TOTAL Data
total_series = fetch_total_data(SHEET_URL)

# 3. Merge
if not df_close.empty and total_series is not None:
    # Join TOTAL to the dataframe
    df_close["TOTAL"] = total_series
    aligned = df_close.ffill()
    aligned = aligned[aligned.index >= DOWNLOAD_START]
else:
    print("Critical Data Error")
    aligned = pd.DataFrame()

# Crypto cols = Tradable assets (exclude GOLD and TOTAL)
crypto_cols = [c for c in aligned.columns if c not in ["GOLD", "TOTAL"] and c in ASSETS]

print(f"Data loaded: {aligned.shape}")
print(f"Crypto columns (Tradable): {crypto_cols}")
print(f"Market Index: TOTAL present? {'TOTAL' in aligned.columns}")
print(f"Date range: {aligned.index[0]} to {aligned.index[-1]}")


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
    """
    Run simulation with TOTAL index logic.
    """
    try:
        # Check if TOTAL is present
        if "TOTAL" not in aligned.columns:
            print("CRITICAL ERROR: TOTAL index missing.")
            return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'btc_profit': 0.0}

        # --- LOGIC CHANGE: Calculate Market Risk using TOTAL ---
        market_laguerre = calc_laguerre_adaptive(aligned["TOTAL"], lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0)
        
        asset_trends = {}
        for col in crypto_cols:
            asset_trends[col] = get_binary_trend(aligned[col], hurst_length, momentum_length, lookback, smoothing)
        
        # Gold indicator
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
            
        # Pair Scores
        pair_scores = {asset: pd.Series(0.0, index=aligned.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b:
                    continue
                ratio = aligned[asset_a] / aligned[asset_b]
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        # Simulation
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
            
            gold_val = price["GOLD"][i-1] if "GOLD" in price else np.nan
            gold_up = (gold_lag_arr[i-1] == 1) if not np.isnan(gold_val) else False
            
            hold_today = None
            
            # OPTION B: SKIP TOP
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
                    
        # Metrics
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
        omega = pos_sum / neg_sum if neg_sum != 0 else 0.0
        
        net_profit = (view.iloc[-1] - 1) * 100
        btc_profit = (btc_view.iloc[-1] - 1) * 100
        
        std_dev = daily_rets.std()
        sharpe = (daily_rets.mean() / std_dev) * np.sqrt(365) if std_dev > 1e-9 else 0.0
        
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
        return {'omega': 0.0, 'net_profit': 0.0, 'sharpe': 0.0, 'sortino': 0.0, 'max_drawdown': 1.0, 'btc_profit': 0.0}


# ==========================================
# 5. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":
    print(f"\n{'ID':<4} {'Profit %':<10} {'BTC %':<10} {'vs BTC':<10} {'Sharpe':<8} {'Sortino':<8} {'Omega':<8} {'Max DD %':<10}")
    print("-" * 90)
    
    for i, params in enumerate(PARAMS_LIST):
        res = run_simulation(
            hurst_length=params['HURST_LENGTH'],
            momentum_length=params['MOMENTUM_LENGTH'],
            lookback=params['LOOKBACK'],
            smoothing=params['SMOOTHING'],
            lag_gamma=params['LAG_GAMMA'],
            lag_adaptive=params['LAG_ADAPTIVE']
        )
        
        vs_btc = res['net_profit'] - res['btc_profit']
        
        print(f"{i+1:<4} {res['net_profit']:<10.2f} {res['btc_profit']:<10.2f} {vs_btc:<+10.2f} {res['sharpe']:<8.2f} {res['sortino']:<8.2f} {res['omega']:<8.2f} {res['max_drawdown']*100:<10.2f}")
    
    print("-" * 90)
    print("\nNote: Using yfinance data + TOTAL from Google Sheet")