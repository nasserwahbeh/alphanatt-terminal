import numpy as np
import pandas as pd
import ccxt
import pandas_ta as ta
from tqdm import tqdm
import warnings
import time
from datetime import datetime, date, timedelta

warnings.filterwarnings("ignore")

# --- CONFIGURATION ---
CSV_FILENAME = "backtest_results.csv"
DOWNLOAD_START_DATE = "2019-06-01"
TRADING_START_DATE = "2020-01-01"

# Binance symbols (all crypto)
BINANCE_ASSETS = {
    "BTC": "BTC/USDT",
    "ETH": "ETH/USDT",
    "SOL": "SOL/USDT",
    "XRP": "XRP/USDT",
    "BNB": "BNB/USDT",
    "DOGE": "DOGE/USDT",
    "ADA": "ADA/USDT",
    "LINK": "LINK/USDT",
    "HYPE": "HYPE/USDT",
    "SUI": "SUI/USDT",
}

# Kraken for gold (XAUT has best liquidity there)
KRAKEN_ASSETS = {
    "GOLD": "XAUT/USD",
}

# Combined for reference
ALL_ASSETS = {**BINANCE_ASSETS, **KRAKEN_ASSETS}

# --- PARAMETERS ---
HURST_LENGTH = 49
MOMENTUM_LENGTH = 25    
LOOKBACK = 32
SMOOTHING = 24
LAG_GAMMA = 0.24599580192693182
LAG_ADAPTIVE = 60

# --- CCXT DATA FETCHING ---
def fetch_ohlcv_full(exchange, symbol, timeframe='1d', since_date='2019-01-01'):
    """
    Fetch full OHLCV history by paginating through results.
    CCXT typically returns max 1000 candles per request.
    """
    since_ts = exchange.parse8601(f"{since_date}T00:00:00Z")
    all_candles = []
    limit = 1000  # Max per request for most exchanges
    
    print(f"  Fetching {symbol} from {exchange.id}...")
    
    while True:
        try:
            candles = exchange.fetch_ohlcv(symbol, timeframe, since=since_ts, limit=limit)
            
            if not candles:
                break
                
            all_candles.extend(candles)
            
            # Move to next batch
            last_ts = candles[-1][0]
            since_ts = last_ts + 1  # +1ms to avoid duplicates
            
            # If we got less than limit, we've reached the end
            if len(candles) < limit:
                break
                
            # Rate limiting
            time.sleep(exchange.rateLimit / 1000)
            
        except Exception as e:
            print(f"    Error fetching {symbol}: {e}")
            break
    
    if not all_candles:
        return None
        
    # Convert to DataFrame
    df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df.index = df.index.normalize()  # Remove time component for daily data
    
    # Remove duplicates (keep last)
    df = df[~df.index.duplicated(keep='last')]
    
    print(f"    Got {len(df)} candles from {df.index[0].date()} to {df.index[-1].date()}")
    
    return df['close']


def fetch_all_data():
    """
    Fetch data from Binance and Kraken using CCXT.
    """
    print("Initializing exchanges...")
    
    # Initialize exchanges (no API keys needed for public data)
    binance = ccxt.binance({
        'enableRateLimit': True,
    })
    
    kraken = ccxt.kraken({
        'enableRateLimit': True,
    })
    
    all_closes = {}
    
    # Fetch Binance assets
    print("\n--- Fetching from Binance ---")
    for name, symbol in BINANCE_ASSETS.items():
        try:
            close_series = fetch_ohlcv_full(binance, symbol, '1d', DOWNLOAD_START_DATE)
            if close_series is not None and len(close_series) > 0:
                all_closes[name] = close_series
            else:
                print(f"    WARNING: No data for {name}")
        except Exception as e:
            print(f"    ERROR fetching {name}: {e}")
    
    # Fetch Kraken assets (XAUT)
    print("\n--- Fetching from Kraken ---")
    for name, symbol in KRAKEN_ASSETS.items():
        try:
            close_series = fetch_ohlcv_full(kraken, symbol, '1d', DOWNLOAD_START_DATE)
            if close_series is not None and len(close_series) > 0:
                all_closes[name] = close_series
            else:
                print(f"    WARNING: No data for {name}")
        except Exception as e:
            print(f"    ERROR fetching {name}: {e}")
    
    # Combine into single DataFrame
    print("\n--- Combining data ---")
    df_close = pd.DataFrame(all_closes)
    
    return df_close


