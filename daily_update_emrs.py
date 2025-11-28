"""
EMRS Daily Update Script - Using TOTAL (Crypto Market Cap) as Market Index
===========================================================================
Data Sources:
- TOTAL: Google Sheet (historical + webhook updates from TradingView)
- Cryptos: KuCoin via CCXT (BTC, ETH, SOL, XRP, BNB, DOGE, ADA, LINK, SUI)
- GOLD: KuCoin via CCXT (PAXG/USDT as proxy)

Key Change: Market risk-on/risk-off is determined by TOTAL (total crypto market cap)
            instead of BTC price. BTC is now just another tradeable asset.
"""

import pandas as pd
import numpy as np
import ccxt
from datetime import datetime, timezone, timedelta
import requests
import time
import warnings
import os

warnings.filterwarnings("ignore")

# =============================================================================
# CONFIGURATION
# =============================================================================

# Google Sheet URL for TOTAL data (published as CSV)
TOTAL_SHEET_URL = "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/export?format=csv"

# Output file
OUTPUT_FILE = "backtest_results.csv"

# Trading assets (BTC is now a tradeable asset, not the market index)
CRYPTO_ASSETS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "SUI"]

# KuCoin symbol mapping
KUCOIN_SYMBOLS = {
    "BTC": "BTC/USDT",
    "ETH": "ETH/USDT",
    "SOL": "SOL/USDT",
    "XRP": "XRP/USDT",
    "BNB": "BNB/USDT",
    "DOGE": "DOGE/USDT",
    "ADA": "ADA/USDT",
    "LINK": "LINK/USDT",
    "SUI": "SUI/USDT",
    "GOLD": "PAXG/USDT",  # PAXG as gold proxy
}

# Default parameters (from optimization)
DEFAULT_PARAMS = {
    "hurst_length": 49,
    "momentum_length": 25,
    "lookback": 32,
    "smoothing": 24,
    "lag_gamma": 0.246,
    "lag_adaptive": 60,
}


# =============================================================================
# DATA FETCHING
# =============================================================================

def fetch_total_from_sheet(url: str) -> pd.DataFrame:
    """
    Fetch TOTAL (crypto market cap) data from Google Sheet.
    
    Expected columns: time (UNIX), open, high, low, close
    """
    try:
        df = pd.read_csv(url)
        df.columns = df.columns.str.strip().str.lower()
        
        # Convert UNIX timestamp to datetime
        df['time'] = pd.to_datetime(df['time'], unit='s', utc=True)
        df.set_index('time', inplace=True)
        df.index = df.index.normalize().tz_localize(None)
        
        # Ensure numeric
        for col in ['open', 'high', 'low', 'close']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        df = df[~df.index.duplicated(keep='last')]
        df = df.sort_index()
        
        print(f"✅ TOTAL: Loaded {len(df)} rows from Google Sheet")
        print(f"   Date range: {df.index[0].date()} to {df.index[-1].date()}")
        
        return df[['close']].rename(columns={'close': 'TOTAL'})
        
    except Exception as e:
        print(f"❌ Error fetching TOTAL data: {e}")
        return pd.DataFrame()


def fetch_kucoin_data(symbol: str, days: int = 1500) -> pd.DataFrame:
    """Fetch OHLCV data from KuCoin."""
    try:
        exchange = ccxt.kucoin({'enableRateLimit': True})
        
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days)
        since_ts = int(start_date.timestamp() * 1000)
        
        all_candles = []
        limit = 1000
        
        while True:
            candles = exchange.fetch_ohlcv(symbol, '1d', since=since_ts, limit=limit)
            if not candles:
                break
            all_candles.extend(candles)
            since_ts = candles[-1][0] + 1
            if len(candles) < limit:
                break
            time.sleep(exchange.rateLimit / 1000)
        
        if not all_candles:
            return pd.DataFrame()
        
        df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize().tz_localize(None)
        df = df[~df.index.duplicated(keep='last')]
        
        return df
        
    except Exception as e:
        print(f"❌ Error fetching {symbol}: {e}")
        return pd.DataFrame()


