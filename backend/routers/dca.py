"""DCA Engine - Bitcoin dollar-cost averaging with Z-score valuation."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc, subsample_dataframe

router = APIRouter()

class DCASignal(BaseModel):
    zscore: float
    label: str  # UNDERVALUED, FAIR VALUE, OVERVALUED
    signal_type: str  # BUY, SELL, NONE
    color: str

class DCAResponse(BaseModel):
    current_price: float
    confirmed_date: str
    signal: DCASignal
    zscore_history: List[dict]
    last_updated: str


def get_btc_data(days: int = 730) -> pd.DataFrame:
    """Fetch BTC daily data from CoinGecko database."""
    try:
        return get_btc_ohlc(days, "close")
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))


def calc_zscore(df: pd.DataFrame) -> pd.Series:
    """Composite Z-score from multiple valuation models."""
    c = df["Close"]
    n = len(c)
    
    # Adjust windows based on available data
    w1 = min(200, n // 2) or 10
    w2 = min(50, n // 4) or 5
    w3 = min(365, n // 2) or 10
    
    # Model 1: Price vs long-term SMA
    sma1 = c.rolling(w1, min_periods=5).mean()
    z1 = (c - sma1) / c.rolling(w1, min_periods=5).std()
    
    # Model 2: Price vs short-term SMA
    sma2 = c.rolling(w2, min_periods=3).mean()
    z2 = (c - sma2) / c.rolling(w2, min_periods=3).std()
    
    # Model 3: Price vs yearly SMA
    sma3 = c.rolling(w3, min_periods=10).mean()
    z3 = (c - sma3) / c.rolling(w3, min_periods=10).std()
    
    return (z1.fillna(0) * 0.4 + z2.fillna(0) * 0.3 + z3.fillna(0) * 0.3).clip(-4, 4)


def get_signal(z: float) -> DCASignal:
    """Generate DCA signal from Z-score."""
    if z <= -1.5:
        return DCASignal(zscore=round(z, 2), label="UNDERVALUED", signal_type="BUY", color="#22c55e")
    if z >= 1.5:
        return DCASignal(zscore=round(z, 2), label="OVERVALUED", signal_type="SELL", color="#ef4444")
    return DCASignal(zscore=round(z, 2), label="FAIR VALUE", signal_type="NONE", color="#eab308")


@router.get("/data", response_model=DCAResponse)
async def get_dca_data():
    df = get_btc_data(730)
    df["zscore"] = calc_zscore(df)
    df = df.dropna()

    if df.empty:
        raise HTTPException(status_code=500, detail="No data available")

    latest = df.iloc[-1]
    signal = get_signal(float(latest["zscore"]))
    
    # Subsample for chart (max 400 points)
    step = max(1, len(df) // 400)
    history = [
        {"date": idx.strftime("%Y-%m-%d"), "zscore": round(float(row["zscore"]), 3), "price": round(float(row["Close"]), 2)}
        for idx, row in df.iloc[::step].iterrows()
    ]
    
    return DCAResponse(
        current_price=round(float(latest["Close"]), 2),
        confirmed_date=df.index[-1].strftime("%Y-%m-%d"),
        signal=signal,
        zscore_history=history,
        last_updated=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/current")
async def get_current_signal():
    df = get_btc_data(730)
    df["zscore"] = calc_zscore(df)
    df = df.dropna()

    if df.empty:
        raise HTTPException(status_code=500, detail="No data available")

    z = float(df["zscore"].iloc[-1])
    return {"zscore": round(z, 2), "signal": get_signal(z).model_dump(), "price": round(float(df["Close"].iloc[-1]), 2)}
