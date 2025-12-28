"""
EMRS BACKTEST - EXACT LINE-BY-LINE PINE TRANSLATION
====================================================

Pine data access patterns:
- open[0] = day X's open price
- barstate.isconfirmed ? close : close[1] = if on day X unconfirmed, use day X-1's close

For backtest simulation (all bars confirmed):
- We simulate bar-by-bar
- On bar i, Laguerre/Hurst are calculated using closes up to bar i-1 (confirmed)
- Signal on bar i determines what to hold on bar i
- Equity on bar i uses bar i's open→close for bar i-1's winners
"""

import os
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
from tqdm import tqdm
from dotenv import load_dotenv
from numba import njit, prange

load_dotenv()

# Import CoinGecko client for crypto prices
try:
    from coingecko_client import CoinGeckoClient, COIN_ID_MAP
    HAS_COINGECKO = True
except ImportError:
    HAS_COINGECKO = False
    print("CoinGecko client not available, using Google Sheets only")

# ==========================================
# CONFIGURATION - Exact Pine match
# ==========================================
DOWNLOAD_START_DATE = "2019-06-01"
SIMULATION_START_DATE = "2020-01-01"
CSV_FILENAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backtest_results.csv")

# Google Sheets for TOTALES data (keep for market regime signal)
SHEET_ID = "1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"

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


def fetch_data():
    """
    Fetch price data:
    - TOTALES: from Google Sheets (for market regime signal)
    - Crypto/Gold: from CoinGecko (primary) or Google Sheets (fallback)
    """
    print("Fetching data...")
    
    # Always fetch TOTALES from Google Sheets (not available on CoinGecko)
    print("  Fetching TOTALES from Google Sheets...")
    sheets_df = pd.read_csv(SHEET_URL)
    sheets_df['timestamp'] = pd.to_datetime(sheets_df['time'], unit='s', utc=True)
    sheets_df.set_index('timestamp', inplace=True)
    sheets_df.index = sheets_df.index.normalize().tz_localize(None)
    sheets_df = sheets_df[~sheets_df.index.duplicated(keep='last')]
    
    last_btc_close = sheets_df.iloc[-1].get('BTC_close', np.nan)
    today_date = sheets_df.index[-1]
    
    try:
        close_val = float(last_btc_close) if last_btc_close else 0
    except:
        close_val = 0
    
    execution_mode = "bar_open" if (close_val == 0 or pd.isna(last_btc_close)) else "bar_close"
    print(f"  Mode: {execution_mode.upper()}, Last date: {today_date}")
    
    open_cols = {}
    close_cols = {}
    
    # TOTALES always from Sheets (per user request - not migrated)
    if 'TOTAL_close' in sheets_df.columns:
        close_cols['TOTAL'] = pd.to_numeric(sheets_df['TOTAL_close'], errors='coerce')
    
    # Try CoinGecko for crypto and gold prices
    use_coingecko = HAS_COINGECKO
    if use_coingecko:
        try:
            cg_client = CoinGeckoClient()
            start_date = DOWNLOAD_START_DATE
            end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            
            # Fetch GOLD from CoinGecko
            print("  Fetching GOLD from CoinGecko...")
            gold_df = cg_client.get_historical_prices("pax-gold", start_date, end_date)
            if not gold_df.empty:
                # CoinGecko only has daily close, use as both open and close (approximate)
                open_cols['GOLD'] = gold_df['price'].reindex(sheets_df.index, method='ffill')
                close_cols['GOLD'] = gold_df['price'].reindex(sheets_df.index, method='ffill')
            else:
                use_coingecko = False  # Fallback to sheets
            
            # Fetch crypto assets from CoinGecko
            for asset in CRYPTO_ASSETS:
                coin_id = COIN_ID_MAP.get(asset)
                if coin_id:
                    print(f"  Fetching {asset} from CoinGecko...")
                    asset_df = cg_client.get_historical_prices(coin_id, start_date, end_date)
                    if not asset_df.empty:
                        # Use daily price as both open and close (approximate)
                        open_cols[asset] = asset_df['price'].reindex(sheets_df.index, method='ffill')
                        close_cols[asset] = asset_df['price'].reindex(sheets_df.index, method='ffill')
                    else:
                        print(f"    Warning: No CoinGecko data for {asset}")
                        use_coingecko = False
                        break
        except Exception as e:
            print(f"  CoinGecko error: {e}, falling back to Google Sheets")
            use_coingecko = False
    
    # Fallback to Google Sheets for crypto/gold if CoinGecko failed
    if not use_coingecko:
        print("  Using Google Sheets for crypto/gold prices...")
        
        if 'GOLD_open' in sheets_df.columns:
            open_cols['GOLD'] = pd.to_numeric(sheets_df['GOLD_open'], errors='coerce')
        if 'GOLD_close' in sheets_df.columns:
            close_cols['GOLD'] = pd.to_numeric(sheets_df['GOLD_close'], errors='coerce')
        
        for asset in CRYPTO_ASSETS:
            if f'{asset}_open' in sheets_df.columns:
                open_cols[asset] = pd.to_numeric(sheets_df[f'{asset}_open'], errors='coerce')
            if f'{asset}_close' in sheets_df.columns:
                close_cols[asset] = pd.to_numeric(sheets_df[f'{asset}_close'], errors='coerce')
    
    df_open = pd.DataFrame(open_cols, index=sheets_df.index)
    df_close = pd.DataFrame(close_cols, index=sheets_df.index)
    
    print(f"  Loaded {len(df_open)} rows with columns: {list(df_open.columns)}")
    
    return df_open, df_close, execution_mode, today_date


