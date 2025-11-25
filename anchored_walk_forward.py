import numpy as np
import pandas as pd
import yfinance as yf
import pandas_ta as ta
import optuna
import warnings
import scipy.stats as stats
from datetime import datetime, timedelta
from tqdm import tqdm

warnings.filterwarnings("ignore")

# ==========================================
# 1. CONFIGURATION
# ==========================================
DOWNLOAD_START = "2019-06-01"
ANCHOR_DATE = "2020-01-01"  # Start of the first training window
INITIAL_TRAIN_DAYS = 365    # Initial training window size
TEST_DAYS = 90              # Out-of-sample test window size
N_TRIALS = 50               # Number of Optuna trials per walk-forward step

# FIXED PARAMETERS
FIXED_LOOKBACK = 32
FIXED_SMOOTHING = 24
FIXED_ADAPTIVE = 60

# PORTFOLIO SETTINGS
TOP_N = 1                  # Hold top 3 assets
STOP_LOSS_PCT = 0.99        # 15% Trailing Stop Loss

ASSETS = {
    "BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
    "BNB": "BNB-USD", "DOGE": "DOGE-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
    "HYPE": "HYPE32196-USD", "SUI": "SUI-USD", "GOLD": "XAUT-USD"
}

# ==========================================
# 2. DATA LOADING & PREPROCESSING
# ==========================================
def load_data():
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
        return None, None, None

    # CRITICAL: Use ffill only. No bfill (avoids look-ahead).
    # EXCEPTION: Gold often has missing start data, so we bfill it specifically before general ffill
    if "GOLD" in df_close.columns:
        df_close["GOLD"] = df_close["GOLD"].bfill().ffill()

    aligned = df_close.ffill()
    aligned = aligned[aligned.index >= DOWNLOAD_START]
    
    crypto_cols = [c for c in aligned.columns if c != "GOLD" and c in ASSETS]
    market_index = aligned[crypto_cols].mean(axis=1, skipna=True)
    
    return aligned, crypto_cols, market_index

# ==========================================
# 3. STRATEGY LOGIC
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

