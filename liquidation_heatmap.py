"""
Liquidation Heatmap - CoinGlass Model 2 Style
Uses CCXT for reliable data fetching
"""

import numpy as np
import pandas as pd
import ccxt
from datetime import datetime, timedelta, timezone
import time


# Timeframe configurations
# Format: (total_hours, ccxt_interval, resample_to_hours)
TIMEFRAMES = {
    "12 hour": (12, "5m", None),
    "24 hour": (24, "5m", None),
    "48 hour": (48, "15m", None),
    "3 day": (72, "15m", None),
    "1 week": (336, "30m", None),
    "2 week": (336, "1h", None),
    "1 month": (720, "1h", 2),
    "3 month": (2160, "1h", 6),
    "6 month": (4320, "1h", 12),
    "1 year": (8760, "1d", None),
    "2 year": (17520, "2d", None),
}

# Symbol mapping
SYMBOLS = {
    "BTC": "BTC/USDT",
    "ETH": "ETH/USDT",
    "SOL": "SOL/USDT",
    "XRP": "XRP/USDT",
    "BNB": "BNB/USDT",
    "DOGE": "DOGE/USDT",
    "ADA": "ADA/USDT",
    "LINK": "LINK/USDT",
    "AVAX": "AVAX/USDT",
    "SUI": "SUI/USDT",
}


def get_exchange():
    """Get a working exchange - tries multiple options."""
    # Try exchanges in order of preference
    exchanges_to_try = [
        ('binance', {}),
        ('binanceus', {}),
        ('kraken', {}),
        ('coinbasepro', {}),
    ]
    
    for exchange_id, config in exchanges_to_try:
        try:
            exchange_class = getattr(ccxt, exchange_id)
            exchange = exchange_class({
                'enableRateLimit': True,
                'timeout': 30000,
                **config
            })
            # Test if it works
            exchange.load_markets()
            print(f"Using exchange: {exchange_id}")
            return exchange, exchange_id
        except Exception as e:
            print(f"  {exchange_id} failed: {e}")
            continue
    
    raise Exception("No working exchange found")


