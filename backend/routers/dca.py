"""
DCA Engine API Router
=====================
Bitcoin DCA with ML-optimized periods.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np

# Use CoinGecko for price data
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from services.coingecko_service import get_btc_price_history

router = APIRouter()


class DCASignal(BaseModel):
    """Current DCA signal."""
    zscore: float
    label: str  # "UNDERVALUED", "FAIR VALUE", "OVERVALUED"
    signal_type: str  # "BUY", "SELL", "NONE"
    color: str


class DCAResponse(BaseModel):
    """DCA engine response."""
    current_price: float
    confirmed_date: str
    signal: DCASignal
    zscore_history: List[dict]
    last_updated: str


def get_bitcoin_data(days: int = 730) -> pd.DataFrame:
    """Fetch Bitcoin price data from CoinGecko.
    
    Note: CoinGecko Basic plan limits daily data to 2 years (730 days).
    """
    # Cap at 730 days for Basic plan
    days = min(days, 730)
    
    try:
        print(f"DCA: Fetching {days} days of BTC data from CoinGecko...")
        print(f"DCA: COINGECKO_API_KEY present: {bool(os.getenv('COINGECKO_API_KEY'))}")
        
        df = get_btc_price_history(days=days)
        
        if df.empty:
            print("DCA: CoinGecko returned empty DataFrame!")
            raise HTTPException(status_code=500, detail="No BTC data available")
        
        print(f"DCA: Got {len(df)} data points from CoinGecko")
        return df
    except HTTPException:
        raise
    except Exception as e:
        print(f"DCA: Error fetching BTC data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch BTC data: {str(e)}")


def calculate_zscore(df: pd.DataFrame) -> pd.Series:
    """
    Calculate composite Z-score from multiple valuation models.
    Simplified version using moving averages.
    """
    close = df['Close']
    
    # Model 1: Price vs 200-day SMA
    sma_200 = close.rolling(200).mean()
    z1 = (close - sma_200) / close.rolling(200).std()
    
    # Model 2: Price vs 50-day SMA
    sma_50 = close.rolling(50).mean()
    z2 = (close - sma_50) / close.rolling(50).std()
    
    # Model 3: Log price deviation from trend
    log_close = np.log(close)
    log_trend = log_close.rolling(365).mean()
    z3 = (log_close - log_trend) / log_close.rolling(365).std()
    
    # Composite (average of all z-scores)
    zscore = (z1 + z2 + z3) / 3
    
    return zscore.fillna(0)


def get_signal_from_zscore(z: float) -> DCASignal:
    """Convert Z-score to signal."""
    if z <= -1.5:
        return DCASignal(
            zscore=round(z, 2),
            label="UNDERVALUED",
            signal_type="BUY",
            color="#4ecdc4",  # turquoise
        )
    elif z >= 1.5:
        return DCASignal(
            zscore=round(z, 2),
            label="OVERVALUED",
            signal_type="SELL",
            color="#f97316",  # orange
        )
    else:
        return DCASignal(
            zscore=round(z, 2),
            label="FAIR VALUE",
            signal_type="NONE",
            color="#64748b",  # gray
        )


@router.get("/data", response_model=DCAResponse)
async def get_dca_data():
    """Get DCA engine data."""
    
    # Use 730 days (2 years) - CoinGecko Basic plan limit
    df = get_bitcoin_data(730)
    zscore = calculate_zscore(df)
    
    # Current values (use confirmed close - yesterday)
    current_price = float(df['Close'].iloc[-2])
    current_zscore = float(zscore.iloc[-2])
    confirmed_date = df.index[-2].strftime('%Y-%m-%d')
    
    signal = get_signal_from_zscore(current_zscore)
    
    # Z-score history for chart
    max_points = 400
    step = len(zscore) // max_points if len(zscore) > max_points else 1
    
    zscore_history = []
    for i in range(0, len(zscore), step):
        if pd.notna(zscore.iloc[i]):
            zscore_history.append({
                "date": df.index[i].strftime('%Y-%m-%d'),
                "zscore": round(float(zscore.iloc[i]), 3),
                "price": round(float(df['Close'].iloc[i]), 2),
            })
    
    return DCAResponse(
        current_price=round(current_price, 2),
        confirmed_date=confirmed_date,
        signal=signal,
        zscore_history=zscore_history,
        last_updated=datetime.utcnow().isoformat(),
    )


@router.get("/signal")
async def get_current_dca_signal():
    """Get just the current DCA signal."""
    df = get_bitcoin_data(400)
    zscore = calculate_zscore(df)
    
    current_zscore = float(zscore.iloc[-2])
    signal = get_signal_from_zscore(current_zscore)
    
    return {
        "zscore": signal.zscore,
        "label": signal.label,
        "signal_type": signal.signal_type,
        "price": round(float(df['Close'].iloc[-2]), 2),
    }