# --- HELPER FUNCTIONS (Vectorized) ---
def calc_laguerre_adaptive(close_series):
    prices = close_series.values
    n = len(prices)
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    error_cov = 1.0
    
    rolling_std = close_series.rolling(LAG_ADAPTIVE).std().values
    with np.errstate(divide='ignore', invalid='ignore'):
        volatility = np.nan_to_num(rolling_std / prices)

    for i in range(1, n):
        p = prices[i]
        L0[i] = (1 - LAG_GAMMA) * p + LAG_GAMMA * L0[i-1]
        L1[i] = -LAG_GAMMA * L0[i] + L0[i-1] + LAG_GAMMA * L1[i-1]
        L2[i] = -LAG_GAMMA * L1[i] + L1[i-1] + LAG_GAMMA * L2[i-1]
        L3[i] = -LAG_GAMMA * L2[i] + L2[i-1] + LAG_GAMMA * L3[i-1]
        lag = (L0[i] + 2*L1[i] + 2*L2[i] + L3[i]) / 6
        
        prev_est = estimate[i-1] if i > 1 else lag
        pred_err = error_cov + 0.25 
        kg = pred_err / (pred_err + 0.5)
        estimate[i] = prev_est + kg * (lag - prev_est)
        error_cov = (1 - kg) * pred_err
        
        ad_gamma = LAG_GAMMA * (1 + volatility[i] * 10)
        ad_gamma = min(0.99, max(0.1, ad_gamma))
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


def calculate_hurst_oscillator(series):
    """
    Vectorized calculation of the Hurst-based oscillator for the entire series.
    """
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    
    for scale in range(2, 11):
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(HURST_LENGTH).mean()
        stdev_val = series.rolling(scale).std()
        
        with np.errstate(divide='ignore', invalid='ignore'):
            val = np.log(avg_range / stdev_val) / np.log(scale)
        
        rolling_hurst_sum += val.fillna(0)
        
    hurst = (rolling_hurst_sum / 9.0).clip(0, 1)
    
    momentum = ta.roc(series, length=MOMENTUM_LENGTH)
    adj_momentum = momentum * (hurst * 2)
    
    highest = adj_momentum.rolling(LOOKBACK).max()
    lowest = adj_momentum.rolling(LOOKBACK).min()
    
    div = highest - lowest
    div = div.replace(0, 1)
    
    normalized = ((adj_momentum - lowest) / div - 0.5) * 200
    normalized = normalized.fillna(0)
    
    oscillator = ta.ema(normalized, length=SMOOTHING)
    return oscillator


def get_binary_trend(series):
    osc = calculate_hurst_oscillator(series)
    return (osc > 0).astype(int)