# ==========================================
# LAGUERRE FILTER - Line by line from Pine
# ==========================================
# Pine:
# L0 := (1 - gamma) * close + gamma * nz(L0[1])
# L1 := -gamma * L0 + nz(L0[1]) + gamma * nz(L1[1])
# L2 := -gamma * L1 + nz(L1[1]) + gamma * nz(L2[1])  
# L3 := -gamma * L2 + nz(L2[1]) + gamma * nz(L3[1])
# laguerreFilter = (L0 + 2 * L1 + 2 * L2 + L3) / 6
# ... Kalman + adaptive ...
# smoothed = ta.ema(finalFilter, 3)
# filterTrend = smoothed > smoothed[1] + threshold
# priceTrend = close > smoothed and close[1] > smoothed[1]
# laguerrelong = barstate.isconfirmed ? ((filterTrend and priceTrend) ? 1 : 0) : ((filterTrend[1] and priceTrend)[1] ? 1 : 0)

@njit
def calc_laguerre_core(prices, gamma, adaptive_period, noise_level, threshold):
    n = len(prices)
    
    L0 = np.zeros(n)
    L1 = np.zeros(n)
    L2 = np.zeros(n)
    L3 = np.zeros(n)
    L0_a = np.zeros(n)
    L1_a = np.zeros(n)
    L2_a = np.zeros(n)
    L3_a = np.zeros(n)
    estimate = np.full(n, np.nan)
    error_cov = 1.0
    final_filter = np.zeros(n)
    smoothed = np.zeros(n)
    laguerre_signal = np.zeros(n, dtype=np.int32)
    
    # Rolling volatility for adaptive gamma
    volatility = np.zeros(n)
    for i in range(adaptive_period, n):
        window = prices[i-adaptive_period+1:i+1]
        mean_val = 0.0
        cnt = 0
        for v in window:
            if not np.isnan(v):
                mean_val += v
                cnt += 1
        if cnt > 0:
            mean_val /= cnt
            var_sum = 0.0
            for v in window:
                if not np.isnan(v):
                    var_sum += (v - mean_val) ** 2
            std_val = np.sqrt(var_sum / cnt)
            if prices[i] > 0:
                volatility[i] = std_val / prices[i]
    
    for i in range(1, n):
        p = prices[i]
        if np.isnan(p) or p <= 0:
            L0[i] = L0[i-1]
            L1[i] = L1[i-1]
            L2[i] = L2[i-1]
            L3[i] = L3[i-1]
            L0_a[i] = L0_a[i-1]
            L1_a[i] = L1_a[i-1]
            L2_a[i] = L2_a[i-1]
            L3_a[i] = L3_a[i-1]
            estimate[i] = estimate[i-1]
            final_filter[i] = final_filter[i-1]
            continue
        
        # Pine: L0 := (1 - gamma) * close + gamma * nz(L0[1])
        L0[i] = (1 - gamma) * p + gamma * L0[i-1]
        L1[i] = -gamma * L0[i] + L0[i-1] + gamma * L1[i-1]
        L2[i] = -gamma * L1[i] + L1[i-1] + gamma * L2[i-1]
        L3[i] = -gamma * L2[i] + L2[i-1] + gamma * L3[i-1]
        laguerre = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        # Kalman filter
        if np.isnan(estimate[i-1]):
            estimate[i] = laguerre
            error_cov = 1.0
        else:
            pred_err = error_cov + noise_level * noise_level
            kg = pred_err / (pred_err + noise_level)
            estimate[i] = estimate[i-1] + kg * (laguerre - estimate[i-1])
            error_cov = (1 - kg) * pred_err
        
        # Adaptive gamma
        ag = min(0.99, max(0.1, gamma * (1 + volatility[i] * 10)))
        
        # Adaptive Laguerre
        L0_a[i] = (1 - ag) * p + ag * L0_a[i-1]
        L1_a[i] = -ag * L0_a[i] + L0_a[i-1] + ag * L1_a[i-1]
        L2_a[i] = -ag * L1_a[i] + L1_a[i-1] + ag * L2_a[i-1]
        L3_a[i] = -ag * L2_a[i] + L2_a[i-1] + ag * L3_a[i-1]
        adaptive = (L0_a[i] + 2*L1_a[i] + 2*L2_a[i] + L3_a[i]) / 6
        
        # Pine: finalFilter = (estimate + adaptiveFilter) / 2
        final_filter[i] = (estimate[i] + adaptive) / 2
    
    # Pine: smoothed = ta.ema(finalFilter, 3)
    alpha = 2.0 / (3 + 1)
    smoothed[0] = final_filter[0]
    for i in range(1, n):
        smoothed[i] = alpha * final_filter[i] + (1 - alpha) * smoothed[i-1]
    
    # Pine: filterTrend = smoothed > smoothed[1] + threshold
    # Pine: priceTrend = close > smoothed and close[1] > smoothed[1]
    # Pine: laguerrelong = (filterTrend and priceTrend) ? 1 : 0  (when confirmed)
    for i in range(1, n):
        filter_trend = smoothed[i] > smoothed[i-1] + threshold
        price_trend = (prices[i] > smoothed[i]) and (prices[i-1] > smoothed[i-1])
        laguerre_signal[i] = 1 if (filter_trend and price_trend) else 0
    
    return laguerre_signal


