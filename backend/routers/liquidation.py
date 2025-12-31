"""Liquidation Heatmap - CoinGlass-style visualization with smart granularity."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_db, COINS
from cache import cached

router = APIRouter()

# Timeframe → (source_granularity, aggregate_factor, hours_needed)
# source_gran: the granularity to fetch from API
# agg_factor: how many source candles to combine (1 = no aggregation)
# For 15m: fetch 5m and combine 3 candles
# For 4h: fetch 1h and combine 4 candles
TIMEFRAMES = {
    "1d": ("5m", 1, 24),          # 5-min candles, no aggregation
    "3d": ("5m", 3, 72),          # 5-min → 15-min (combine 3)
    "7d": ("1h", 1, 168),         # 1-hour candles
    "1m": ("1h", 4, 720),         # 1-hour → 4-hour (combine 4)
    "3m": ("daily", 1, 2160),     # Daily candles
    "6m": ("daily", 1, 4320),     # Daily candles
    "1y": ("daily", 1, 8760),     # Daily candles
    "2y": ("daily", 1, 17520),    # Daily candles
}

LEVERAGE = [(2, 0.05), (3, 0.08), (5, 0.15), (10, 0.25), (15, 0.20), (20, 0.25), (25, 0.30), (50, 0.35), (75, 0.20), (100, 0.25), (125, 0.15)]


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


def aggregate_candles(df: pd.DataFrame, factor: int) -> pd.DataFrame:
    """Combine candles: 3×5m→15m, 4×1h→4h, etc."""
    if factor <= 1 or df.empty:
        return df
    
    # Create bucket indices
    df = df.copy()
    df["bucket"] = df.index // factor
    
    agg = df.groupby("bucket").agg({
        "Open": "first", "High": "max", "Low": "min", "Close": "last"
    })
    agg.index = range(len(agg))
    return agg


def get_ohlc(symbol: str, timeframe: str) -> pd.DataFrame:
    """Fetch OHLC with smart granularity - direct from API, no cache."""
    cfg = TIMEFRAMES.get(timeframe, TIMEFRAMES["7d"])
    src_gran, agg_factor, hours = cfg
    days = hours // 24 + 2
    
    coin = COINS.get(symbol.upper(), symbol.lower())
    db = get_db()
    
    # Fetch directly from API
    now = int(datetime.now(timezone.utc).timestamp())
    start = now - days * 86400
    df = db.fetch_data(coin, src_gran, start, now)
    
    if df.empty:
        raise HTTPException(status_code=500, detail=f"No data for {symbol}")
    
    # Convert to standard OHLC format
    df = df.rename(columns={"o": "Open", "h": "High", "l": "Low", "c": "Close"})
    df = df.reset_index(drop=True)
    
    # Aggregate if needed
    if agg_factor > 1:
        df = aggregate_candles(df, agg_factor)
    
    # Limit to reasonable number of bars
    max_bars = min(hours, 500)
    df = df.tail(max_bars)
    
    # Add timestamp column
    df["timestamp"] = pd.date_range(end=datetime.now(timezone.utc), periods=len(df), freq="h")
    df.set_index("timestamp", inplace=True)
    
    return df


def calc_heatmap(df: pd.DataFrame, buckets: int = 200) -> tuple:
    price_min, price_max = df["Low"].min() * 0.85, df["High"].max() * 1.15
    price_levels = np.linspace(price_min, price_max, buckets)
    heatmap = np.zeros((buckets, len(df)))
    
    for bar_idx, (_, row) in enumerate(df.iterrows()):
        entry = (row["Open"] + row["Close"]) / 2
        for lev, weight in LEVERAGE:
            long_liq = entry * (1 - 1/lev)
            short_liq = entry * (1 + 1/lev)
            
            if long_liq >= price_min:
                idx = int((long_liq - price_min) / (price_max - price_min) * (buckets - 1))
                if 0 <= idx < buckets:
                    heatmap[idx, bar_idx] += weight * lev
            
            if short_liq <= price_max:
                idx = int((short_liq - price_min) / (price_max - price_min) * (buckets - 1))
                if 0 <= idx < buckets:
                    heatmap[idx, bar_idx] += weight * lev
    
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max() * 100
    
    return heatmap, price_levels


def find_zones(heatmap: np.ndarray, prices: np.ndarray, current: float) -> tuple:
    intensity = heatmap.sum(axis=1)
    current_idx = np.searchsorted(prices, current)
    
    long_zone = None
    if current_idx > 0:
        below = intensity[:current_idx]
        if below.max() > 0:
            idx = below.argmax()
            long_zone = LiquidationZone(price=round(float(prices[idx]), 2), intensity=round(float(below[idx]), 2))
    
    short_zone = None
    if current_idx < len(prices):
        above = intensity[current_idx:]
        if above.max() > 0:
            idx = above.argmax() + current_idx
            short_zone = LiquidationZone(price=round(float(prices[idx]), 2), intensity=round(float(above[idx]), 2))
    
    return long_zone, short_zone


VALID_SYMBOLS = {"BTC", "ETH", "SOL", "XRP"}
VALID_TIMEFRAMES = {"1d", "2d", "3d", "7d", "1m", "3m", "6m", "1y", "2y"}


@router.get("/data", response_model=LiquidationResponse)
@cached(ttl=300, key_prefix="liquidation")
async def get_liquidation_data(
    symbol: str = Query(default="BTC", description="Trading symbol (BTC, ETH, SOL, XRP)"),
    timeframe: str = Query(default="7d", description="Timeframe (1d, 2d, 3d, 7d, 1m, 3m, 6m, 1y, 2y)"),
):
    # Validate inputs
    symbol = symbol.upper()
    if symbol not in VALID_SYMBOLS:
        raise HTTPException(status_code=400, detail=f"Invalid symbol. Must be one of: {', '.join(VALID_SYMBOLS)}")
    if timeframe not in VALID_TIMEFRAMES:
        raise HTTPException(status_code=400, detail=f"Invalid timeframe. Must be one of: {', '.join(VALID_TIMEFRAMES)}")
    df = get_ohlc(symbol, timeframe)
    current = float(df["Close"].iloc[-1])
    heatmap, prices = calc_heatmap(df)
    long_zone, short_zone = find_zones(heatmap, prices, current)
    
    return LiquidationResponse(
        symbol=symbol.upper(), current_price=round(current, 2),
        long_zone=long_zone, short_zone=short_zone,
        heatmap=[[round(float(v), 2) for v in row] for row in heatmap],
        price_levels=[round(float(p), 2) for p in prices],
        timestamps=[idx.strftime("%Y-%m-%d %H:%M") for idx in df.index],
        ohlc_data=[{"date": idx.strftime("%Y-%m-%d %H:%M"), "open": round(float(r["Open"]), 2),
                    "high": round(float(r["High"]), 2), "low": round(float(r["Low"]), 2),
                    "close": round(float(r["Close"]), 2)} for idx, r in df.iterrows()],
        interval=timeframe, n_bars=len(df), last_updated=datetime.now(timezone.utc).isoformat(),
    )
