"""Liquidation Heatmap - CoinGlass-style visualization with smart granularity."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_db, COINS
from constants import HEATMAP_PRICE_BUCKETS, HEATMAP_PRICE_BAND_LOW, HEATMAP_PRICE_BAND_HIGH

router = APIRouter()

# Target ~300 bars for ALL timeframes
# Strategy: Fetch enough data and aggregate to get ~300 bars
# api_granularity: "5m" (1 day only), "1h" (up to 31 days), "daily" (years)
# For each timeframe, we calculate what we need to fetch to get ~300 bars
TIMEFRAMES = {
    # 1D: Use 5m data, 24h = 288 bars (close to 300) 
    "1d": ("5m", 1, 288, 1),
    
    # 2D: Since we can't get 5m for 2 days, use 1h and fetch 13 days = 312 bars
    # The "2D" label becomes more of a "short-term hourly" view
    "2d": ("1h", 1, 300, 13),
    
    # 3D: Same as 2D - fetch 13 days hourly = 312 bars  
    "3d": ("1h", 1, 300, 13),
    
    # 7D: Fetch 13 days hourly = 312 bars, trim to 300
    "7d": ("1h", 1, 300, 13),
    
    # 1M: Fetch 31 days hourly = 744 bars, aggregate 2x (2-hour candles) = 372, trim to 300
    "1m": ("1h", 2, 300, 31),
    
    # 3M: Fetch 300 days daily = 300 bars (actual coverage is ~10 months)
    "3m": ("daily", 1, 300, 300),
    
    # 6M: Fetch 300 days daily = 300 bars 
    "6m": ("daily", 1, 300, 300),
    
    # 1Y: Fetch 365 days daily = 365 bars (close to 300)
    "1y": ("daily", 1, 365, 365),
    
    # 2Y: Fetch 600 days daily, aggregate 2x = 300 bars
    "2y": ("daily", 2, 300, 600),
}

LEVERAGE = [
    (2, 0.05), (3, 0.08), (5, 0.15), (10, 0.25), (15, 0.20),
    (20, 0.25), (25, 0.30), (50, 0.35), (75, 0.20), (100, 0.25), (125, 0.15)
]

VALID_SYMBOLS = {"BTC", "ETH", "SOL", "XRP"}
VALID_TIMEFRAMES = set(TIMEFRAMES.keys())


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
    """Aggregate candles: 2×daily→2-day candles, etc."""
    if factor <= 1 or df.empty:
        return df
    
    n = len(df)
    # Trim to multiple of factor
    trim = n - (n % factor)
    df = df.iloc[:trim].copy()
    
    # Group by bucket
    df["bucket"] = np.arange(len(df)) // factor
    
    agg = df.groupby("bucket", as_index=False).agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "ts": "last"
    })
    return agg


def get_ohlc(symbol: str, timeframe: str) -> pd.DataFrame:
    """Get OHLC data with smart granularity for ~300 bars."""
    cfg = TIMEFRAMES.get(timeframe)
    if not cfg:
        raise HTTPException(status_code=400, detail=f"Invalid timeframe: {timeframe}")
    
    api_gran, agg_factor, target_bars, fetch_days = cfg
    coin_id = COINS.get(symbol.upper(), symbol.lower())
    
    # Use the specialized liquidation OHLC fetch method
    db = get_db()
    df = db.fetch_liquidation_ohlc(coin_id, api_gran, fetch_days)
    
    if df.empty:
        raise HTTPException(status_code=500, detail=f"No data for {symbol}")
    
    # Aggregate if needed (e.g., 2-day candles for 2Y timeframe)
    if agg_factor > 1:
        df = aggregate_candles(df, agg_factor)
    
    # Take last N bars
    df = df.tail(target_bars).reset_index(drop=True)
    
    # Create proper timestamps
    if api_gran == "5m":
        freq = f"{5 * agg_factor}min"
    elif api_gran == "1h":
        freq = f"{agg_factor}h"
    else:  # daily
        freq = f"{agg_factor}D"
    
    df["timestamp"] = pd.date_range(
        end=datetime.now(timezone.utc),
        periods=len(df),
        freq=freq
    )
    df.set_index("timestamp", inplace=True)
    
    return df


def calc_heatmap(df: pd.DataFrame, buckets: int = HEATMAP_PRICE_BUCKETS) -> tuple:
    """
    CoinGlass Model 2 style: Cumulative liquidation density heatmap.
    - Liquidation levels persist forward until price triggers them
    - Creates full-coverage grid with horizontal bands at key leverage levels
    - Accumulates density over time for positions that remain open
    """
    from scipy.ndimage import gaussian_filter1d
    
    price_min = df["Low"].min() * HEATMAP_PRICE_BAND_LOW
    price_max = df["High"].max() * HEATMAP_PRICE_BAND_HIGH
    price_levels = np.linspace(price_min, price_max, buckets)
    price_range = price_max - price_min
    
    # Initialize cumulative liquidation grid
    # Each cell tracks: liquidation density at (price_level, time)
    heatmap = np.zeros((buckets, len(df)))
    
    # Track active liquidation levels (positions that haven't been liquidated)
    # Structure: {bucket_idx: cumulative_intensity}
    active_long_liqs = np.zeros(buckets)  # Long liquidations (below price)
    active_short_liqs = np.zeros(buckets)  # Short liquidations (above price)
    
    # Spread for each liquidation level (creates thicker bands)
    spread_sigma = max(1, buckets // 100)  # Tight spread for crisp bands
    
    for bar_idx, (_, row) in enumerate(df.iterrows()):
        entry = (row["Open"] + row["Close"]) / 2
        bar_high = row["High"]
        bar_low = row["Low"]
        
        # Remove liquidated positions: 
        # - Long liquidations triggered when price drops to that level
        # - Short liquidations triggered when price rises to that level
        for bucket_idx in range(buckets):
            level_price = price_levels[bucket_idx]
            # Long liquidation triggered (price went below level)
            if bar_low <= level_price:
                active_long_liqs[bucket_idx] *= 0.3  # Reduce but don't fully clear
            # Short liquidation triggered (price went above level)
            if bar_high >= level_price:
                active_short_liqs[bucket_idx] *= 0.3
        
        # Add new liquidation levels from positions opened at this candle
        for lev, weight in LEVERAGE:
            # Intensity based on leverage and weight (higher lev = more positions)
            intensity = weight * np.sqrt(lev) * 3
            
            # Long liquidation price (below entry)
            long_liq = entry * (1 - 1/lev)
            if price_min <= long_liq <= price_max:
                bucket_idx = int((long_liq - price_min) / price_range * (buckets - 1))
                bucket_idx = max(0, min(buckets - 1, bucket_idx))
                active_long_liqs[bucket_idx] += intensity
            
            # Short liquidation price (above entry)
            short_liq = entry * (1 + 1/lev)
            if price_min <= short_liq <= price_max:
                bucket_idx = int((short_liq - price_min) / price_range * (buckets - 1))
                bucket_idx = max(0, min(buckets - 1, bucket_idx))
                active_short_liqs[bucket_idx] += intensity
        
        # Apply 1D Gaussian blur to spread liquidation levels vertically
        # This creates the band effect while keeping time columns distinct
        smoothed_longs = gaussian_filter1d(active_long_liqs, sigma=spread_sigma)
        smoothed_shorts = gaussian_filter1d(active_short_liqs, sigma=spread_sigma)
        
        # Combine into heatmap column
        heatmap[:, bar_idx] = smoothed_longs + smoothed_shorts
    
    # Apply slight horizontal smoothing for continuity (minimal blur)
    heatmap = gaussian_filter1d(heatmap, sigma=0.5, axis=1)
    
    # Apply power transform to enhance contrast (bring out high values)
    heatmap = np.power(heatmap, 0.7)
    
    # Normalize to 0-100
    if heatmap.max() > 0:
        heatmap = heatmap / heatmap.max() * 100
    
    return heatmap, price_levels


def find_zones(heatmap: np.ndarray, prices: np.ndarray, current: float) -> tuple:
    """Find strongest liquidation zones above/below current price."""
    intensity = heatmap.sum(axis=1)
    current_idx = np.searchsorted(prices, current)
    
    long_zone = None
    if current_idx > 0:
        below = intensity[:current_idx]
        if below.max() > 0:
            idx = below.argmax()
            long_zone = LiquidationZone(
                price=round(float(prices[idx]), 2),
                intensity=round(float(below[idx]), 2)
            )
    
    short_zone = None
    if current_idx < len(prices):
        above = intensity[current_idx:]
        if len(above) > 0 and above.max() > 0:
            above_idx = above.argmax()  # Local index within 'above' slice
            global_idx = above_idx + current_idx  # Global index in prices array
            short_zone = LiquidationZone(
                price=round(float(prices[global_idx]), 2),
                intensity=round(float(above[above_idx]), 2)  # Use local index for above
            )
    
    return long_zone, short_zone


@router.get("/data", response_model=LiquidationResponse)
async def get_liquidation_data(
    symbol: str = Query(default="BTC", description="Trading symbol (BTC, ETH, SOL, XRP)"),
    timeframe: str = Query(default="7d", description="Timeframe (1d, 2d, 3d, 7d, 1m, 3m, 6m, 1y, 2y)"),
):
    """Get liquidation heatmap data - fetches fresh data on each request."""
    # Validate inputs
    symbol = symbol.upper()
    if symbol not in VALID_SYMBOLS:
        raise HTTPException(status_code=400, detail=f"Invalid symbol. Use: {', '.join(VALID_SYMBOLS)}")
    if timeframe not in VALID_TIMEFRAMES:
        raise HTTPException(status_code=400, detail=f"Invalid timeframe. Use: {', '.join(VALID_TIMEFRAMES)}")
    
    # Get OHLC data
    df = get_ohlc(symbol, timeframe)
    current = float(df["Close"].iloc[-1])
    
    # Calculate heatmap
    heatmap, prices = calc_heatmap(df)
    long_zone, short_zone = find_zones(heatmap, prices, current)
    
    # Format response
    return LiquidationResponse(
        symbol=symbol,
        current_price=round(current, 2),
        long_zone=long_zone,
        short_zone=short_zone,
        heatmap=[[round(float(v), 2) for v in row] for row in heatmap],
        price_levels=[round(float(p), 2) for p in prices],
        timestamps=[idx.strftime("%Y-%m-%d %H:%M") for idx in df.index],
        ohlc_data=[
            {
                "date": idx.strftime("%Y-%m-%d %H:%M"),
                "open": round(float(r["Open"]), 2),
                "high": round(float(r["High"]), 2),
                "low": round(float(r["Low"]), 2),
                "close": round(float(r["Close"]), 2)
            }
            for idx, r in df.iterrows()
        ],
        interval=timeframe,
        n_bars=len(df),
        last_updated=datetime.now(timezone.utc).isoformat(),
    )