def calc_laguerre_adaptive(close_series):
    prices = close_series.values.astype(np.float64)
    signal = calc_laguerre_core(prices, GAMMA, ADAPTIVE_PERIOD, NOISE_LEVEL, THRESHOLD)
    return pd.Series(signal, index=close_series.index)


# ==========================================
# HURST OSCILLATOR - Line by line from Pine
# ==========================================
# Pine calcHurst:
# for scale = 2 to math.min(length/2, 10)
#     rangeSum = 0.0
#     count = 0
#     for i = 0 to length - scale
#         maxVal = ta.highest(src[i], scale)
#         minVal = ta.lowest(src[i], scale)
#         rangeSum := rangeSum + (maxVal - minVal)
#         count := count + 1
#     avgRange = rangeSum / count
#     stdevVal = ta.stdev(src, scale)
#     if stdevVal > 0
#         totalRange := totalRange + math.log(avgRange / stdevVal) / math.log(scale)
# hurst = max(0, min(1, totalRange / 9))
# momentum = ta.roc(src, momentumLength)
# adjustedMomentum = momentum * (hurst * 2)
# normalized = range != 0 ? ((adjustedMomentum - lowest) / range - 0.5) * 200 : 0
# oscillator = ta.ema(normalized, smoothing)
# asset_trend = oscillator > 0 ? 1 : 0

