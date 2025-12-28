"""
Liquidation Heatmap API Router
CoinGlass-style liquidation heatmap with proper calculation
Ported from original Streamlit implementation

Data Sources:
- CoinGecko: Daily data (1y, 2y timeframes)
- ccxt: Sub-daily data (1d, 3d, 7d, 1m, 3m, 6m timeframes)
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import ccxt
import time

# Import CoinGecko service for daily data
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
try:
    from backend.services.coingecko_service import get_ohlc_data
    HAS_COINGECKO = True
except ImportError:
    HAS_COINGECKO = False

router = APIRouter()

# Timeframe configurations: (total_hours, ccxt_interval, resample_to_hours, use_coingecko)
# CoinGecko OHLC only supports up to 180 days, so use for 1y with resampling
TIMEFRAMES = {
    "1d": (24, "5m", None, False),       # Sub-daily: use ccxt
    "2d": (48, "15m", None, False),      # Sub-daily: use ccxt
    "3d": (72, "15m", None, False),      # Sub-daily: use ccxt
    "7d": (336, "30m", None, False),     # Sub-daily: use ccxt
    "1m": (720, "1h", 2, False),         # Sub-daily: use ccxt
    "3m": (2160, "1h", 6, False),        # Sub-daily: use ccxt
    "6m": (4320, "1h", 12, False),       # Sub-daily: use ccxt
    "1y": (8760, "1d", None, True),      # Daily: use CoinGecko (180 days)
    "2y": (17520, "1d", 2, True),        # Daily: use CoinGecko (180 days, resampled)
}

# Symbol mapping
SYMBOLS = {
    "BTC": "BTC/USDT",
    "ETH": "ETH/USDT",
    "SOL": "SOL/USDT",
    "XRP": "XRP/USDT",
}

# CoinGecko coin ID mapping
COINGECKO_IDS = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "XRP": "ripple",
}


class LiquidationZone(BaseModel):
    price: float
    intensity: float


class LiquidationResponse(BaseModel):
    symbol: str
    current_price: float
    long_zone: Optional[LiquidationZone]
    short_zone: Optional[LiquidationZone]
    heatmap: List[List[float]]
    price_levels: List[float]
    timestamps: List[str]
    ohlc_data: List[Dict[str, Any]]
    interval: str
    n_bars: int
    last_updated: str


def get_exchange():
    """Get a working exchange - tries multiple options."""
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
            exchange.load_markets()
            return exchange, exchange_id
        except Exception as e:
            continue
    
    raise Exception("No working exchange found")


def fetch_ohlcv(exchange, symbol: str, timeframe: str, since_hours: int) -> pd.DataFrame:
    """Fetch OHLCV data using CCXT with pagination."""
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
            last_ts = candles[-1][0]
            since_ms = last_ts + 1
            
            if len(candles) < limit:
                break
            
            time.sleep(exchange.rateLimit / 1000)
            
        except Exception as e:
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


def calculate_liquidation_heatmap(symbol: str, timeframe: str, price_buckets: int = 200) -> dict:
    """Calculate liquidation heatmap - CoinGlass style.
    
    Uses CoinGecko for daily timeframes (1y, 2y) and ccxt for sub-daily.
    """
    
    if timeframe not in TIMEFRAMES:
        timeframe = "7d"
    
    total_hours, ccxt_tf, resample_hours, use_coingecko = TIMEFRAMES[timeframe]
    
    # Clean symbol
    clean_symbol = symbol.replace("-USD", "").replace("/USDT", "").upper()
    ccxt_symbol = SYMBOLS.get(clean_symbol, f"{clean_symbol}/USDT")
    coingecko_id = COINGECKO_IDS.get(clean_symbol, clean_symbol.lower())
    
    # Leverage configs
    leverage_configs = [
        (2, 0.05), (3, 0.08), (5, 0.15), (10, 0.25), (15, 0.20),
        (20, 0.25), (25, 0.30), (50, 0.35), (75, 0.20), (100, 0.25), (125, 0.15),
    ]
    
    # Fetch data - use CoinGecko for daily, ccxt for sub-daily
    df = None
    
    if use_coingecko and HAS_COINGECKO:
        try:
            # CoinGecko OHLC supports up to 180 days on Basic plan
            days = min(180, int(total_hours / 24) + 10)
            print(f"Fetching {clean_symbol} OHLC from CoinGecko ({days} days)...")
            df = get_ohlc_data(coingecko_id, days=days)
            if not df.empty:
                # Rename columns to match expected format
                df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close'})
        except Exception as e:
            print(f"CoinGecko fetch failed: {e}, falling back to ccxt")
            df = None
    
    # Fallback to ccxt or use ccxt for sub-daily
    if df is None or df.empty:
        exchange, exchange_id = get_exchange()
        df = fetch_ohlcv(exchange, ccxt_symbol, ccxt_tf, total_hours + 72)
    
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
            long_zone = {'price': float(price_levels[peak_idx]), 'intensity': float(below[peak_idx])}
    
    short_zone = None
    if current_bucket < price_buckets - 5:
        above = final_col[current_bucket:]
        if len(above) > 0 and np.max(above) > 0.1:
            peak_idx = np.argmax(above) + current_bucket
            short_zone = {'price': float(price_levels[peak_idx]), 'intensity': float(final_col[peak_idx])}
    
    interval_str = f"{resample_hours}H" if resample_hours else ("1D" if ccxt_tf == '1d' else ccxt_tf.upper())
    
    # Convert OHLC to list of dicts for JSON
    ohlc_list = []
    for idx, row in df.iterrows():
        ohlc_list.append({
            'date': idx.strftime('%Y-%m-%d'),
            'open': float(row['Open']),
            'high': float(row['High']),
            'low': float(row['Low']),
            'close': float(row['Close']),
        })
    
    return {
        'symbol': clean_symbol,
        'heatmap': heatmap.T.tolist(),  # Transpose for correct orientation
        'price_levels': price_levels.tolist(),
        'timestamps': [t.strftime('%Y-%m-%d %H:%M') for t in timestamps],
        'ohlc_data': ohlc_list,
        'current_price': float(current_price),
        'long_zone': long_zone,
        'short_zone': short_zone,
        'interval': interval_str,
        'n_bars': n_candles,
    }


@router.get("/data")
async def get_liquidation_data(
    symbol: str = Query(default="BTC", description="Symbol (BTC, ETH, SOL, XRP)"),
    timeframe: str = Query(default="7d", description="Timeframe (1d, 3d, 7d, 1m, 3m)"),
):
    """Get liquidation heatmap data."""
    try:
        data = calculate_liquidation_heatmap(symbol, timeframe)
        data['last_updated'] = datetime.utcnow().isoformat()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
