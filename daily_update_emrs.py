"""
EMRS BACKTEST - FINAL VERSION v6

EXECUTION MODES:
- BAR_OPEN: Today's signal generated, equity pending (flat line for today)
- BAR_CLOSE: Full backtest with today's realized returns

OUTPUT CSV:
- In bar_open mode: Includes today's row with State=signal, Equity=yesterday's (pending)
- In bar_close mode: All data with realized returns
"""

import os
import numpy as np
import pandas as pd
import pandas_ta as ta
from datetime import datetime, timezone
from tqdm import tqdm
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# CONFIGURATION
# ==========================================
DOWNLOAD_START_DATE = "2019-06-01"
SIMULATION_START_DATE = "2020-01-01"
CSV_FILENAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backtest_results.csv")

SHEET_ID = "1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"
USE_LOCAL = False

# Pine Script Parameters
HURST_LENGTH = 20
MOMENTUM_LENGTH = 14
LOOKBACK = 50
SMOOTHING = 1
GAMMA = 0.5
ADAPTIVE_PERIOD = 20
NOISE_LEVEL = 0.5
THRESHOLD = 0.001

CRYPTO_ASSETS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "HYPE", "SUI"]


# ==========================================
# DATA LOADING
# ==========================================
def fetch_data():
    print("Fetching data from Google Sheets...")
    print(f"  URL: {SHEET_URL[:70]}...")
    
    try:
        df = pd.read_csv(SHEET_URL)
        print(f"  Downloaded {len(df)} rows")
    except Exception as e:
        print(f"  FAILED: {e}")
        raise
    
    print(f"  Columns: {list(df.columns)}")
    
    df['timestamp'] = pd.to_datetime(df['time'], unit='s', utc=True)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.normalize().tz_localize(None)
    df = df[~df.index.duplicated(keep='last')]
    
    # Check execution mode based on last row's closes
    last_row = df.iloc[-1]
    last_btc_close = last_row.get('BTC_close', np.nan)
    today_date = df.index[-1]
    
    print(f"  Last row date: {today_date}")
    print(f"  Last BTC_close: {last_btc_close} (type: {type(last_btc_close).__name__})")
    
    try:
        close_val = float(last_btc_close) if last_btc_close else 0
    except (ValueError, TypeError):
        close_val = 0
    
    if close_val == 0 or pd.isna(last_btc_close):
        execution_mode = "bar_open"
        print(f"  Mode: BAR OPEN (today's bar just opened, closes pending)")
    else:
        execution_mode = "bar_close"
        print(f"  Mode: BAR CLOSE (today's bar complete)")
    
    # Build DataFrames
    open_cols = {}
    close_cols = {}
    
    if 'TOTAL_close' in df.columns:
        close_cols['TOTAL'] = pd.to_numeric(df['TOTAL_close'], errors='coerce')
    
    if 'GOLD_open' in df.columns:
        open_cols['GOLD'] = pd.to_numeric(df['GOLD_open'], errors='coerce')
    if 'GOLD_close' in df.columns:
        close_cols['GOLD'] = pd.to_numeric(df['GOLD_close'], errors='coerce')
    
    for asset in CRYPTO_ASSETS:
        if f'{asset}_open' in df.columns:
            open_cols[asset] = pd.to_numeric(df[f'{asset}_open'], errors='coerce')
        if f'{asset}_close' in df.columns:
            close_cols[asset] = pd.to_numeric(df[f'{asset}_close'], errors='coerce')
    
    df_open = pd.DataFrame(open_cols)
    df_close = pd.DataFrame(close_cols)
    
    print(f"  Opens:  {list(df_open.columns)}")
    print(f"  Closes: {list(df_close.columns)}")
    
    return df_open, df_close, execution_mode, today_date


