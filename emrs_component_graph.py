import pandas as pd
import numpy as np
import pandas_ta as ta
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import warnings
import time

warnings.filterwarnings("ignore")

# --- CONFIGURATION ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0krUCPQ1t0iBUo/export?format=csv"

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

# EMRS Parameters
HURST_LENGTH = 20
MOMENTUM_LENGTH = 14    
LOOKBACK = 50
SMOOTHING = 1
LAG_GAMMA = 0.5
LAG_ADAPTIVE = 20

# --- DATA FETCHING ---
# --- DATA FETCHING ---
def fetch_all_data():
    """Fetch ALL data from the single Google Sheet CSV."""
    print(f"Fetching data from Google Sheets...", end=" ", flush=True)
    try:
        # 1. Read CSV
        df = pd.read_csv(SHEET_URL)
        
        # 2. Rename columns to match system expectations (lowercase -> UPPERCASE)
        rename_map = {
            'time': 'timestamp',
            'total': 'TOTAL',
            'gold': 'GOLD',
            'btc': 'BTC',
            'eth': 'ETH',
            'sol': 'SOL',
            'xrp': 'XRP',
            'bnb': 'BNB',
            'doge': 'DOGE',
            'ada': 'ADA',
            'link': 'LINK',
            'hype': 'HYPE',
            'sui': 'SUI'
        }
        df.rename(columns=rename_map, inplace=True)
        
        # 3. Process Timestamp
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s', utc=True)
        df.set_index('timestamp', inplace=True)
        df.index = df.index.normalize()
        df.index = df.index.tz_localize(None)
        
        # 4. Handle duplicates
        df = df[~df.index.duplicated(keep='last')]
        
        print(f"Done. {len(df)} rows.")
        return df
        
    except Exception as e:
        print(f"FAILED ({e})")
        return pd.DataFrame()

# --- INDICATORS ---
def get_laguerre_filter(close_series):
    prices = close_series.values
    n = len(prices)
    L0, L1, L2, L3 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    L0_a, L1_a, L2_a, L3_a = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    estimate = np.zeros(n)
    final_filter = np.zeros(n)
    error_cov = 1.0
    
    rolling_std = close_series.rolling(LAG_ADAPTIVE).std(ddof=0).values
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
    signal = (filter_trend & price_trend).astype(int)
    
    return smoothed, signal

def calculate_hurst_oscillator(series):
    rolling_hurst_sum = pd.Series(0.0, index=series.index)
    for scale in range(2, 11):
        high = series.rolling(scale).max()
        low = series.rolling(scale).min()
        rng = high - low
        avg_range = rng.rolling(HURST_LENGTH - scale + 1).mean()
        stdev_val = series.rolling(scale).std(ddof=0)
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
    return ta.ema(normalized, length=SMOOTHING)

# --- PLOTTING HELPERS ---
def add_laguerre_trace(fig, row, col, price, filt, sig, name):
    # Price
    fig.add_trace(go.Scatter(
        x=price.index, y=price.values, mode='lines', name=f'{name} Price',
        line=dict(color='gray', width=1), opacity=0.5
    ), row=row, col=col)
    
    # Bearish (Pink)
    fig.add_trace(go.Scatter(
        x=filt.index, y=filt.values, mode='lines', name=f'{name} Bearish',
        line=dict(color='#ec4899', width=2), showlegend=False
    ), row=row, col=col)
    
    # Bullish (Blue)
    bullish = filt.copy()
    bullish[sig == 0] = np.nan
    fig.add_trace(go.Scatter(
        x=bullish.index, y=bullish.values, mode='lines', name=f'{name} Bullish',
        line=dict(color='#22d3ee', width=2), showlegend=False
    ), row=row, col=col)

def add_hurst_trace(fig, row, col, price, hurst, name):
    # Price (Left Axis)
    fig.add_trace(go.Scatter(
        x=price.index, y=price.values, mode='lines', name=f'{name} Price',
        line=dict(color='#94a3b8', width=1)
    ), row=row, col=col, secondary_y=False)
    
    # Hurst (Right Axis)
    fig.add_trace(go.Scatter(
        x=hurst.index, y=hurst.values, mode='lines', name=f'{name} Hurst',
        line=dict(color='#f59e0b', width=1.5), fill='tozeroy'
    ), row=row, col=col, secondary_y=True)
    
    fig.add_hline(y=0, line_dash="dash", line_color="white", row=row, col=col, secondary_y=True)