def run_simulation(df, crypto_cols, market_idx, params, btc_trend=None, vol_filter=None):
    """
    Runs the simulation on the provided DataFrame slice `df`.
    Returns a dictionary of metrics and the equity curve.
    """
    hurst_length = params['hurst_length']
    momentum_length = params['momentum_length']
    lag_gamma = params['lag_gamma']
    
    # FIXED PARAMS
    lookback = FIXED_LOOKBACK
    smoothing = FIXED_SMOOTHING
    lag_adaptive = FIXED_ADAPTIVE

    try:
        # Indicators
        market_laguerre = calc_laguerre_adaptive(market_idx, lag_gamma, lag_adaptive)
        market_risk_on = (market_laguerre > 0)
        
        # Apply BTC Trend Filter if provided
        if btc_trend is not None:
            slice_btc_trend = btc_trend.loc[df.index]
            market_risk_on = market_risk_on & (slice_btc_trend == 1)
            
        # Apply Volatility Filter if provided
        if vol_filter is not None:
            slice_vol_filter = vol_filter.loc[df.index]
            # If Volatility is HIGH (filter=1), force market_risk_on to False
            market_risk_on = market_risk_on & (slice_vol_filter == 0)
        
        asset_trends = {}
        for col in crypto_cols:
            asset_trends[col] = get_binary_trend(df[col], hurst_length, momentum_length, lookback, smoothing)
            
        gold_laguerre = calc_laguerre_adaptive(df["GOLD"], lag_gamma, lag_adaptive) if "GOLD" in df.columns else pd.Series(0, index=df.index)
            
        # Pair Scores
        pair_scores = {asset: pd.Series(0.0, index=df.index) for asset in crypto_cols}
        for asset_a in crypto_cols:
            for asset_b in crypto_cols:
                if asset_a == asset_b: continue
                with np.errstate(divide='ignore', invalid='ignore'):
                    ratio = df[asset_a] / df[asset_b]
                score_series = calculate_hurst_oscillator(ratio, hurst_length, momentum_length, lookback, smoothing)
                pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)
                
        scores_df = pd.DataFrame(pair_scores)
        
        # Loop
        dates = df.index
        system_equity = [1.0]
        prev_equity = 1.0
        
        # PORTFOLIO STATE
        # holdings: dict {asset: amount} (amount is fraction of portfolio)
        # cash: float (fraction of portfolio)
        holdings = {} 
        cash = 1.0
        
        # STOP LOSS STATE
        # entry_highs: dict {asset: highest_price_since_entry}
        entry_highs = {}
        
        BUFFER = max(lookback, hurst_length, lag_adaptive) + 20
        
        market_risk_on_np = market_risk_on.values
        gold_laguerre_np = gold_laguerre.values
        price_map = {col: df[col].values for col in df.columns}
        trend_map = {col: asset_trends[col].values for col in crypto_cols}
        score_map = {col: scores_df[col].values for col in crypto_cols}
        
        for i in range(1, len(dates)):
            # 1. Calculate Portfolio Value Change based on yesterday's holdings
            daily_ret = 0.0
            
            # Calculate value of holdings
            current_holdings_value = 0.0
            for asset, weight in holdings.items():
                curr_p = price_map[asset][i]
                prev_p = price_map[asset][i-1]
                
                if not np.isnan(curr_p) and not np.isnan(prev_p) and prev_p != 0:
                    asset_ret = (curr_p - prev_p) / prev_p
                    current_holdings_value += weight * (1 + asset_ret)
                    
                    # Update High Watermark for Stop Loss
                    if asset in entry_highs:
                        entry_highs[asset] = max(entry_highs[asset], curr_p)
                else:
                    current_holdings_value += weight # Assume flat if missing data
            
            # Total Portfolio Value = Cash + Holdings Value
            # Since weights sum to (1-cash), and we track relative growth:
            # Actually, easier way:
            # Portfolio(t) = Portfolio(t-1) * (Sum(w_i * (1+r_i)) + cash)
            
            port_growth = current_holdings_value + cash
            prev_equity *= port_growth
            system_equity.append(prev_equity)
            
            if i < BUFFER:
                continue
                
            # 2. Check Stop Losses (Intraday/Close logic)
            # If stop hit, move that asset to cash immediately for next step
            assets_to_sell = []
            for asset in list(holdings.keys()):
                if asset == "GOLD": continue # No stop loss on Gold for now
                
                curr_p = price_map[asset][i]
                high_p = entry_highs.get(asset, curr_p)
                
                if high_p > 0:
                    dd = (curr_p - high_p) / high_p
                    if dd < -STOP_LOSS_PCT:
                        assets_to_sell.append(asset)
            
            # Execute Stops
            for asset in assets_to_sell:
                weight = holdings.pop(asset)
                cash += weight
                if asset in entry_highs: del entry_highs[asset]
                
            # 3. Rebalance / Signal Logic
            
            # Selection Candidates
            current_valid = [a for a in crypto_cols if not np.isnan(price_map[a][i])]
            candidates = []
            if len(current_valid) >= 2:
                current_scores = {a: score_map[a][i] for a in current_valid}
                # Sort by score
                sorted_assets = sorted(current_scores.keys(), key=lambda x: current_scores[x], reverse=True)
                # Take top N
                candidates = sorted_assets[:TOP_N]
            
            risk_on = market_risk_on_np[i]
            gold_val = price_map["GOLD"][i] if "GOLD" in price_map else np.nan
            gold_up = (gold_laguerre_np[i] == 1) if not np.isnan(gold_val) else False
            
            target_holdings = {}
            target_cash = 1.0
            
            if risk_on and candidates:
                # Filter candidates by individual trend
                valid_buys = [a for a in candidates if trend_map[a][i] == 1]
                
                if valid_buys:
                    weight_per_asset = 1.0 / len(valid_buys)
                    for asset in valid_buys:
                        target_holdings[asset] = weight_per_asset
                    target_cash = 0.0
                else:
                    # Risk on but no individual trends -> Cash
                    target_cash = 1.0
                    
            elif gold_up:
                target_holdings = {"GOLD": 1.0}
                target_cash = 0.0
            else:
                target_cash = 1.0
                
            # 4. Apply Target Holdings (Rebalance)
            # Note: In a real system, we might reduce turnover. Here we rebalance daily for simplicity.
            # However, to respect Stop Losses, we shouldn't re-buy a stopped asset immediately 
            # unless it's a fresh signal.
            # For simplicity in this vector-loop: We just apply the target.
            # But we need to reset entry_highs for NEW positions.
            
            new_holdings = target_holdings
            new_cash = target_cash
            
            # Update Entry Highs for new positions
            for asset in new_holdings:
                if asset not in holdings:
                    # New entry
                    entry_highs[asset] = price_map[asset][i]
                # If already held, keep existing high (don't reset)
            
            # Remove highs for exited positions
            for asset in list(entry_highs.keys()):
                if asset not in new_holdings:
                    del entry_highs[asset]
                    
            holdings = new_holdings
            cash = new_cash
            
        # Metrics
        equity_curve = pd.Series(system_equity, index=dates)
        
        daily_rets = equity_curve.pct_change().dropna()
        
        net_profit = (equity_curve.iloc[-1] - 1) * 100
        std_dev = daily_rets.std()
        sharpe = (daily_rets.mean() / std_dev) * np.sqrt(365) if std_dev > 1e-9 else 0.0
        running_max = equity_curve.cummax()
        drawdown = (equity_curve - running_max) / running_max
        max_drawdown = abs(drawdown.min())
        
        # OMEGA RATIO
        threshold = 0
        pos_sum = daily_rets[daily_rets > threshold].sum()
        neg_sum = abs(daily_rets[daily_rets < threshold].sum())
        omega = pos_sum / neg_sum if neg_sum != 0 else 0.0
        
        return {
            'net_profit': net_profit,
            'sharpe': sharpe,
            'max_drawdown': max_drawdown,
            'omega': omega,
            'equity_curve': equity_curve
        }
        
    except Exception as e:
        # print(f"Sim Error: {e}")
        return {
            'net_profit': -999.0,
            'sharpe': 0.0,
            'max_drawdown': 1.0,
            'omega': 0.0,
            'equity_curve': pd.Series()
        }