# ==========================================
# LAGUERRE FILTER (uses CLOSE)
# ==========================================
def calc_laguerre_adaptive(close_series):
    prices = close_series.values
    n = len(prices)
    
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.full(n, np.nan)
    final_filter = np.zeros(n)
    error_cov = 1.0
    
    rolling_std = close_series.rolling(ADAPTIVE_PERIOD).std(ddof=0).values
    volatility = np.where((prices > 0) & ~np.isnan(rolling_std), rolling_std / prices, 0)
    
    for i in range(1, n):
        p = prices[i]
        if np.isnan(p) or p <= 0:
            final_filter[i] = final_filter[i-1]
            estimate[i] = estimate[i-1]
            continue
        
        L0[i] = (1 - GAMMA) * p + GAMMA * L0[i-1]
        L1[i] = -GAMMA * L0[i] + L0[i-1] + GAMMA * L1[i-1]
        L2[i] = -GAMMA * L1[i] + L1[i-1] + GAMMA * L2[i-1]
        L3[i] = -GAMMA * L2[i] + L2[i-1] + GAMMA * L3[i-1]
        laguerre = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        if np.isnan(estimate[i-1]):
            estimate[i] = laguerre
            error_cov = 1.0
        else:
            pred_err = error_cov + NOISE_LEVEL * NOISE_LEVEL
            kg = pred_err / (pred_err + NOISE_LEVEL)
            estimate[i] = estimate[i-1] + kg * (laguerre - estimate[i-1])
            error_cov = (1 - kg) * pred_err
        
        ag = min(0.99, max(0.1, GAMMA * (1 + volatility[i] * 10)))
        L0_a[i] = (1 - ag) * p + ag * L0_a[i-1]
        L1_a[i] = -ag * L0_a[i] + L0_a[i-1] + ag * L1_a[i-1]
        L2_a[i] = -ag * L1_a[i] + L1_a[i-1] + ag * L2_a[i-1]
        L3_a[i] = -ag * L2_a[i] + L2_a[i-1] + ag * L3_a[i-1]
        adaptive = (L0_a[i] + 2*L1_a[i] + 2*L2_a[i] + L3_a[i]) / 6
        
        final_filter[i] = (estimate[i] + adaptive) / 2
    
    ff = pd.Series(final_filter, index=close_series.index)
    smoothed = ta.ema(ff, length=3)
    
    filter_trend = smoothed > (smoothed.shift(1) + THRESHOLD)
    price_trend = (close_series > smoothed) & (close_series.shift(1) > smoothed.shift(1))
    
    return (filter_trend & price_trend).astype(int)


# ==========================================
# HURST OSCILLATOR (uses OPEN)
# ==========================================
def calc_hurst_oscillator(src_series):
    src = src_series
    total_log_rs = pd.Series(0.0, index=src.index)
    
    for scale in range(2, 11):
        rolling_high = src.rolling(scale).max()
        rolling_low = src.rolling(scale).min()
        rolling_range = rolling_high - rolling_low
        
        window = HURST_LENGTH - scale + 1
        avg_range = rolling_range.rolling(window).mean()
        stdev = src.rolling(scale).std(ddof=0)
        
        with np.errstate(divide='ignore', invalid='ignore'):
            log_rs = np.log(avg_range / stdev) / np.log(scale)
        
        total_log_rs += log_rs.fillna(0)
    
    hurst = (total_log_rs / 9.0).clip(0, 1)
    momentum = ta.roc(src, length=MOMENTUM_LENGTH)
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(LOOKBACK).max()
    lowest = adj_momentum.rolling(LOOKBACK).min()
    range_val = (highest - lowest).replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / range_val - 0.5) * 200
    normalized = normalized.fillna(0)
    
    return ta.ema(normalized, length=SMOOTHING)


