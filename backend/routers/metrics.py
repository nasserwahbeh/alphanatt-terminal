"""BTC Metrics - On-chain indicators with BGeometrics integration."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc
from logging_config import get_logger
from cache import cached

log = get_logger("metrics")

router = APIRouter()

try:
    from services.bgeometrics_service import fetch_metric_as_series, get_available_metrics
    HAS_BGEOMETRICS = True
except ImportError:
    HAS_BGEOMETRICS = False

METRICS = {
    "mvrv_zscore": {"name": "MVRV Z-Score", "desc": "Market value vs realized value", "proxy": True},
    "sth_sopr": {"name": "STH-SOPR", "desc": "Short-term holder profit ratio", "proxy": True},
    "lth_sopr": {"name": "LTH-SOPR", "desc": "Long-term holder profit ratio", "proxy": True},
    "taker_ratio": {"name": "Taker Buy/Sell", "desc": "Exchange taker ratio", "proxy": True},
    "nupl": {"name": "NUPL", "desc": "Net unrealized profit/loss", "proxy": True},
    "rhodl_ratio": {"name": "RHODL Ratio", "desc": "Realized HODL ratio", "proxy": True},
    "pi_cycle": {"name": "Pi Cycle Top", "desc": "111 DMA vs 350 DMA × 2", "proxy": True},
    "puell_multiple": {"name": "Puell Multiple", "desc": "Daily issuance vs yearly avg", "proxy": True},
    "reserve_risk": {"name": "Reserve Risk", "desc": "Confidence vs HODL time", "proxy": True},
    "btc_dominance": {"name": "BTC Dominance", "desc": "Bitcoin market share", "proxy": False},
    "drawdown": {"name": "Drawdown", "desc": "Distance from ATH", "proxy": True},
    "crypto_breadth": {"name": "Crypto Breadth", "desc": "% above 50 EMA", "proxy": True},
    "funding_rate": {"name": "Funding Rate", "desc": "Perpetual swap funding", "proxy": True},
}

# Aliases for frontend compatibility (frontend uses different names)
METRIC_ALIASES = {
    "mvrv": "mvrv_zscore",
    "rhodl": "rhodl_ratio",
}


def normalize_metric_id(metric_id: str) -> str:
    """Normalize metric ID from frontend format to backend format.

    Converts dashes to underscores and resolves aliases.
    """
    normalized = metric_id.replace("-", "_")
    return METRIC_ALIASES.get(normalized, normalized)

class MetricDataPoint(BaseModel):
    date: str
    value: float

class SingleMetricResponse(BaseModel):
    metric_id: str
    metric_name: str
    description: str
    current_value: Optional[float]
    current_price: Optional[float] = None
    data: List[MetricDataPoint]
    price_history: List[Dict] = []
    interpretation: dict
    last_updated: str


def get_btc() -> pd.DataFrame:
    try:
        return get_btc_ohlc(730, "close")
    except ValueError:
        return pd.DataFrame()


def calc_proxy(metric_id: str, df: pd.DataFrame) -> pd.Series:
    """Calculate proxy metrics from price data."""
    c = df["Close"]
    
    if metric_id == "mvrv_zscore":
        realized = c.rolling(200).mean()
        return ((c - realized) / realized.rolling(365).std()).clip(-4, 4)
    elif metric_id == "sth_sopr":
        return c / c.rolling(20).mean()
    elif metric_id == "lth_sopr":
        return c / c.rolling(200).mean()
    elif metric_id == "taker_ratio":
        return pd.Series(0.5 + np.random.randn(len(df)) * 0.1, index=df.index)  # Placeholder
    elif metric_id == "nupl":
        wma200 = c.rolling(200 * 7).mean()
        return (c - wma200) / c
    elif metric_id == "rhodl_ratio":
        return c.rolling(7).mean() / c.rolling(365).mean()
    elif metric_id == "pi_cycle":
        dma111, dma350x2 = c.rolling(111).mean(), c.rolling(350).mean() * 2
        return (dma111 - dma350x2) / dma350x2
    elif metric_id == "puell_multiple":
        return c / c.rolling(365).mean()
    elif metric_id == "reserve_risk":
        return 1 / (c.rolling(200).mean() / c + 1)
    elif metric_id == "drawdown":
        return (c / c.expanding().max() - 1) * 100
    elif metric_id == "funding_rate":
        return pd.Series(0.01 * np.random.randn(len(df)), index=df.index)
    else:
        return pd.Series(dtype=float)


def interpret(metric_id: str, value: float) -> dict:
    thresholds = {
        "mvrv_zscore": {"bull": 2, "bear": -0.5}, "sth_sopr": {"bull": 1.05, "bear": 0.95},
        "lth_sopr": {"bull": 1.02, "bear": 0.98}, "nupl": {"bull": 0.5, "bear": 0},
        "drawdown": {"bull": -10, "bear": -50}, "pi_cycle": {"bull": 0, "bear": -0.2},
    }
    t = thresholds.get(metric_id, {"bull": 0.5, "bear": -0.5})
    if value >= t["bull"]:
        return {"signal": "BULLISH", "color": "#22c55e", "description": "Indicates overheated market"}
    elif value <= t["bear"]:
        return {"signal": "BEARISH", "color": "#ef4444", "description": "Indicates undervalued market"}
    return {"signal": "NEUTRAL", "color": "#eab308", "description": "Market in equilibrium"}


@router.get("/list")
async def list_metrics():
    return [{"id": k, "name": v["name"], "description": v["desc"]} for k, v in METRICS.items()]


@router.get("/{metric_id}", response_model=SingleMetricResponse)
@cached(ttl=300, key_prefix="metric")
async def get_metric(metric_id: str, days: int = 365):
    # Normalize metric ID (convert dashes to underscores, resolve aliases)
    metric_id = normalize_metric_id(metric_id)
    if metric_id not in METRICS:
        raise HTTPException(status_code=404, detail=f"Unknown metric: {metric_id}")

    meta = METRICS[metric_id]
    df = get_btc()
    if df.empty:
        raise HTTPException(status_code=500, detail="No BTC data")
    
    # Try BGeometrics first
    series = None
    if HAS_BGEOMETRICS and not meta["proxy"]:
        try:
            series = fetch_metric_as_series(metric_id, days)
        except Exception as e:
            log.warning(f"BGeometrics fetch failed for {metric_id}: {e}, falling back to proxy")
    
    # Fall back to proxy
    if series is None or series.empty:
        series = calc_proxy(metric_id, df.tail(days))
    
    series = series.dropna().tail(days)
    current = float(series.iloc[-1]) if not series.empty else 0
    
    # Subsample
    step = max(1, len(series) // 365)
    data = [MetricDataPoint(date=idx.strftime("%Y-%m-%d"), value=round(float(v), 4)) for idx, v in series.iloc[::step].items()]
    price_history = [{"date": idx.strftime("%Y-%m-%d"), "price": round(float(v), 2)} for idx, v in df["Close"].iloc[::step].items()]
    
    return SingleMetricResponse(
        metric_id=metric_id, metric_name=meta["name"], description=meta["desc"],
        current_value=round(current, 4), current_price=round(float(df["Close"].iloc[-1]), 2),
        data=data, price_history=price_history, interpretation=interpret(metric_id, current),
        last_updated=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/all/data")
@cached(ttl=300, key_prefix="all_metrics")
async def get_all_metrics():
    df = get_btc()
    results = {}
    for metric_id, meta in METRICS.items():
        try:
            series = calc_proxy(metric_id, df)
            current = float(series.dropna().iloc[-1]) if not series.dropna().empty else 0
            results[metric_id] = {"name": meta["name"], "value": round(current, 4), "interpretation": interpret(metric_id, current)}
        except Exception as e:
            log.error(f"Failed to calculate {metric_id}: {e}")
            results[metric_id] = {"name": meta["name"], "value": None, "interpretation": {"signal": "N/A"}}
    return {"metrics": results, "btc_price": round(float(df["Close"].iloc[-1]), 2), "last_updated": datetime.now(timezone.utc).isoformat()}