def load_all_data(total_url: str, days: int = 1500) -> pd.DataFrame:
    """Load and align all data sources."""
    
    # 1. Fetch TOTAL from Google Sheet
    total_df = fetch_total_from_sheet(total_url)
    if total_df.empty:
        raise ValueError("Failed to load TOTAL data")
    
    # 2. Fetch crypto assets from KuCoin
    all_data = {'TOTAL': total_df['TOTAL']}
    
    for asset in CRYPTO_ASSETS:
        symbol = KUCOIN_SYMBOLS.get(asset)
        if symbol:
            df = fetch_kucoin_data(symbol, days)
            if not df.empty:
                all_data[asset] = df['close']
                print(f"✅ {asset}: {len(df)} rows")
            else:
                print(f"⚠️ {asset}: No data")
    
    # 3. Fetch GOLD (PAXG)
    gold_df = fetch_kucoin_data(KUCOIN_SYMBOLS['GOLD'], days)
    if not gold_df.empty:
        all_data['GOLD'] = gold_df['close']
        print(f"✅ GOLD: {len(gold_df)} rows")
    
    # 4. Align all data
    aligned = pd.DataFrame(all_data)
    aligned = aligned.ffill().dropna()
    
    print(f"\n📊 Aligned data: {len(aligned)} rows")
    print(f"   Date range: {aligned.index[0].date()} to {aligned.index[-1].date()}")
    
    return aligned


# =============================================================================
# INDICATOR CALCULATIONS
# =============================================================================

def laguerre_adaptive_filter(prices: pd.Series, base_gamma: float = 0.246, 
                              adaptive_period: int = 60) -> tuple:
    """
    Laguerre Adaptive Filter with Kalman-style estimation.
    Now applied to TOTAL instead of BTC.
    
    Returns: (filter_values, signal_array)
    """
    n = len(prices)
    L0 = np.zeros(n)
    L1 = np.zeros(n)
    L2 = np.zeros(n)
    L3 = np.zeros(n)
    filt = np.zeros(n)
    kalman_est = np.zeros(n)
    signal = np.zeros(n, dtype=int)
    
    # Initialize
    L0[0] = L1[0] = L2[0] = L3[0] = prices.iloc[0]
    filt[0] = prices.iloc[0]
    kalman_est[0] = prices.iloc[0]
    
    for i in range(1, n):
        # Adaptive gamma based on volatility
        if i >= adaptive_period:
            window = prices.iloc[i - adaptive_period:i]
            volatility = window.pct_change().std()
            median_vol = prices.iloc[:i].pct_change().std()
            if median_vol > 0:
                vol_ratio = volatility / median_vol
                ad_gamma = base_gamma * (1 + 0.5 * (vol_ratio - 1))
                ad_gamma = max(0.1, min(0.99, ad_gamma))  # Clamp to [0.1, 0.99]
            else:
                ad_gamma = base_gamma
        else:
            ad_gamma = base_gamma
        
        p = prices.iloc[i]
        
        # 4-stage Laguerre filter
        L0[i] = ad_gamma * p + (1 - ad_gamma) * L0[i - 1]
        L1[i] = -(1 - ad_gamma) * L0[i] + L0[i - 1] + (1 - ad_gamma) * L1[i - 1]
        L2[i] = -(1 - ad_gamma) * L1[i] + L1[i - 1] + (1 - ad_gamma) * L2[i - 1]
        L3[i] = -(1 - ad_gamma) * L2[i] + L2[i - 1] + (1 - ad_gamma) * L3[i - 1]
        
        filt[i] = (L0[i] + 2 * L1[i] + 2 * L2[i] + L3[i]) / 6.0
        
        # Kalman-style estimation
        if i >= 2:
            prediction = kalman_est[i - 1] + (kalman_est[i - 1] - kalman_est[i - 2])
            kalman_est[i] = prediction + 0.5 * (filt[i] - prediction)
        else:
            kalman_est[i] = filt[i]
        
        # Signal: filter rising AND price above filter for 2 consecutive days
        if i >= 2:
            filter_rising = kalman_est[i] > kalman_est[i - 1]
            above_filter = (p > kalman_est[i]) and (prices.iloc[i - 1] > kalman_est[i - 1])
            signal[i] = 1 if (filter_rising and above_filter) else 0
    
    return kalman_est, signal


