"""
DCA Engine API Router
=====================
Bitcoin DCA with ML-optimized periods.
Uses EMRS CSV data for up-to-date BTC prices.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np
import os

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


def get_bitcoin_data_from_csv() -> pd.DataFrame:
    """Fetch Bitcoin price data from EMRS CSV."""
    try:
        # Load from EMRS backtest CSV
        csv_path = os.path.join(os.path.dirname(__file__), "..", "backtest_results.csv")
        if not os.path.exists(csv_path):
            raise HTTPException(status_code=500, detail="EMRS data file not found")
        
        df = pd.read_csv(csv_path)
        
        # The CSV has: date, equity, btc_equity, allocation
        # We need to get BTC close prices from another source
        # For now, use a simple approach - load from the Google Sheets source
        import requests
        from io import StringIO
        
        sheet_url = "https://docs.google.com/spreadsheets/d/1hMv-Ty0VP6yt4RLPmi-irMm8XkrKI0IKuDPiIhH0-S0/export?format=csv&gid=0"
        response = requests.get(sheet_url, timeout=30)
        response.raise_for_status()
        
        data_df = pd.read_csv(StringIO(response.text))
        data_df['time'] = pd.to_datetime(data_df['time'])
        data_df = data_df.set_index('time')
        
        # Create a DataFrame with just BTC close prices
        btc_df = pd.DataFrame({
            'Close': data_df['BTC_close'],
            'Open': data_df['BTC_open']
        })
        btc_df = btc_df.dropna()
        
        return btc_df
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch BTC data: {str(e)}")


def calculate_zscore(df: pd.DataFrame) -> pd.Series:
    """
    Calculate composite Z-score from multiple valuation models.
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
    
    df = get_bitcoin_data_from_csv()
    zscore = calculate_zscore(df)
    
    # Get the last confirmed row (excluding pending NaN rows)
    valid_mask = df['Close'].notna()
    last_valid_idx = df[valid_mask].index[-1]
    
    current_price = float(df.loc[last_valid_idx, 'Close'])
    current_zscore = float(zscore.loc[last_valid_idx])
    confirmed_date = last_valid_idx.strftime('%Y-%m-%d')
    
    signal = get_signal_from_zscore(current_zscore)
    
    # Z-score history for chart
    max_points = 400
    valid_df = df[valid_mask]
    valid_zscore = zscore[valid_mask]
    
    step = len(valid_zscore) // max_points if len(valid_zscore) > max_points else 1
    
    zscore_history = []
    for i in range(0, len(valid_zscore), step):
        idx = valid_df.index[i]
        if pd.notna(valid_zscore.iloc[i]):
            zscore_history.append({
                "date": idx.strftime('%Y-%m-%d'),
                "zscore": round(float(valid_zscore.iloc[i]), 3),
                "price": round(float(valid_df.iloc[i]['Close']), 2),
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
    df = get_bitcoin_data_from_csv()
    zscore = calculate_zscore(df)
    
    # Get last valid data point
    valid_mask = df['Close'].notna()
    last_valid_idx = df[valid_mask].index[-1]
    
    current_zscore = float(zscore.loc[last_valid_idx])
    signal = get_signal_from_zscore(current_zscore)
    
    return {
        "zscore": signal.zscore,
        "label": signal.label,
        "signal_type": signal.signal_type,
        "price": round(float(df.loc[last_valid_idx, 'Close']), 2),
    }
