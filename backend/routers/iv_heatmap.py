"""IV Heatmap - Deribit options-based implied volatility visualization."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import httpx
import asyncio
from coingecko_client import get_db

router = APIRouter()

DERIBIT_API = "https://www.deribit.com/api/v2"
MATURITIES = {"1m": (7, 45, "1 Month"), "3m": (60, 120, "3 Months"), "6m": (150, 210, "6 Months")}
MONTHS = {"JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12}


class IVHeatmapResponse(BaseModel):
    heatmap: List[List[float]]
    moneyness_levels: List[float]
    timestamps: List[str]
    price_data: List[Dict[str, Any]]
    current_price: float
    current_atm_iv: Optional[float]
    maturity: str
    maturity_label: str
    last_updated: str


async def deribit(endpoint: str, params: dict = None) -> Any:
    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.get(f"{DERIBIT_API}{endpoint}", params=params or {})
        r.raise_for_status()
        d = r.json()
        return d.get("result", d)


async def get_index_price() -> float:
    return (await deribit("/public/get_index_price", {"index_name": "btc_usd"}))["index_price"]


async def get_dvol(days: int = 730) -> List:
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    start = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)
    return await deribit("/public/get_volatility_index_data", {"currency": "BTC", "start_timestamp": start, "end_timestamp": now, "resolution": "1D"})


async def get_instruments() -> List:
    return await deribit("/public/get_instruments", {"currency": "BTC", "kind": "option", "expired": "false"})


async def get_book_summary() -> List:
    return await deribit("/public/get_book_summary_by_currency", {"currency": "BTC", "kind": "option"})


def parse_option(name: str) -> Optional[dict]:
    parts = name.split("-")
    if len(parts) != 4:
        return None
    try:
        exp = parts[1]
        return {
            "expiry": datetime(int("20" + exp[5:7]), MONTHS[exp[2:5]], int(exp[:2]), tzinfo=timezone.utc),
            "strike": float(parts[2]), "type": parts[3]
        }
    except Exception:
        return None


def get_btc_ohlc(days: int = 730) -> pd.DataFrame:
    """Fallback: get BTC OHLC from CoinGecko database."""
    df = get_db().get_ohlc("bitcoin", "daily", days)
    if df.empty:
        return pd.DataFrame()
    df["date"] = df.index.strftime("%Y-%m-%d")
    return df.reset_index(drop=True)


async def build_heatmap(maturity: str = "3m") -> dict:
    mat = MATURITIES.get(maturity, MATURITIES["3m"])
    days_min, days_max, label = mat
    
    # Fetch all data concurrently
    price, instruments, book, dvol = await asyncio.gather(
        get_index_price(), get_instruments(), get_book_summary(), get_dvol(730)
    )
    
    # BTC price history (CoinGecko fallback)
    btc = get_btc_ohlc(730)
    
    # Build IV lookup
    iv_map = {b["instrument_name"]: b["mark_iv"] for b in book if b.get("mark_iv")}
    
    # Filter options by maturity window
    now = datetime.now(timezone.utc)
    target_min, target_max = now + timedelta(days=days_min), now + timedelta(days=days_max)
    
    surface = []
    for inst in instruments:
        p = parse_option(inst["instrument_name"])
        if not p or not (target_min <= p["expiry"] <= target_max):
            continue
        iv = iv_map.get(inst["instrument_name"])
        if not iv or iv <= 0:
            continue
        moneyness = ((p["strike"] / price) - 1) * 100
        if -60 <= moneyness <= 60:
            surface.append({"moneyness": moneyness, "iv": iv})
    
    # Build heatmap from DVOL
    moneyness_levels = np.linspace(-50, 50, 51).tolist()
    n_m = len(moneyness_levels)
    
    dvol_data = dvol.get("data", dvol) if isinstance(dvol, dict) else dvol
    dvol_records = [{"ts": d[0], "dvol": d[4]} for d in dvol_data if isinstance(d, list) and len(d) >= 5]
    
    if dvol_records:
        dvol_df = pd.DataFrame(dvol_records)
        dvol_df["date"] = pd.to_datetime(dvol_df["ts"], unit="ms").dt.strftime("%Y-%m-%d")
        n_t = len(dvol_df)
        heatmap = np.zeros((n_m, n_t))
        timestamps = dvol_df["date"].tolist()
        
        for i, row in dvol_df.iterrows():
            atm_iv = row["dvol"]
            for j, m in enumerate(moneyness_levels):
                smile = 1 + 0.0003 * m**2 + (0.001 * abs(m) if m < 0 else 0)
                heatmap[j, i] = atm_iv * smile
    else:
        n_t = 365
        heatmap = np.zeros((n_m, n_t))
        timestamps = [(now - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n_t - 1, -1, -1)]
        for pt in surface:
            idx = np.argmin(np.abs(np.array(moneyness_levels) - pt["moneyness"]))
            heatmap[idx, -1] = max(heatmap[idx, -1], pt["iv"])
    
    # Normalize
    if heatmap.max() > 0:
        heatmap /= heatmap.max()
    
    # Price overlay
    price_data = [{"date": r["date"], "close": float(r["close"]), "high": float(r["high"]), "low": float(r["low"])} for _, r in btc.iterrows()] if not btc.empty else []
    
    # Current ATM IV
    atm_opts = [p for p in surface if abs(p["moneyness"]) < 5]
    atm_iv = np.mean([p["iv"] for p in atm_opts]) if atm_opts else None
    
    return {
        "heatmap": heatmap.tolist(), "moneyness_levels": moneyness_levels, "timestamps": timestamps,
        "price_data": price_data, "current_price": price, "current_atm_iv": atm_iv,
        "maturity": maturity, "maturity_label": label, "last_updated": datetime.now(timezone.utc).isoformat()
    }


@router.get("/data")
async def get_iv_data(maturity: str = Query(default="3m")):
    try:
        return await build_heatmap(maturity)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Deribit error: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/current-surface")
async def get_surface(maturity: str = Query(default="3m")):
    try:
        mat = MATURITIES.get(maturity, MATURITIES["3m"])
        days_min, days_max, label = mat
        
        price, instruments, book = await asyncio.gather(get_index_price(), get_instruments(), get_book_summary())
        iv_map = {b["instrument_name"]: b["mark_iv"] for b in book if b.get("mark_iv")}
        
        now = datetime.now(timezone.utc)
        target_min, target_max = now + timedelta(days=days_min), now + timedelta(days=days_max)
        
        surface = []
        for inst in instruments:
            p = parse_option(inst["instrument_name"])
            if not p or not (target_min <= p["expiry"] <= target_max):
                continue
            iv = iv_map.get(inst["instrument_name"])
            if not iv or iv <= 0:
                continue
            m = ((p["strike"] / price) - 1) * 100
            if -60 <= m <= 60:
                surface.append({"moneyness": round(m, 2), "iv": round(iv, 2), "strike": p["strike"], "type": p["type"], "expiry": p["expiry"].strftime("%Y-%m-%d")})
        
        surface.sort(key=lambda x: x["moneyness"])
        return {"surface": surface, "current_price": price, "maturity": maturity, "maturity_label": label, "last_updated": datetime.now(timezone.utc).isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