def hurst_oscillator(prices: pd.Series, hurst_len: int = 49, 
                     mom_len: int = 25, smooth: int = 24) -> tuple:
    """
    Hurst-adjusted momentum oscillator.
    
    Returns: (oscillator_values, trend_signal)
    """
    n = len(prices)
    osc = np.full(n, np.nan)
    trend = np.zeros(n, dtype=int)
    
    for i in range(hurst_len + mom_len, n):
        # Calculate Hurst exponent approximation
        window = prices.iloc[i - hurst_len:i].values
        
        hurst_sum = 0
        count = 0
        for scale in range(2, 11):
            if len(window) >= scale:
                chunks = len(window) // scale
                if chunks > 0:
                    rs_values = []
                    for c in range(chunks):
                        chunk = window[c * scale:(c + 1) * scale]
                        if len(chunk) > 1 and np.std(chunk) > 0:
                            r = np.max(chunk) - np.min(chunk)
                            s = np.std(chunk)
                            rs_values.append(r / s)
                    if rs_values:
                        hurst_sum += np.mean(rs_values)
                        count += 1
        
        hurst = (hurst_sum / count) if count > 0 else 0.5
        hurst = max(0.0, min(1.0, hurst / 2))  # Normalize to 0-1
        
        # Momentum
        if i >= mom_len:
            mom = (prices.iloc[i] / prices.iloc[i - mom_len] - 1) * 100
        else:
            mom = 0
        
        # Hurst-adjusted momentum
        if hurst > 0.5:
            adj_mom = mom * (1 + (hurst - 0.5) * 2)
        else:
            adj_mom = mom * (1 - (0.5 - hurst))
        
        osc[i] = adj_mom
    
    # Smooth with EMA
    osc_series = pd.Series(osc)
    smoothed = osc_series.ewm(span=smooth, adjust=False).mean().values
    
    # Normalize to -100 to +100
    for i in range(hurst_len + mom_len + smooth, n):
        window = smoothed[max(0, i - 252):i + 1]
        valid = window[~np.isnan(window)]
        if len(valid) > 10:
            pct_5 = np.percentile(valid, 5)
            pct_95 = np.percentile(valid, 95)
            if pct_95 - pct_5 > 0:
                normalized = 200 * (smoothed[i] - pct_5) / (pct_95 - pct_5) - 100
                osc[i] = max(-100, min(100, normalized))
    
    # Trend signal
    for i in range(1, n):
        if not np.isnan(osc[i]):
            trend[i] = 1 if osc[i] > 0 else 0
    
    return osc, trend


def calculate_relative_strength(aligned: pd.DataFrame, lookback: int = 32) -> pd.DataFrame:
    """Calculate relative strength scores for asset ranking."""
    
    crypto_cols = [c for c in CRYPTO_ASSETS if c in aligned.columns]
    
    # Calculate all pair ratios
    ratios = {}
    for i, a1 in enumerate(crypto_cols):
        for a2 in crypto_cols[i + 1:]:
            ratio = aligned[a1] / aligned[a2]
            ratios[f"{a1}/{a2}"] = ratio
    
    ratio_df = pd.DataFrame(ratios, index=aligned.index)
    
    # Calculate momentum of ratios
    momentum = ratio_df.pct_change(lookback)
    
    # Score each asset
    scores = pd.DataFrame(index=aligned.index, columns=crypto_cols)
    
    for asset in crypto_cols:
        asset_score = pd.Series(0.0, index=aligned.index)
        for col in momentum.columns:
            if col.startswith(f"{asset}/"):
                asset_score += momentum[col].fillna(0)
            elif col.endswith(f"/{asset}"):
                asset_score -= momentum[col].fillna(0)
        scores[asset] = asset_score
    
    return scores


# =============================================================================
# BACKTEST SIMULATION
# =============================================================================