def fetch_ohlcv(exchange, symbol: str, timeframe: str, since_hours: int) -> pd.DataFrame:
    """Fetch OHLCV data using CCXT with pagination."""
    
    # Calculate start time
    since_dt = datetime.now(timezone.utc) - timedelta(hours=since_hours + 24)
    since_ms = int(since_dt.timestamp() * 1000)
    
    all_candles = []
    limit = 1000
    
    while True:
        try:
            candles = exchange.fetch_ohlcv(symbol, timeframe, since=since_ms, limit=limit)
            
            if not candles:
                break
            
            all_candles.extend(candles)
            
            # Move to next batch
            last_ts = candles[-1][0]
            since_ms = last_ts + 1
            
            if len(candles) < limit:
                break
            
            time.sleep(exchange.rateLimit / 1000)
            
        except Exception as e:
            print(f"Fetch error: {e}")
            break
    
    if not all_candles:
        raise ValueError(f"No data returned for {symbol}")
    
    df = pd.DataFrame(all_candles, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
    df.set_index('timestamp', inplace=True)
    df.index = df.index.tz_localize(None)
    df = df[~df.index.duplicated(keep='last')]
    
    return df[['Open', 'High', 'Low', 'Close']]


def resample_ohlc(df: pd.DataFrame, hours: int) -> pd.DataFrame:
    """Resample OHLC data to larger intervals."""
    return df.resample(f'{hours}h').agg({
        'Open': 'first',
        'High': 'max',
        'Low': 'min',
        'Close': 'last',
    }).dropna()


def fill_gaps(df: pd.DataFrame, freq: str) -> pd.DataFrame:
    """Fill gaps in OHLC data."""
    if len(df) < 2:
        return df
    
    freq_map = {
        '1m': '1min', '5m': '5min', '15m': '15min', '30m': '30min',
        '1h': '1h', '2h': '2h', '4h': '4h', '1d': '1D',
    }
    
    pd_freq = freq_map.get(freq, '1h')
    
    try:
        full_index = pd.date_range(start=df.index[0], end=df.index[-1], freq=pd_freq)
        df = df.reindex(full_index).ffill().bfill()
    except:
        df = df.ffill().bfill()
    
    return df


def calculate_liquidation_heatmap(
    symbol: str = "BTC",
    timeframe: str = "1 month",
    price_buckets: int = 200,
) -> dict:
    """Calculate liquidation heatmap."""
    
    if timeframe not in TIMEFRAMES:
        timeframe = "1 month"
    
    total_hours, ccxt_tf, resample_hours = TIMEFRAMES[timeframe]
    
    # Clean symbol
    clean_symbol = symbol.replace("-USD", "").replace("/USDT", "").upper()
    ccxt_symbol = SYMBOLS.get(clean_symbol, f"{clean_symbol}/USDT")
    
    # Leverage configs
    leverage_configs = [
        (2, 0.05), (3, 0.08), (5, 0.15), (10, 0.25), (15, 0.20),
        (20, 0.25), (25, 0.30), (50, 0.35), (75, 0.20), (100, 0.25), (125, 0.15),
    ]
    
    # Get exchange and fetch data
    exchange, exchange_id = get_exchange()
    
    print(f"Fetching {ccxt_symbol} from {exchange_id}...")
    df = fetch_ohlcv(exchange, ccxt_symbol, ccxt_tf, total_hours + 72)
    print(f"  Got {len(df)} candles")
    
    # Process data
    df = fill_gaps(df, ccxt_tf)
    
    if resample_hours:
        df = resample_ohlc(df, resample_hours)
        df = df.ffill().bfill()
    
    # Limit bars
    if resample_hours:
        target_bars = int(total_hours / resample_hours)
    elif ccxt_tf == '1d':
        target_bars = int(total_hours / 24)
    elif ccxt_tf.endswith('m'):
        target_bars = int(total_hours * 60 / int(ccxt_tf.replace('m', '')))
    elif ccxt_tf.endswith('h'):
        target_bars = int(total_hours / int(ccxt_tf.replace('h', '')))
    else:
        target_bars = 365
    
    df = df.tail(min(target_bars, len(df))).ffill().bfill().dropna()
    
    n_candles = len(df)
    if n_candles < 10:
        raise ValueError(f"Not enough data: only {n_candles} candles")
    
    timestamps = df.index
    highs = df['High'].values.astype(float)
    lows = df['Low'].values.astype(float)
    closes = df['Close'].values.astype(float)
    current_price = closes[-1]
    
    # Price range
    price_min = np.nanmin(lows) * 0.90
    price_max = np.nanmax(highs) * 1.10
    price_levels = np.linspace(price_min, price_max, price_buckets)
    price_step = price_levels[1] - price_levels[0]
    
    # Build heatmap
    heatmap = np.zeros((n_candles, price_buckets))
    liq_events = []
    
    for i in range(n_candles):
        candle_close = closes[i]
        if np.isnan(candle_close):
            continue
            
        for leverage, weight in leverage_configs:
            long_liq = candle_close * (1 - 1/leverage)
            short_liq = candle_close * (1 + 1/leverage)
            
            if price_min <= long_liq <= price_max:
                bucket = min(max(int((long_liq - price_min) / price_step), 0), price_buckets - 1)
                end_candle = n_candles
                for j in range(i + 1, n_candles):
                    if not np.isnan(lows[j]) and lows[j] <= long_liq:
                        end_candle = j
                        break
                liq_events.append((i, end_candle, bucket, weight))
            
            if price_min <= short_liq <= price_max:
                bucket = min(max(int((short_liq - price_min) / price_step), 0), price_buckets - 1)
                end_candle = n_candles
                for j in range(i + 1, n_candles):
                    if not np.isnan(highs[j]) and highs[j] >= short_liq:
                        end_candle = j
                        break
                liq_events.append((i, end_candle, bucket, weight))
    
    for start, end, bucket, strength in liq_events:
        for b_offset in [-1, 0, 1]:
            b = bucket + b_offset
            if 0 <= b < price_buckets:
                heatmap[start:end, b] += strength if b_offset == 0 else strength * 0.5
    
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max()
    heatmap = np.power(heatmap, 0.7)
    
    # Find zones
    final_col = heatmap[-1, :]
    current_bucket = min(max(int((current_price - price_min) / price_step), 0), price_buckets - 1)
    
    long_zone = None
    if current_bucket > 5:
        below = final_col[:current_bucket]
        if len(below) > 0 and np.max(below) > 0.1:
            peak_idx = np.argmax(below)
            long_zone = {'price': price_levels[peak_idx], 'intensity': below[peak_idx]}
    
    short_zone = None
    if current_bucket < price_buckets - 5:
        above = final_col[current_bucket:]
        if len(above) > 0 and np.max(above) > 0.1:
            peak_idx = np.argmax(above) + current_bucket
            short_zone = {'price': price_levels[peak_idx], 'intensity': final_col[peak_idx]}
    
    interval_str = f"{resample_hours}H" if resample_hours else ("1D" if ccxt_tf == '1d' else ccxt_tf.upper())
    
    return {
        'heatmap': heatmap,
        'price_levels': price_levels,
        'timestamps': timestamps,
        'ohlc': df[['Open', 'High', 'Low', 'Close']],
        'current_price': current_price,
        'long_zone': long_zone,
        'short_zone': short_zone,
        'interval': interval_str,
        'n_bars': n_candles,
    }


if __name__ == "__main__":
    data = calculate_liquidation_heatmap("BTC", timeframe="1 week")
    print(f"Got {data['n_bars']} bars, price=${data['current_price']:,.2f}")