# ==========================================
# 4. DEFLATED SHARPE RATIO (DSR)
# ==========================================
def calculate_dsr(returns, n_trials_total):
    """
    Calculates the Deflated Sharpe Ratio (DSR).
    """
    if len(returns) < 2:
        return 0.0
        
    T = len(returns)
    SR = (returns.mean() / returns.std()) * np.sqrt(365)
    
    skew = stats.skew(returns)
    kurt = stats.kurtosis(returns, fisher=False) 
    
    gamma = 0.5772156649
    emsr = (1 - gamma) * stats.norm.ppf(1 - 1/n_trials_total) + gamma * stats.norm.ppf(1 - 1/(n_trials_total * np.e))
    
    numerator = (SR - emsr) * np.sqrt(T - 1)
    denominator = np.sqrt(1 - skew * SR + ((kurt - 1) / 4) * SR**2)
    
    if np.isnan(denominator) or denominator == 0:
        return 0.0
        
    dsr_stat = numerator / denominator
    dsr_prob = stats.norm.cdf(dsr_stat)
    
    return dsr_prob

# ==========================================
# 5. WALK-FORWARD ENGINE
# ==========================================

def objective(trial, df_train, crypto_cols, market_idx, btc_trend_train, vol_filter_train):
    params = {
        'hurst_length': trial.suggest_int('hurst_length', 5, 60),
        'momentum_length': trial.suggest_int('momentum_length', 5, 60),
        'lag_gamma': trial.suggest_float('lag_gamma', 0.1, 0.95),
    }
    
    metrics = run_simulation(df_train, crypto_cols, market_idx, params, btc_trend_train, vol_filter_train)
    return metrics['omega']