# --- MAIN ---
def main():
    print("--- EMRS DASHBOARD GENERATOR ---")
    
    # 1. Fetch Data
    df_all = fetch_all_data()
    if df_all.empty:
        print("ERROR: No data fetched.")
        return

    # Fill and filter
    df_all = df_all.ffill()
    
    # Extract Series
    total_series = df_all['TOTAL']
    gold_series = df_all['GOLD']
    
    # Crypto Assets
    crypto_cols = [c for c in df_all.columns if c not in ['TOTAL', 'GOLD']]
    crypto_data = {col: df_all[col] for col in crypto_cols}
    
    print(f"Loaded {len(crypto_cols)} crypto assets.")

    # 2. Calculate Indicators
    print("Calculating Indicators...")
    # TOTAL & Gold
    total_lag, total_sig = get_laguerre_filter(total_series)
    gold_lag, gold_sig = get_laguerre_filter(gold_series)
    
    # Cryptos
    crypto_results = {}
    for name, series in crypto_data.items():
        hurst = calculate_hurst_oscillator(series)
        crypto_results[name] = {'price': series, 'hurst': hurst, 'trend': (hurst > 0).astype(int)}

    # Rankings
    print("Calculating Rankings...")
    df_close = pd.DataFrame(crypto_data).ffill()
    pair_scores = {a: pd.Series(0.0, index=df_close.index) for a in crypto_data.keys()}
    for a in crypto_data:
        for b in crypto_data:
            if a != b:
                ratio = df_close[a] / df_close[b]
                pair_scores[a] += calculate_hurst_oscillator(ratio).fillna(0)
    scores_df = pd.DataFrame(pair_scores)

    # 3. Print Rankings
    print("\n" + "="*60)
    print("LAST 5 DAYS RANKINGS (Score | Trend)")
    print("="*60)
    last_dates = df_close.index[-5:]
    for date in last_dates:
        date_str = date.strftime('%Y-%m-%d')
        print(f"\n--- {date_str} ---")
        day_scores = []
        for asset in crypto_data:
            if date in scores_df.index:
                s = scores_df.loc[date, asset]
                t = crypto_results[asset]['trend'].loc[date]
                day_scores.append((asset, s, t))
        
        day_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Determine selection (Option B: Skip Top, Pick Next Uptrend)
        selected_asset = None
        candidates = day_scores[1:]
        if len(candidates) > 0:
            for asset, score, trend in candidates:
                if trend == 1:
                    selected_asset = asset
                    break
        
        print(f"{'Rank':<5} {'Asset':<10} {'Score':<10} {'Trend':<5} {'Status'}")
        print("-" * 45)
        for rank, (asset, score, trend) in enumerate(day_scores, 1):
            status = ""
            if asset == selected_asset:
                status = "<-- PICK"
            elif rank == 1:
                status = "(Skipped Top)"
            
            print(f"{rank:<5} {asset:<10} {score:<10.2f} {trend:<5} {status}")

    # 4. Generate Plot
    print("\nGenerating Dashboard Plot...")
    num_cryptos = len(crypto_results)
    total_rows = 2 + num_cryptos
    
    # Titles
    titles = ["TOTAL Market Cap", "Gold (XAUT)"] + list(crypto_results.keys())
    
    fig = make_subplots(
        rows=total_rows, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.02,
        subplot_titles=titles,
        specs=[[{"secondary_y": False}]] * 2 + [[{"secondary_y": True}]] * num_cryptos,
        row_heights=[0.15, 0.15] + [0.7/num_cryptos]*num_cryptos # Give top charts more space
    )

    # Row 1: TOTAL
    start_idx = 100
    add_laguerre_trace(fig, 1, 1, total_series.iloc[start_idx:], total_lag.iloc[start_idx:], total_sig.iloc[start_idx:], "TOTAL")
    
    # Row 2: Gold
    add_laguerre_trace(fig, 2, 1, gold_series.iloc[start_idx:], gold_lag.iloc[start_idx:], gold_sig.iloc[start_idx:], "GOLD")
    
    # Rows 3+: Cryptos
    row = 3
    for name, data in crypto_results.items():
        add_hurst_trace(fig, row, 1, data['price'].iloc[start_idx:], data['hurst'].iloc[start_idx:], name)
        row += 1

    fig.update_layout(
        title='EMRS System Dashboard',
        template='plotly_dark',
        height=300 * total_rows,
        showlegend=False
    )
    
    fig.show()
    print("Done.")

if __name__ == "__main__":
    main()