@njit(parallel=True)
def calc_hurst_core(src, hurst_length, momentum_length, lookback, smoothing):
    n = len(src)
    adj_momentum_all = np.zeros(n)
    oscillator = np.zeros(n)
    
    max_scale = min(hurst_length // 2, 10)
    
    for bar in prange(n):
        if bar < hurst_length:
            continue
        
        total_log_rs = 0.0
        
        # Pine: for scale = 2 to math.min(length/2, 10)
        for scale in range(2, max_scale + 1):
            range_sum = 0.0
            count = 0
            
            # Pine: for i = 0 to length - scale
            # src[i] in Pine = src value at i bars ago
            # ta.highest(src[i], scale) = highest of scale bars ending at i bars ago
            for i in range(hurst_length - scale + 1):
                end_idx = bar - i  # i bars ago from current bar
                start_idx = end_idx - scale + 1
                
                if start_idx >= 0:
                    max_val = src[start_idx]
                    min_val = src[start_idx]
                    valid = True
                    for k in range(start_idx, end_idx + 1):
                        if np.isnan(src[k]):
                            valid = False
                            break
                        if src[k] > max_val:
                            max_val = src[k]
                        if src[k] < min_val:
                            min_val = src[k]
                    if valid:
                        range_sum += (max_val - min_val)
                        count += 1
            
            if count > 0:
                avg_range = range_sum / count
                
                # Pine: stdevVal = ta.stdev(src, scale) - stdev of last scale bars
                mean_val = 0.0
                stdev_count = 0
                for k in range(bar - scale + 1, bar + 1):
                    if k >= 0 and not np.isnan(src[k]):
                        mean_val += src[k]
                        stdev_count += 1
                
                if stdev_count > 0:
                    mean_val /= stdev_count
                    var_sum = 0.0
                    for k in range(bar - scale + 1, bar + 1):
                        if k >= 0 and not np.isnan(src[k]):
                            var_sum += (src[k] - mean_val) ** 2
                    stdev_val = np.sqrt(var_sum / stdev_count)
                    
                    if stdev_val > 0:
                        total_log_rs += np.log(avg_range / stdev_val) / np.log(scale)
        
        # Pine: hurst = max(0, min(1, totalRange / 9))
        hurst = max(0.0, min(1.0, total_log_rs / 9.0))
        
        # Pine: momentum = ta.roc(src, momentumLength)
        momentum = 0.0
        if bar >= momentum_length and src[bar - momentum_length] > 0:
            momentum = ((src[bar] - src[bar - momentum_length]) / src[bar - momentum_length]) * 100
        
        # Pine: adjustedMomentum = momentum * (hurst * 2)
        adj_momentum_all[bar] = momentum * (hurst * 2)
    
    # Pine: normalize over lookback
    for bar in range(n):
        if bar < lookback:
            continue
        
        highest = adj_momentum_all[bar - lookback + 1]
        lowest = adj_momentum_all[bar - lookback + 1]
        for k in range(bar - lookback + 1, bar + 1):
            if adj_momentum_all[k] > highest:
                highest = adj_momentum_all[k]
            if adj_momentum_all[k] < lowest:
                lowest = adj_momentum_all[k]
        
        range_val = highest - lowest
        if range_val != 0:
            oscillator[bar] = ((adj_momentum_all[bar] - lowest) / range_val - 0.5) * 200
    
    # Pine: oscillator = ta.ema(normalized, smoothing)
    if smoothing > 1:
        alpha = 2.0 / (smoothing + 1)
        for i in range(1, n):
            oscillator[i] = alpha * oscillator[i] + (1 - alpha) * oscillator[i-1]
    
    return oscillator


def calc_hurst_oscillator(src_series):
    src = src_series.values.astype(np.float64)
    result = calc_hurst_core(src, HURST_LENGTH, MOMENTUM_LENGTH, LOOKBACK, SMOOTHING)
    return pd.Series(result, index=src_series.index)


# ==========================================
# RANKING - Exact Pine translation
# ==========================================
# Pine:
# for i = 0 to array.size(asset_scores)-1
#     int rankfinalscore = 1
#     for j = 0 to array.size(asset_scores)-1
#         if i != j
#             if array.get(asset_scores, i) < array.get(asset_scores, j)
#                 rankfinalscore := rankfinalscore + 1
#     array.set(asset_ranks, i, rankfinalscore)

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
# BACKTEST - EXACT LINE-BY-LINE PINE TRANSLATION
# ==========================================
def run_backtest(df_open, df_close, crypto_cols):
    """
    EXACT Pine translation:
    
    Pine DATA (request.security):
        asset_price = open[0]  -> today's open
        asset_close = barstate.isconfirmed ? close : close[1]  -> for backtest, today's close
        
    Pine SIGNAL:
        inPosition = (totales_trend2 > 0)  where totales_trend2 = laguerrelong on TOTAL
        - laguerrelong uses "close" which is TOTAL's close
        - In backtest, this is CURRENT bar's close
        
    Pine EQUITY (runs when barstate.isconfirmed):
        if ((inPosition[1] or riskOffGoldPrev[1]) and (array.size(final_winners_prev) > 0))
            prev_first_winner_previous_price = array.get(asset_prices, idx)  -> CURRENT bar's open
            prev_first_winner_current_price = array.get(asset_closes, idx)   -> CURRENT bar's close
            return = (close - open) / open
        
        So: position from bar i-1, return calculated using bar i's (open -> close)
    """
    print("\nPrecomputing indicators...")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # Pine: Laguerre calculated on close prices
    # In backtest, use ALL closes (each bar i uses closes 0..i)
    # ═══════════════════════════════════════════════════════════════════════════
    print("  TOTAL Laguerre...", end=" ", flush=True)
    market_laguerre = calc_laguerre_adaptive(df_close["TOTAL"].ffill())
    print("OK")
    
    print("  GOLD Laguerre...", end=" ", flush=True)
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
    
    # ═══════════════════════════════════════════════════════════════════════════
    # Pine: Hurst calculated on open[0] prices
    # asset_prices = array.from(asset1_price, ...) where asset_price = open[0]
    # ═══════════════════════════════════════════════════════════════════════════
    print("  Asset Hurst (on opens)...")
    asset_oscillators = {}
    for col in tqdm(crypto_cols, desc="  Assets"):
        if col in df_open.columns:
            asset_oscillators[col] = calc_hurst_oscillator(df_open[col].ffill())
        else:
            asset_oscillators[col] = pd.Series(0.0, index=df_open.index)
    
    # Pine: Pair scores also use opens
    print("  Pair Hurst (on opens)...")
    pair_oscillators = {a: {} for a in crypto_cols}
    total_pairs = len(crypto_cols) * (len(crypto_cols) - 1)
    with tqdm(total=total_pairs, desc="  Pairs") as pbar:
        for a in crypto_cols:
            for b in crypto_cols:
                if a != b and a in df_open.columns and b in df_open.columns:
                    ratio = df_open[a].ffill() / df_open[b].ffill()
                    pair_oscillators[a][b] = calc_hurst_oscillator(ratio)
                pbar.update(1)
    
    # Convert to numpy arrays for speed
    dates = df_close.index
    n = len(dates)
    
    open_price = {c: df_open[c].values if c in df_open.columns else np.full(n, np.nan) 
                  for c in crypto_cols + ["GOLD"]}
    close_price = {c: df_close[c].values if c in df_close.columns else np.full(n, np.nan) 
                   for c in crypto_cols + ["GOLD", "TOTAL"]}
    
    market_lag = market_laguerre.values
    gold_lag = gold_laguerre.values
    
    asset_osc = {c: asset_oscillators[c].values for c in crypto_cols}
    pair_osc = {a: {b: pair_oscillators[a][b].values for b in pair_oscillators[a]} for a in pair_oscillators}
    
    BUFFER = 60
    equity = 1.0
    btc_entry = None
    btc_eq = 1.0
    
    # Pine: var to store previous bar state
    prev_in_position = False
    prev_risk_off_gold = False
    prev_winners = []
    
    rows = []
    
    print("\nRunning simulation...")
    for i in tqdm(range(n), desc="Sim"):
        date = dates[i]
        
        # BTC benchmark
        if btc_entry is None and "BTC" in close_price:
            btc_o = open_price["BTC"][i]
            if not np.isnan(btc_o) and btc_o > 0:
                btc_entry = btc_o
        if btc_entry is not None and "BTC" in close_price:
            btc_c = close_price["BTC"][i]
            if not np.isnan(btc_c):
                btc_eq = btc_c / btc_entry
        
        if i < BUFFER:
            rows.append({'Date': date, 'System_Equity': 1.0, 'BTC_Equity': btc_eq, 'State': 'WARMUP'})
            continue
        
        # ═══════════════════════════════════════════════════════════════════════
        # PINE EQUITY CALCULATION (lines ~300-330)
        # 
        # if time >= startTimestamp and barstate.isconfirmed
        #     if ((inPosition[1] or riskOffGoldPrev[1]) and (array.size(final_winners_prev) > 0))
        #         prev_first_winner_previous_price = array.get(asset_prices, idx)  <- CURRENT bar's open
        #         prev_first_winner_current_price = array.get(asset_closes, idx)   <- CURRENT bar's close
        #         first_winner_change = ((close - open) / open) * 100
        #         equity := equity * (1 + (change / 100))
        #
        # Translation:
        # - prev_in_position = inPosition[1] = inPosition from bar i-1
        # - prev_winners = final_winners_prev = winners from bar i-1
        # - Use bar i's open and close for the return calculation
        # ═══════════════════════════════════════════════════════════════════════
        if (prev_in_position or prev_risk_off_gold) and len(prev_winners) > 0:
            total_ret = 0.0
            for winner in prev_winners:
                # Pine: asset_prices[idx] = open[0] = CURRENT bar's open
                # Pine: asset_closes[idx] = close = CURRENT bar's close
                o = open_price[winner][i] if winner in open_price else np.nan
                c = close_price[winner][i] if winner in close_price else np.nan
                if o > 0 and not np.isnan(o) and not np.isnan(c):
                    total_ret += (c - o) / o
            if len(prev_winners) > 0:
                equity *= (1 + total_ret / len(prev_winners))
        
        # ═══════════════════════════════════════════════════════════════════════
        # PINE SIGNAL CALCULATION (lines ~270-290)
        #
        # [totales_trend2] = request.security("TOTAL", "", [barstate.isconfirmed ? laguerrelong : laguerrelong[1]])
        # inPosition := (totales_trend2 > 0) ? true : false
        #
        # In backtest, barstate.isconfirmed = true, so use laguerrelong (not laguerrelong[1])
        # laguerrelong is calculated using closes up to current bar
        #
        # BUT WAIT: The Laguerre at bar i is calculated using close[i].
        # When we say "on day X", Pine has already processed close[X] to get laguerrelong.
        # 
        # For a signal on day X that determines what to HOLD on day X:
        # User clarification: When bar X opens, signal is generated using bar X-1's confirmed values
        # This simulates LIVE behavior where the current bar is unconfirmed
        # Pine: barstate.isconfirmed ? laguerrelong : laguerrelong[1]
        # At bar open: barstate.isconfirmed = false, so use laguerrelong[1]
        # ═══════════════════════════════════════════════════════════════════════
        # Use PREVIOUS bar's Laguerre (simulating live signal generation at bar open)
        if i > 0:
            in_position = (market_lag[i-1] > 0)
            gold_risk_on = (gold_lag[i-1] == 1)
        else:
            in_position = False
            gold_risk_on = False
        risk_off_gold = (not in_position) and gold_risk_on





        
        # ═══════════════════════════════════════════════════════════════════════
        # PINE WINNER SELECTION (lines ~280-300)
        #
        # if riskOffGold
        #     array.push(final_winners, 11)  // Gold
        # else
        #     for rank = 2 to 10
        #         for i = 0 to 9
        #             if ranks[i] == rank and trends[i] == 1
        #                 array.push(final_winners, i + 1)
        #                 break
        #         if len(final_winners) >= 1: break
        # ═══════════════════════════════════════════════════════════════════════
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
                # Calculate pair scores at current bar
                curr_scores = {}
                for a in valid:
                    score = 0.0
                    for b in valid:
                        if a != b and b in pair_osc.get(a, {}):
                            val = pair_osc[a][b][i]
                            score += val if not np.isnan(val) else 0
                    curr_scores[a] = score
                
                ranks = calculate_ranks(curr_scores)
                trends = {a: (1 if asset_osc[a][i] > 0 else 0) for a in valid}
                
                # Pine: for rank = 2 to 10 (skip rank 1, the top scorer)
                for target_rank in range(2, 11):
                    for asset in valid:
                        if ranks[asset] == target_rank and trends[asset] == 1:
                            current_winners.append(asset)
                            break
                    if len(current_winners) >= 1:
                        break
        
        # Pine: inPosition := array.size(final_winners) > 0 ? inPosition : false
        if len(current_winners) == 0:
            in_position = False
            risk_off_gold = False
        
        state = current_winners[0] if current_winners else "CASH"
        rows.append({'Date': date, 'System_Equity': equity, 'BTC_Equity': btc_eq, 'State': state})
        
        # Store for next bar (Pine's [1] reference)
        prev_in_position = in_position
        prev_risk_off_gold = risk_off_gold
        prev_winners = current_winners.copy()
    
    return pd.DataFrame(rows)


def run_update():
    print("="*60)
    print("EMRS SYSTEM (Line-by-Line Pine Translation)")
    print("="*60)
    
    try:
        df_open, df_close, execution_mode, today_date = fetch_data()
    except Exception as e:
        print(f"Error: {e}")
        return
    
    if df_open.empty or df_close.empty:
        print("ERROR: No data.")
        return
    
    full_range = pd.date_range(start=df_open.index[0], end=datetime.now(timezone.utc).date(), freq='D')
    df_open = df_open.reindex(full_range).ffill()
    df_close = df_close.reindex(full_range).ffill()
    
    df_open = df_open[df_open.index >= DOWNLOAD_START_DATE]
    df_close = df_close[df_close.index >= DOWNLOAD_START_DATE]
    
    crypto_cols = [c for c in CRYPTO_ASSETS if c in df_open.columns]
    print(f"\nAssets: {crypto_cols}")
    
    result = run_backtest(df_open, df_close, crypto_cols)
    result.set_index('Date', inplace=True)
    
    result = result[result.index >= SIMULATION_START_DATE].copy()
    if not result.empty:
        result['System_Equity'] /= result['System_Equity'].iloc[0]
        result['BTC_Equity'] /= result['BTC_Equity'].iloc[0]
    
    result.index.name = 'Date'
    result.to_csv(CSV_FILENAME)
    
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