def run_anchored_walk_forward():
    # 1. Load Data
    aligned, crypto_cols, market_index = load_data()
    if aligned is None: return

    print(f"Data Range: {aligned.index[0]} to {aligned.index[-1]}")
    
    # Calculate BTC 200 SMA Regime Filter
    if "BTC" in aligned.columns:
        btc_price = aligned["BTC"]
        btc_sma_200 = btc_price.rolling(200).mean()
        btc_trend = (btc_price > btc_sma_200).astype(int)
    else:
        btc_trend = pd.Series(1, index=aligned.index)
        
    # Calculate Volatility Filter
    # Logic: If 20-day rolling volatility is > 95th percentile of the last 365 days, Risk Off.
    market_vol = market_index.rolling(20).std()
    vol_threshold = market_vol.rolling(365).quantile(0.95)
    # 1 if Vol > Threshold (High Risk), 0 otherwise
    vol_filter = (market_vol > vol_threshold).astype(int).fillna(0)
    
    # 2. Setup Dates
    start_date = pd.Timestamp(ANCHOR_DATE)
    end_date = aligned.index[-1]
    
    current_split_date = start_date + timedelta(days=INITIAL_TRAIN_DAYS)
    
    oos_equity_segments = []
    oos_returns = []
    
    step = 1
    total_optuna_trials = 0
    
    print("\n--- Starting Anchored Walk-Forward Analysis (PORTFOLIO + STOP LOSS) ---")
    print(f"Settings: Top {TOP_N} Assets, {STOP_LOSS_PCT*100}% Trailing Stop")
    print(f"Objective: Maximize Omega Ratio")
    print(f"Robustness: Top 5 Ensemble + BTC 200 SMA Filter + Volatility Filter")
    
    while current_split_date < end_date:
        test_end_date = current_split_date + timedelta(days=TEST_DAYS)
        if test_end_date > end_date:
            test_end_date = end_date
            
        print(f"\nStep {step}:")
        print(f"  Train: {start_date.date()} -> {current_split_date.date()}")
        print(f"  Test:  {current_split_date.date()} -> {test_end_date.date()}")
        
        # Slicing Data
        train_mask = (aligned.index >= start_date) & (aligned.index < current_split_date)
        test_mask = (aligned.index >= current_split_date) & (aligned.index <= test_end_date)
        
        df_train = aligned.loc[train_mask]
        df_test = aligned.loc[test_mask]
        
        idx_train = market_index.loc[train_mask]
        idx_test = market_index.loc[test_mask]
        
        btc_trend_train = btc_trend.loc[train_mask]
        vol_filter_train = vol_filter.loc[train_mask]
        
        if df_train.empty or df_test.empty:
            print("  [Skipping] Insufficient data.")
            break

        # OPTIMIZATION (In-Sample)
        study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))
        study.optimize(lambda t: objective(t, df_train, crypto_cols, idx_train, btc_trend_train, vol_filter_train), n_trials=N_TRIALS, show_progress_bar=False)
        
        # ENSEMBLING: Select Top 5 Trials
        completed_trials = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
        completed_trials.sort(key=lambda t: t.value, reverse=True)
        top_trials = completed_trials[:5]
        
        print(f"  Top {len(top_trials)} Params Selected (Best Omega: {top_trials[0].value:.2f})")
        
        total_optuna_trials += N_TRIALS
        
        # VALIDATION (Out-of-Sample)
        warmup_days = 150
        warmup_start = current_split_date - timedelta(days=warmup_days)
        
        test_with_warmup_mask = (aligned.index >= warmup_start) & (aligned.index <= test_end_date)
        df_test_warmup = aligned.loc[test_with_warmup_mask]
        idx_test_warmup = market_index.loc[test_with_warmup_mask]
        btc_trend_test_warmup = btc_trend.loc[test_with_warmup_mask]
        vol_filter_test_warmup = vol_filter.loc[test_with_warmup_mask]
        
        ensemble_curves = []
        
        for trial in top_trials:
            res = run_simulation(df_test_warmup, crypto_cols, idx_test_warmup, trial.params, btc_trend_test_warmup, vol_filter_test_warmup)
            
            # Extract ONLY the OOS portion of the equity curve
            full_curve = res['equity_curve']
            oos_curve = full_curve[full_curve.index >= current_split_date]
            
            if not oos_curve.empty:
                # Normalize this specific curve to start at 1.0 for the segment
                # We will average the normalized curves
                if oos_curve.iloc[0] != 0:
                     oos_curve_norm = oos_curve / oos_curve.iloc[0]
                     ensemble_curves.append(oos_curve_norm)
        
        if ensemble_curves:
            # Average the curves (Equal Weight Ensemble)
            # concat axis=1 then mean axis=1
            ensemble_df = pd.concat(ensemble_curves, axis=1)
            avg_curve = ensemble_df.mean(axis=1)
            
            # Chain to previous history
            if not oos_equity_segments:
                base_equity = 1.0
            else:
                base_equity = oos_equity_segments[-1].iloc[-1]
            
            # Rebase
            final_segment = avg_curve * base_equity
            
            oos_equity_segments.append(final_segment)
            
            # Store returns for DSR
            seg_rets = final_segment.pct_change().dropna()
            oos_returns.extend(seg_rets.values)
            
            print(f"  OOS Net Profit: {(final_segment.iloc[-1]/final_segment.iloc[0] - 1)*100:.2f}%")
        else:
            print("  [Warning] No valid OOS curves generated.")
        
        # Advance
        current_split_date = test_end_date
        step += 1
        
    # 3. Stitch Results
    if oos_equity_segments:
        final_equity_curve = pd.concat(oos_equity_segments)
        # Remove duplicates if any (at boundaries)
        final_equity_curve = final_equity_curve[~final_equity_curve.index.duplicated(keep='first')]
        
        # 4. Calculate Overall Metrics
        final_rets = final_equity_curve.pct_change().dropna()
        
        total_net_profit = (final_equity_curve.iloc[-1] - 1) * 100
        std_dev = final_rets.std()
        final_sharpe = (final_rets.mean() / std_dev) * np.sqrt(365) if std_dev > 0 else 0
        
        running_max = final_equity_curve.cummax()
        dd = (final_equity_curve - running_max) / running_max
        max_dd = abs(dd.min())
        
        # 5. Calculate DSR
        dsr_prob = calculate_dsr(final_rets, total_optuna_trials)
        
        print("\n" + "="*50)
        print("WALK-FORWARD ANALYSIS COMPLETE (PORTFOLIO MODE)")
        print("="*50)
        print(f"Total Steps: {step-1}")
        print(f"Total Optuna Trials: {total_optuna_trials}")
        print("-" * 30)
        print(f"Final Net Profit: {total_net_profit:.2f}%")
        print(f"Final Sharpe Ratio: {final_sharpe:.2f}")
        print(f"Max Drawdown:       {max_dd*100:.2f}%")
        print("-" * 30)
        print(f"Deflated Sharpe Ratio (DSR): {dsr_prob:.4f} ({(dsr_prob*100):.2f}%)")
        print("="*50)
        
        # Save to CSV
        # Save to CSV
        final_equity_curve.to_csv("walk_forward_equity_robust.csv")
        print("Saved equity curve to 'walk_forward_equity_robust.csv'")
        
    else:
        print("No OOS results generated.")

if __name__ == "__main__":
    run_anchored_walk_forward()