# ==========================================
# RANKING
# ==========================================
def calculate_ranks(scores_dict):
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
# GET LIVE SIGNAL (Bar Open Mode)
# ==========================================
def get_live_signal(df_open, df_close, crypto_cols):
    """
    Generate TODAY's signal at bar open.
    Uses today's opens for Hurst, yesterday's closes for Laguerre.
    """
    print("\n" + "="*60)
    print("LIVE SIGNAL (Bar Open Mode)")
    print("="*60)
    
    # Laguerre uses yesterday's closes (exclude last row)
    df_close_confirmed = df_close.iloc[:-1].copy()
    df_open_all = df_open.copy()
    
    print("\nCalculating indicators...")
    
    print("  Market Laguerre (yesterday's close)...", end=" ", flush=True)
    market_laguerre = calc_laguerre_adaptive(df_close_confirmed["TOTAL"].ffill())
    market_signal = market_laguerre.iloc[-1] if len(market_laguerre) > 0 else 0
    print(f"OK (signal={market_signal})")
    
    print("  Gold Laguerre (yesterday's close)...", end=" ", flush=True)
    if "GOLD" in df_close_confirmed.columns:
        gold_close = df_close_confirmed["GOLD"].ffill()
        gold_laguerre = calc_laguerre_adaptive(gold_close)
        gold_signal = gold_laguerre.iloc[-1] if len(gold_laguerre) > 0 else 0
    else:
        gold_signal = 0
    print(f"OK (signal={gold_signal})")
    
    print("  Asset trends (today's opens)...", end=" ", flush=True)
    asset_trends = {}
    for col in crypto_cols:
        if col in df_open_all.columns:
            osc = calc_hurst_oscillator(df_open_all[col].ffill())
            asset_trends[col] = 1 if osc.iloc[-1] > 0 else 0
        else:
            asset_trends[col] = 0
    print("OK")
    
    print("  Pair scores (today's opens)...")
    pair_scores = {}
    for a in crypto_cols:
        pair_scores[a] = 0.0
        for b in crypto_cols:
            if a != b and a in df_open_all.columns and b in df_open_all.columns:
                ratio = df_open_all[a].ffill() / df_open_all[b].ffill()
                osc = calc_hurst_oscillator(ratio)
                pair_scores[a] += osc.iloc[-1] if not pd.isna(osc.iloc[-1]) else 0
    
    in_position = (market_signal > 0)
    gold_risk_on = (gold_signal == 1)
    risk_off_gold = (not in_position) and gold_risk_on
    
    print(f"\n  Market Risk: {'ON' if in_position else 'OFF'}")
    print(f"  Gold Signal: {'UP' if gold_risk_on else 'DOWN'}")
    print(f"  Risk-Off Gold: {risk_off_gold}")
    
    if risk_off_gold:
        signal = "GOLD"
    else:
        valid = [a for a in crypto_cols if a in df_open_all.columns]
        if len(valid) >= 2 and in_position:
            curr_scores = {a: pair_scores[a] for a in valid}
            ranks = calculate_ranks(curr_scores)
            
            print(f"\n  Rankings:")
            sorted_by_rank = sorted(valid, key=lambda x: ranks[x])
            for a in sorted_by_rank:
                trend_str = "↑" if asset_trends[a] == 1 else "↓"
                print(f"    {a}: Rank {ranks[a]}, Score {curr_scores[a]:.2f}, Trend {trend_str}")
            
            signal = "CASH"
            for target_rank in range(2, 11):
                for asset in valid:
                    if ranks[asset] == target_rank and asset_trends[asset] == 1:
                        signal = asset
                        break
                if signal != "CASH":
                    break
        else:
            signal = "CASH"
    
    print(f"\n" + "="*60)
    print(f"TODAY'S SIGNAL: {signal}")
    print("="*60)
    
    return signal