def run_backtest(aligned: pd.DataFrame, params: dict = None) -> pd.DataFrame:
    """
    Run EMRS backtest with TOTAL as market index.
    
    Key change: risk_on is determined by TOTAL Laguerre filter, not BTC.
    """
    
    if params is None:
        params = DEFAULT_PARAMS
    
    hurst_length = params["hurst_length"]
    momentum_length = params["momentum_length"]
    lookback = params["lookback"]
    smoothing = params["smoothing"]
    lag_gamma = params["lag_gamma"]
    lag_adaptive = params["lag_adaptive"]
    
    crypto_cols = [c for c in CRYPTO_ASSETS if c in aligned.columns]
    
    # Calculate TOTAL Laguerre filter (market risk signal)
    print("\n📈 Calculating TOTAL Laguerre filter (market index)...")
    total_filter, risk_on = laguerre_adaptive_filter(
        aligned["TOTAL"], 
        base_gamma=lag_gamma, 
        adaptive_period=lag_adaptive
    )
    
    # Calculate Hurst oscillators for each crypto
    print("📊 Calculating Hurst oscillators...")
    trend = {}
    for asset in crypto_cols:
        _, trend[asset] = hurst_oscillator(
            aligned[asset],
            hurst_len=hurst_length,
            mom_len=momentum_length,
            smooth=smoothing
        )
    
    # Calculate GOLD signal
    if "GOLD" in aligned.columns:
        gold_first_valid = aligned["GOLD"].first_valid_index()
        gold_start_idx = aligned.index.get_loc(gold_first_valid) if gold_first_valid else len(aligned)
        _, gold_signal = laguerre_adaptive_filter(
            aligned["GOLD"].dropna(),
            base_gamma=lag_gamma,
            adaptive_period=lag_adaptive
        )
        gold_up = np.zeros(len(aligned), dtype=int)
        gold_up[gold_start_idx:gold_start_idx + len(gold_signal)] = gold_signal
    else:
        gold_up = np.zeros(len(aligned), dtype=int)
    
    # Calculate relative strength scores
    print("⚖️ Calculating relative strength scores...")
    scores = calculate_relative_strength(aligned, lookback=lookback)
    
    # Simulation
    print("\n🚀 Running simulation...")
    n = len(aligned)
    warmup = max(hurst_length + momentum_length + smoothing, lag_adaptive) + lookback + 10
    
    results = []
    equity = 1.0
    prev_hold = "CASH"
    
    for i in range(warmup, n):
        date = aligned.index[i]
        
        # Calculate return from previous holding (using X-1 to X-2 prices)
        if prev_hold != "CASH" and prev_hold in aligned.columns:
            prev_price = aligned[prev_hold].iloc[i - 2]
            curr_price = aligned[prev_hold].iloc[i - 1]
            if prev_price > 0 and not np.isnan(prev_price) and not np.isnan(curr_price):
                daily_return = (curr_price - prev_price) / prev_price
                equity *= (1 + daily_return)
        
        # Generate signal using X-1 data
        # Get asset scores from X-1
        day_scores = scores.iloc[i - 1]
        valid_scores = day_scores.dropna()
        
        if len(valid_scores) > 0:
            sorted_assets = valid_scores.sort_values(ascending=False).index.tolist()
        else:
            sorted_assets = []
        
        hold_today = "CASH"
        
        # =====================================================================
        # SELECTION LOGIC - OPTION A: TOP SCORER (allocate to #1 if in uptrend)
        # =====================================================================
        # top_scorer = sorted_assets[0] if sorted_assets else None
        # if risk_on[i - 1] == 1 and top_scorer is not None:
        #     if trend[top_scorer][i - 1] == 1:
        #         hold_today = top_scorer
        # elif gold_up[i - 1] == 1 and "GOLD" in aligned.columns:
        #     hold_today = "GOLD"
        
        # =====================================================================
        # SELECTION LOGIC - OPTION B: SKIP TOP (skip #1, pick first in uptrend)
        # =====================================================================
        candidates = sorted_assets[1:] if len(sorted_assets) > 1 else []
        if risk_on[i - 1] == 1 and len(candidates) > 0:
            for asset in candidates:
                if asset in trend and trend[asset][i - 1] == 1:
                    hold_today = asset
                    break
        elif gold_up[i - 1] == 1 and "GOLD" in aligned.columns:
            hold_today = "GOLD"
        
        # Record result
        results.append({
            "date": date,
            "equity": equity,
            "hold": hold_today,
            "risk_on": risk_on[i - 1],
            "total_price": aligned["TOTAL"].iloc[i - 1],
        })
        
        prev_hold = hold_today
    
    results_df = pd.DataFrame(results)
    results_df.set_index("date", inplace=True)
    
    return results_df


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
    print("=" * 60)
    print("EMRS Daily Update - TOTAL as Market Index")
    print("=" * 60)
    
    # Load data
    print("\n📥 Loading data...")
    aligned = load_all_data(TOTAL_SHEET_URL, days=1500)
    
    if aligned.empty:
        print("❌ Failed to load data")
        return
    
    # Run backtest
    results = run_backtest(aligned, DEFAULT_PARAMS)
    
    # Calculate stats
    total_return = (results["equity"].iloc[-1] / results["equity"].iloc[0] - 1) * 100
    
    # BTC buy & hold for comparison
    btc_start = aligned["BTC"].iloc[results.index.get_loc(results.index[0])]
    btc_end = aligned["BTC"].iloc[-1]
    btc_return = (btc_end / btc_start - 1) * 100
    
    # TOTAL buy & hold
    total_start = aligned["TOTAL"].iloc[results.index.get_loc(results.index[0])]
    total_end = aligned["TOTAL"].iloc[-1]
    total_bh_return = (total_end / total_start - 1) * 100
    
    print("\n" + "=" * 60)
    print("📊 BACKTEST RESULTS")
    print("=" * 60)
    print(f"Period: {results.index[0].date()} to {results.index[-1].date()}")
    print(f"System Return:     {total_return:,.1f}%")
    print(f"BTC Buy & Hold:    {btc_return:,.1f}%")
    print(f"TOTAL Buy & Hold:  {total_bh_return:,.1f}%")
    print(f"Final Equity:      {results['equity'].iloc[-1]:.4f}")
    
    # Today's signal
    print("\n" + "=" * 60)
    print("📡 TODAY'S SIGNAL")
    print("=" * 60)
    latest = results.iloc[-1]
    print(f"Date:     {results.index[-1].date()}")
    print(f"Hold:     {latest['hold']}")
    print(f"Risk On:  {'YES' if latest['risk_on'] == 1 else 'NO'}")
    print(f"TOTAL:    ${latest['total_price']:,.0f}")
    
    # Save results
    results.to_csv(OUTPUT_FILE)
    print(f"\n💾 Results saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()