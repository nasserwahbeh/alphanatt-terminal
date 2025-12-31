"""VWAP Momentum - Combined MVRV Z-Score across top coins."""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_db
from constants import DAYS_ONE_YEAR, CHART_MAX_POINTS, VWAP_DEFAULT_PERIOD, VWAP_DEFAULT_COINS, CACHE_TTL_SECONDS
from logging_config import get_logger

log = get_logger("vwap_momentum")

router = APIRouter()

# Cache
_cache: Dict[str, dict] = {}
_cache_ttl = CACHE_TTL_SECONDS


class ZScoreDataPoint(BaseModel):
    date: str
    z_score: float
    price: Optional[float] = None

class VWAPMomentumResponse(BaseModel):
    data: List[ZScoreDataPoint]
    current_z_score: float
    current_zone: str
    zone_color: str
    assets_analyzed: int
    vwap_period: int
    last_updated: str


def get_zone(z: float) -> tuple:
    if z <= -2: return "EXTREME UNDERVALUE", "#22c55e"
    if z <= -1: return "UNDERVALUE", "#4ade80"
    if z <= 1: return "FAIR VALUE", "#eab308"
    if z <= 2: return "OVERVALUE", "#f97316"
    return "EXTREME OVERVALUE", "#ef4444"


def calc_vwap(prices: pd.Series, volumes: pd.Series, period: int = 155) -> pd.Series:
    """VWAP = Σ(P×V) / Σ(V)"""
    pv = prices * volumes
    return pv.rolling(period).sum() / volumes.rolling(period).sum()


def calc_zscore(prices: pd.Series, volumes: pd.Series, period: int = 155) -> pd.Series:
    """VWAP MVRV Z-Score."""
    vwap = calc_vwap(prices, volumes, period)
    diff = prices - vwap
    return diff / diff.expanding().std()


def weighted_zscore(coin_zscores: Dict[str, pd.Series], caps: Dict[str, float]) -> pd.Series:
    """Market-cap weighted average Z-Score."""
    total_cap = sum(caps.values())
    if total_cap == 0:
        return pd.Series(dtype=float)
    
    weights = {c: cap / total_cap for c, cap in caps.items()}
    combined = None
    
    for coin, z in coin_zscores.items():
        weighted = z * weights.get(coin, 0)
        combined = weighted if combined is None else combined.add(weighted, fill_value=0)
    
    return combined.dropna() if combined is not None else pd.Series(dtype=float)


@router.get("/data", response_model=VWAPMomentumResponse)
async def get_vwap_data(
    n_coins: int = Query(default=VWAP_DEFAULT_COINS, ge=10, le=100, description="Number of top coins to analyze"),
    vwap_period: int = Query(default=VWAP_DEFAULT_PERIOD, ge=7, le=365, description="VWAP lookback period in days"),
    days: int = Query(default=DAYS_ONE_YEAR, ge=30, le=730, description="Days of historical data"),
):
    cache_key = f"{n_coins}_{vwap_period}_{days}"
    now = datetime.now(timezone.utc).timestamp()
    
    if cache_key in _cache and now - _cache[cache_key]["ts"] < _cache_ttl:
        return _cache[cache_key]["data"]
    
    db = get_db()
    
    # Get top coins
    top = db.get_top_coins(n_coins)
    stablecoins = {"usdt", "usdc", "busd", "dai", "tusd", "usdp", "usdd", "frax", "fdusd"}
    coins = [(c["id"], c.get("market_cap", 0)) for c in top if c.get("symbol", "").lower() not in stablecoins][:n_coins]
    
    # Fetch data and calculate Z-scores
    zscores, caps = {}, {}
    btc_prices = None
    
    for coin_id, cap in coins:
        try:
            df = db.get_ohlc(coin_id, "daily", days + vwap_period)
            if len(df) < vwap_period:
                continue
            
            # Use price as volume proxy if no volume data
            vol = df["volume"] if df["volume"].sum() > 0 else df["close"]
            z = calc_zscore(df["close"], vol, vwap_period)
            zscores[coin_id] = z
            caps[coin_id] = cap
            
            if coin_id == "bitcoin":
                btc_prices = df["close"]
        except Exception as e:
            log.debug(f"Skipping {coin_id}: {e}")
            continue
    
    if not zscores:
        return VWAPMomentumResponse(
            data=[], current_z_score=0, current_zone="N/A", zone_color="#666",
            assets_analyzed=0, vwap_period=vwap_period, last_updated=datetime.now(timezone.utc).isoformat()
        )
    
    combined = weighted_zscore(zscores, caps).tail(days).clip(-4, 4)
    current_z = float(combined.iloc[-1])
    zone, color = get_zone(current_z)
    
    # Subsample
    step = max(1, len(combined) // CHART_MAX_POINTS)
    data = []
    for idx, z in combined.iloc[::step].items():
        price = float(btc_prices.loc[idx]) if btc_prices is not None and idx in btc_prices.index else None
        data.append(ZScoreDataPoint(date=idx.strftime("%Y-%m-%d"), z_score=round(float(z), 3), price=round(price, 2) if price else None))
    
    response = VWAPMomentumResponse(
        data=data, current_z_score=round(current_z, 2), current_zone=zone, zone_color=color,
        assets_analyzed=len(zscores), vwap_period=vwap_period, last_updated=datetime.now(timezone.utc).isoformat()
    )
    
    _cache[cache_key] = {"data": response, "ts": now}
    return response


@router.get("/current")
async def get_current():
    res = await get_vwap_data()
    return {"z_score": res.current_z_score, "zone": res.current_zone, "color": res.zone_color}