# ==========================================
# BACKTEST (Lookahead Bias Fixed)
# ==========================================
def run_backtest(df_open, df_close, crypto_cols):
    """
    Full backtest simulating BAR OPEN execution.
    """
    print("\nCalculating indicators...")
    
    print("  TOTAL Laguerre (close)...", end=" ", flush=True)
    market_laguerre = calc_laguerre_adaptive(df_close["TOTAL"].ffill())
    print("OK")
    
    print("  GOLD Laguerre (close)...", end=" ", flush=True)
    if "GOLD" in df_close.columns:
        gold_close = df_close["GOLD"].copy()
        first_valid = gold_close.first_valid_index()
        if first_valid:
            gold_valid = gold_close.loc[first_valid:].ffill()
            gold_lag_valid = calc_laguerre_adaptive(gold_valid)
            gold_laguerre = pd.Series(0, index=df_close.index, dtype=int)
            gold_laguerre.loc[gold_lag_valid.index] = gold_lag_valid.values
        else:
            gold_laguerre = pd.Series(0, index=df_close.index, dtype=int)
    else:
        gold_laguerre = pd.Series(0, index=df_close.index, dtype=int)
    print("OK")
    
    print("  Asset trends (open)...", end=" ", flush=True)
    asset_trends = {}
    for col in crypto_cols:
        if col in df_open.columns:
            osc = calc_hurst_oscillator(df_open[col].ffill())
            asset_trends[col] = (osc > 0).astype(int)
        else:
            asset_trends[col] = pd.Series(0, index=df_open.index)
    print("OK")
    
    print("  Pair scores (open)...")
    pair_scores = {a: pd.Series(0.0, index=df_open.index) for a in crypto_cols}
    
    total_pairs = len(crypto_cols) * (len(crypto_cols) - 1)
    with tqdm(total=total_pairs, desc="  Pairs") as pbar:
        for a in crypto_cols:
            for b in crypto_cols:
                if a != b:
                    if a in df_open.columns and b in df_open.columns:
                        ratio = df_open[a].ffill() / df_open[b].ffill()
                        pair_scores[a] += calc_hurst_oscillator(ratio).fillna(0)
                    pbar.update(1)
    
    scores_df = pd.DataFrame(pair_scores)
    dates = df_close.index
    
    open_price = {c: df_open[c].values if c in df_open.columns else np.full(len(dates), np.nan) 
                  for c in crypto_cols + ["GOLD"]}
    close_price = {c: df_close[c].values if c in df_close.columns else np.full(len(dates), np.nan) 
                   for c in crypto_cols + ["GOLD", "TOTAL"]}
    
    trend = {c: asset_trends[c].values for c in crypto_cols}
    score = {c: scores_df[c].values for c in crypto_cols}
    market_lag = market_laguerre.values
    gold_lag = gold_laguerre.values
    
    BUFFER = 60
    equity = 1.0
    btc_eq = 1.0
    
    prev_in_position = False
    prev_risk_off_gold = False
    prev_winners = []
    
    rows = []
    
    print("\nRunning simulation...")
    for i in tqdm(range(len(dates)), desc="Sim"):
        date = dates[i]
        
        # BTC Benchmark - yesterday's return
        if i > 0 and "BTC" in open_price and "BTC" in close_price:
            btc_o = open_price["BTC"][i-1]
            btc_c = close_price["BTC"][i-1]
            if btc_o > 0 and not np.isnan(btc_o) and not np.isnan(btc_c):
                btc_eq *= (1 + (btc_c - btc_o) / btc_o)
        
        if i < BUFFER:
            rows.append({'Date': date, 'System_Equity': 1.0, 'BTC_Equity': btc_eq, 'State': 'WARMUP'})
            continue
        
        # Equity - yesterday's position return
        if (prev_in_position or prev_risk_off_gold) and len(prev_winners) > 0:
            total_ret = 0.0
            for winner in prev_winners:
                o = open_price[winner][i-1] if winner in open_price else np.nan
                c = close_price[winner][i-1] if winner in close_price else np.nan
                if o > 0 and not np.isnan(o) and not np.isnan(c):
                    total_ret += (c - o) / o
            if len(prev_winners) > 0:
                equity *= (1 + total_ret / len(prev_winners))
        
        # Signal - Laguerre uses [i-1], Hurst uses [i]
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
            valid = []
            for a in crypto_cols:
                o = open_price[a][i] if a in open_price else np.nan
                if not np.isnan(o) and o > 0:
                    valid.append(a)
            
            if len(valid) >= 2 and in_position:
                curr_scores = {a: score[a][i] for a in valid}
                ranks = calculate_ranks(curr_scores)
                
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
        
        state = current_winners[0] if current_winners else "CASH"
        rows.append({'Date': date, 'System_Equity': equity, 'BTC_Equity': btc_eq, 'State': state})
        
        prev_in_position = in_position
        prev_risk_off_gold = risk_off_gold
        prev_winners = current_winners.copy()
    
    return pd.DataFrame(rows)


