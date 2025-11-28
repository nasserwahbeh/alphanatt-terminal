"""
EMRS Parameter Evaluation - Quick Test Script
Uses yfinance for fast data loading (no API keys needed)
Matches daily_update_emrs.py timing and logic exactly:
  - Uses BTC as market proxy (not average of cryptos)
  - Gamma clamped to max(0.1, ...) not max(0.01, ...)
  - Correct timing: signal at [i-1], returns from [i-2] to [i-1]
  - Includes OPTION A/B selection block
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

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# Parameter sets to evaluate
PARAMS_LIST = [
    {'HURST_LENGTH': 46, 'MOMENTUM_LENGTH': 22, 'LOOKBACK': 21, 'SMOOTHING': 16, 'LAG_GAMMA': 0.2803932015572149, 'LAG_ADAPTIVE': 59},
]

#46,22,21,16,0.2803932015572149,59 # 11.57% score      1.75 Sharpe         2.4 Sortino               33.67% max DD   (50k)

# ==========================================
# 2. DATA LOADING
# ==========================================
print("--- Downloading Data ---")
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

aligned = df_close.ffill()
aligned = aligned[aligned.index >= DOWNLOAD_START]
crypto_cols = [c for c in aligned.columns if c != "GOLD" and c in ASSETS]

print(f"Data loaded: {aligned.shape}")
print(f"Crypto columns: {crypto_cols}")
print(f"Date range: {aligned.index[0]} to {aligned.index[-1]}")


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
# 4. SIMULATION LOGIC (matches daily_update_emrs.py exactly)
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
        
        # Simulation (matches daily_update_emrs.py exactly)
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
            # Return on day i-1 = (close[i-1] - close[i-2]) / close[i-2]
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
            
            # Valid assets check (using yesterday's data)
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
    print("\nNote: Using yfinance data (may differ slightly from CCXT/Binance data)")