# --- MAIN RUN LOGIC ---
def run_update():
    print(f"[{datetime.now()}] Starting Daily Update (CCXT - NO LOOK-AHEAD)...")
    
    # 1. Fetch Data via CCXT
    df_close = fetch_all_data()
    
    if df_close.empty:
        print("ERROR: No data fetched!")
        return
    
    print(f"\nRaw data shape: {df_close.shape}")
    print(f"Columns: {list(df_close.columns)}")
    print(f"Date range: {df_close.index[0]} to {df_close.index[-1]}")
    
    # 2. Drop today's incomplete bar to prevent repainting
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    df_close = df_close[df_close.index.date <= yesterday]
    print(f"\nAfter dropping today: ends at {df_close.index[-1].date()}")
    
    # 3. Create complete date index to prevent gaps
    full_date_range = pd.date_range(
        start=df_close.index[0],
        end=df_close.index[-1],
        freq='D'
    )
    
    df_close = df_close.reindex(full_date_range)
    df_close = df_close.ffill()
    
    print(f"Complete date range: {df_close.index[0].date()} to {df_close.index[-1].date()}")
    print(f"Total bars: {len(df_close)}")
    
    # 4. Setup
    aligned_closes = df_close.copy()
    aligned_closes = aligned_closes[aligned_closes.index >= DOWNLOAD_START_DATE]
    
    crypto_cols = [c for c in aligned_closes.columns if c != "GOLD" and c in ALL_ASSETS]
    print(f"\nCrypto columns: {crypto_cols}")
    
    # 5. Pre-calculate Indicators
    print("\nCalculating Indicators...")
    
    market_laguerre = calc_laguerre_adaptive(aligned_closes["BTC"])
    market_risk_on = (market_laguerre > 0)
    
    asset_trends = {}
    for col in crypto_cols:
        asset_trends[col] = get_binary_trend(aligned_closes[col])
    
    # Handle Gold specially - only calculate from when data exists
    if "GOLD" in aligned_closes.columns:
        gold_series = aligned_closes["GOLD"]
        first_valid_idx = gold_series.first_valid_index()
        
        if first_valid_idx is not None:
            print(f"Gold data starts from: {first_valid_idx}")
            gold_valid = gold_series.loc[first_valid_idx:].copy()
            gold_valid = gold_valid.ffill()
            
            gold_laguerre_valid = calc_laguerre_adaptive(gold_valid)
            
            gold_laguerre = pd.Series(0, index=aligned_closes.index)
            gold_laguerre.loc[first_valid_idx:] = gold_laguerre_valid.values
        else:
            print("WARNING: No valid Gold data found!")
            gold_laguerre = pd.Series(0, index=aligned_closes.index)
    else:
        print("WARNING: GOLD column not present!")
        gold_laguerre = pd.Series(0, index=aligned_closes.index)

    # 6. Pre-calculate Pair Scores
    print("Calculating Pair Scores...")
    pair_scores = {asset: pd.Series(0.0, index=aligned_closes.index) for asset in crypto_cols}
    
    for asset_a in tqdm(crypto_cols, desc="Pairs"):
        for asset_b in crypto_cols:
            if asset_a == asset_b: continue
            
            with np.errstate(divide='ignore', invalid='ignore'):
                ratio = aligned_closes[asset_a] / aligned_closes[asset_b]
            
            score_series = calculate_hurst_oscillator(ratio)
            pair_scores[asset_a] = pair_scores[asset_a].add(score_series.fillna(0), fill_value=0)

    scores_df = pd.DataFrame(pair_scores)

    # 7. Simulation Loop
    print("Running Simulation...")
    
    dates = aligned_closes.index
    system_equity = [1.0]
    btc_equity = [1.0]
    prev_equity = 1.0
    prev_btc_equity = 1.0
    prev_holdings = []
    state_log = ["WAIT"]
    
    BUFFER = LOOKBACK + HURST_LENGTH + 20 
    
    market_risk_on_np = market_risk_on.values
    gold_laguerre_np = gold_laguerre.values
    
    price_map = {col: aligned_closes[col].values for col in aligned_closes.columns}
    trend_map = {col: asset_trends[col].values for col in crypto_cols}
    score_map = {col: scores_df[col].values for col in crypto_cols}
    
    for i in tqdm(range(1, len(dates))):
        if i < BUFFER:
            system_equity.append(1.0)
            btc_equity.append(1.0)
            state_log.append("WARMUP")
            continue
            
        # Check valid assets (Must have price NOW and Price 50 days ago)
        current_valid_assets = []
        for a in crypto_cols:
            p_now = price_map[a][i]
            p_prev = price_map[a][i-50] if i >= 50 else np.nan
            
            if not np.isnan(p_now) and not np.isnan(p_prev):
                current_valid_assets.append(a)
        
        if len(current_valid_assets) < 2:
            system_equity.append(prev_equity)
            btc_equity.append(prev_btc_equity)
            state_log.append("WAIT")
            continue
            
        current_scores = {}
        for a in current_valid_assets:
            current_scores[a] = score_map[a][i]
            
        candidates = []
        if current_scores:
            sorted_assets = sorted(current_scores.keys(), key=lambda x: current_scores[x], reverse=True)
            candidates = sorted_assets[1:] 

        risk_on = market_risk_on_np[i]
        gold_val = price_map["GOLD"][i] if "GOLD" in price_map else np.nan
        gold_up = (gold_laguerre_np[i] == 1) if not np.isnan(gold_val) else False
        
        selected = []
        curr_state = "CASH"
        
        if risk_on and len(candidates) > 0:
            for asset in candidates:
                if trend_map[asset][i] == 1:
                    selected = [asset]
                    curr_state = asset
                    break
        elif gold_up:
            selected = ["GOLD"]
            curr_state = "GOLD"
            
        state_log.append(curr_state)
        
        daily_ret = 0.0
        if prev_holdings:
            asset = prev_holdings[0]
            curr_p = price_map[asset][i]
            prev_p = price_map[asset][i-1]
            if not np.isnan(curr_p) and not np.isnan(prev_p) and prev_p != 0:
                daily_ret = (curr_p - prev_p) / prev_p
        
        prev_equity *= (1 + daily_ret)
        system_equity.append(prev_equity)
        prev_holdings = selected
        
        b_curr = price_map["BTC"][i]
        b_prev = price_map["BTC"][i-1]
        if not np.isnan(b_curr) and not np.isnan(b_prev) and b_prev != 0:
            prev_btc_equity *= (1 + ((b_curr - b_prev)/b_prev))
        btc_equity.append(prev_btc_equity)

    # 8. Export Results
    min_len = min(len(dates), len(system_equity), len(state_log))
    export_df = pd.DataFrame({
        'Date': dates[:min_len],
        'System_Equity': system_equity[:min_len],
        'BTC_Equity': btc_equity[:min_len],
        'State': state_log[:min_len]
    })
    export_df.set_index('Date', inplace=True)
    export_df.to_csv(CSV_FILENAME)
    print(f"\nSuccessfully updated {CSV_FILENAME}")
    
    # Print stats
    gold_days = sum(1 for s in state_log if "GOLD" in str(s).upper())
    cash_days = sum(1 for s in state_log if s == "CASH")
    crypto_days = len(state_log) - gold_days - cash_days - sum(1 for s in state_log if s in ["WARMUP", "WAIT"])
    
    print(f"\n--- Allocation Summary ---")
    print(f"Gold days:   {gold_days}")
    print(f"Cash days:   {cash_days}")
    print(f"Crypto days: {crypto_days}")
    print(f"Total days:  {len(state_log)}")
    
    print(f"\n--- Last 5 rows ---")
    print(export_df.tail())


if __name__ == "__main__":
    run_update()