# ==========================================
# MAIN
# ==========================================
def run_update():
    print("="*60)
    print("EMRS SYSTEM (v6 - With Pending Row Support)")
    print("="*60)
    
    try:
        df_open, df_close, execution_mode, today_date = fetch_data()
    except Exception as e:
        print(f"Error fetching data: {e}")
        return
    
    if df_open.empty or df_close.empty:
        print("ERROR: No data loaded. Check CSV column names.")
        return
    
    full_range = pd.date_range(start=df_open.index[0], end=datetime.now(timezone.utc).date(), freq='D')
    df_open = df_open.reindex(full_range).ffill()
    df_close = df_close.reindex(full_range).ffill()
    
    df_open = df_open[df_open.index >= DOWNLOAD_START_DATE]
    df_close = df_close[df_close.index >= DOWNLOAD_START_DATE]
    
    crypto_cols = [c for c in CRYPTO_ASSETS if c in df_open.columns]
    print(f"\nAssets: {crypto_cols}")
    
    if not crypto_cols:
        print("ERROR: No crypto assets found!")
        return
    
    if execution_mode == "bar_open":
        # ═══════════════════════════════════════════════════════════════
        # BAR OPEN MODE
        # 1. Generate today's signal
        # 2. Run backtest on confirmed data (excluding today)
        # 3. Append today's row with signal + pending equity (flat line)
        # ═══════════════════════════════════════════════════════════════
        
        signal = get_live_signal(df_open, df_close, crypto_cols)
        
        print("\nRunning backtest on confirmed data...")
        df_open_confirmed = df_open.iloc[:-1].copy()
        df_close_confirmed = df_close.iloc[:-1].copy()
        
        result = run_backtest(df_open_confirmed, df_close_confirmed, crypto_cols)
        result.set_index('Date', inplace=True)
        
        result = result[result.index >= SIMULATION_START_DATE].copy()
        if not result.empty:
            result['System_Equity'] /= result['System_Equity'].iloc[0]
            result['BTC_Equity'] /= result['BTC_Equity'].iloc[0]
        
        # Append today's row with PENDING status
        # Equity = yesterday's (flat line until bar closes)
        last_sys_eq = result['System_Equity'].iloc[-1] if not result.empty else 1.0
        last_btc_eq = result['BTC_Equity'].iloc[-1] if not result.empty else 1.0
        
        today_row = pd.DataFrame({
            'System_Equity': [last_sys_eq],
            'BTC_Equity': [last_btc_eq],
            'State': [signal]  # Today's allocation
        }, index=[today_date])
        
        result = pd.concat([result, today_row])
        
        print(f"\nSaving to {CSV_FILENAME}...")
        result.index.name = 'Date'  # Ensure index has a name
        result.to_csv(CSV_FILENAME)
        print(f"  Saved {len(result)} rows (including today's pending row)")
        print(f"  Today's signal: {signal}")
        print(f"  Today's equity: {last_sys_eq:.4f} (PENDING - flat until bar closes)")
        
        print(f"\nFinal: System={last_sys_eq:.4f}x, BTC={last_btc_eq:.4f}x")
        
        return signal
        
    else:
        # ═══════════════════════════════════════════════════════════════
        # BAR CLOSE MODE
        # Full backtest with all confirmed data
        # ═══════════════════════════════════════════════════════════════
        
        result = run_backtest(df_open, df_close, crypto_cols)
        result.set_index('Date', inplace=True)
        
        result = result[result.index >= SIMULATION_START_DATE].copy()
        if not result.empty:
            result['System_Equity'] /= result['System_Equity'].iloc[0]
            result['BTC_Equity'] /= result['BTC_Equity'].iloc[0]
        
        print(f"\nSaving to {CSV_FILENAME}...")
        result.index.name = 'Date'  # Ensure index has a name
        result.to_csv(CSV_FILENAME)
        print(f"  Saved {len(result)} rows")
        
        print("\n" + "="*60)
        print("BACKTEST RESULTS")
        print("="*60)
        
        print(f"\nAllocations:")
        for state, count in result['State'].value_counts().items():
            print(f"  {state}: {count}")
        
        print(f"\nLast 10 days:")
        print(result.tail(10))
        
        print(f"\nFinal: System={result['System_Equity'].iloc[-1]:.4f}x, BTC={result['BTC_Equity'].iloc[-1]:.4f}x")
        
        return result


if __name__ == "__main__":
    run_update()