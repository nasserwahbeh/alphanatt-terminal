"""
BTC Metrics API Router
======================
On-chain proxy indicators.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np
import yfinance as yf

router = APIRouter()


class MetricsResponse(BaseModel):
    """BTC metrics response."""
    sth_sopr: List[dict]
    taker_ratio: List[dict]
    funding_rate: List[dict]
    liquidation_risk: List[dict]
    miner_outflows: List[dict]
    nupl: List[dict]
    current_values: dict
    last_updated: str


def get_market_data() -> pd.DataFrame:
    """Fetch BTC market data."""
    try:
        df = yf.download("BTC-USD", period="3y", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data: {str(e)}")


def calc_sth_sopr_proxy(df: pd.DataFrame) -> pd.Series:
    """STH-SOPR proxy: Price / 20-Day SMA."""
    return df['Close'] / df['Close'].rolling(20).mean()


def calc_taker_ratio_proxy(df: pd.DataFrame) -> pd.Series:
    """Taker Buy/Sell ratio proxy: (Close - Low) / (High - Low)."""
    ratio = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
    return ratio.rolling(14).mean()


def calc_funding_rate_proxy(df: pd.DataFrame) -> pd.Series:
    """Funding rate proxy: (Price - EMA10) / EMA10."""
    ema10 = df['Close'].ewm(span=10).mean()
    return (df['Close'] - ema10) / ema10 * 100


def calc_liquidation_risk_proxy(df: pd.DataFrame) -> pd.Series:
    """Liquidation risk proxy: Volatility * Volume."""
    volatility = df['Close'].pct_change().rolling(14).std()
    volume_norm = df['Volume'] / df['Volume'].rolling(30).mean()
    return (volatility * volume_norm).rolling(7).mean()


def calc_miner_outflows_proxy(df: pd.DataFrame) -> pd.Series:
    """Miner outflows proxy: Downside volume."""
    down_volume = df['Volume'].where(df['Close'] < df['Open'], 0)
    return down_volume.rolling(14).mean()


def calc_nupl_proxy(df: pd.DataFrame) -> pd.Series:
    """NUPL proxy: (Price - 200WMA) / 200WMA."""
    wma_200 = df['Close'].rolling(200 * 7 // 5).mean()  # Approx 200 weeks
    return (df['Close'] - wma_200) / wma_200


def series_to_chart_data(series: pd.Series, limit: int = 365) -> List[dict]:
    """Convert series to chart-friendly format."""
    data = series.tail(limit).dropna()
    return [
        {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 4)}
        for idx, val in data.items()
    ]


@router.get("/data", response_model=MetricsResponse)
async def get_metrics_data():
    """Get all BTC metrics data."""
    
    df = get_market_data()
    
    # Calculate all indicators
    sth_sopr = calc_sth_sopr_proxy(df)
    taker_ratio = calc_taker_ratio_proxy(df)
    funding_rate = calc_funding_rate_proxy(df)
    liquidation_risk = calc_liquidation_risk_proxy(df)
    miner_outflows = calc_miner_outflows_proxy(df)
    nupl = calc_nupl_proxy(df)
    
    # Current values
    current_values = {
        "sth_sopr": round(float(sth_sopr.iloc[-1]), 3) if pd.notna(sth_sopr.iloc[-1]) else None,
        "taker_ratio": round(float(taker_ratio.iloc[-1]), 3) if pd.notna(taker_ratio.iloc[-1]) else None,
        "funding_rate": round(float(funding_rate.iloc[-1]), 3) if pd.notna(funding_rate.iloc[-1]) else None,
        "nupl": round(float(nupl.iloc[-1]), 3) if pd.notna(nupl.iloc[-1]) else None,
        "price": round(float(df['Close'].iloc[-1]), 2),
    }
    
    return MetricsResponse(
        sth_sopr=series_to_chart_data(sth_sopr, 365),
        taker_ratio=series_to_chart_data(taker_ratio, 365),
        funding_rate=series_to_chart_data(funding_rate, 180),
        liquidation_risk=series_to_chart_data(liquidation_risk, 180),
        miner_outflows=series_to_chart_data(miner_outflows, 365),
        nupl=series_to_chart_data(nupl, 365),
        current_values=current_values,
        last_updated=datetime.utcnow().isoformat(),
    )


@router.get("/indicator/{indicator}")
async def get_single_indicator(indicator: str):
    """Get data for a single indicator."""
    
    valid_indicators = ["sth_sopr", "taker_ratio", "funding_rate", "liquidation_risk", "miner_outflows", "nupl"]
    if indicator not in valid_indicators:
        raise HTTPException(status_code=400, detail=f"Invalid indicator. Use: {valid_indicators}")
    
    df = get_market_data()
    
    calc_funcs = {
        "sth_sopr": calc_sth_sopr_proxy,
        "taker_ratio": calc_taker_ratio_proxy,
        "funding_rate": calc_funding_rate_proxy,
        "liquidation_risk": calc_liquidation_risk_proxy,
        "miner_outflows": calc_miner_outflows_proxy,
        "nupl": calc_nupl_proxy,
    }
    
    series = calc_funcs[indicator](df)
    
    return {
        "indicator": indicator,
        "current_value": round(float(series.iloc[-1]), 4) if pd.notna(series.iloc[-1]) else None,
        "data": series_to_chart_data(series, 365),
    }
