"""
EMRS API Router
================
Enhanced Momentum Rotation Strategy endpoints.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import requests
from io import StringIO

router = APIRouter()


class EMRSSignal(BaseModel):
    """Current EMRS signal data."""
    date: str
    signal: str  # MRS_BTC, MRS_ETH, MDS_GOLD, CASH, etc.
    allocation: str  # Crypto, Gold, or Cash
    equity: float
    is_pending: bool


class EMRSMetrics(BaseModel):
    """EMRS performance metrics."""
    net_profit: float
    max_drawdown: float
    sharpe_ratio: float
    sortino_ratio: float
    omega_ratio: float
    win_rate: float
    total_trades: int


class EMRSResponse(BaseModel):
    """Full EMRS response."""
    current_signal: EMRSSignal
    metrics: EMRSMetrics
    equity_curve: List[dict]
    last_updated: str


# GitHub URL for backtest results
GITHUB_CSV_URL = "https://raw.githubusercontent.com/nasserwahbeh/alphanatt-terminal/main/backtest_results.csv"
LOCAL_CSV_PATH = "../backtest_results.csv"


def fetch_csv_from_github(url: str) -> pd.DataFrame:
    """Fetch CSV from GitHub or local file."""
    import os
    
    # Try local file first - check in the backend directory (where we deploy)
    local_path = os.path.join(os.path.dirname(__file__), "..", "backtest_results.csv")
    if os.path.exists(local_path):
        try:
            df = pd.read_csv(local_path)
            return df
        except Exception as e:
            pass  # Fall through to try GitHub
    
    # Try GitHub
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return pd.read_csv(StringIO(response.text))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data: {str(e)}")


def calc_metrics(equity_series: pd.Series) -> dict:
    """Calculate performance metrics from equity curve."""
    returns = equity_series.pct_change().dropna()
    
    # Net profit
    net_profit = ((equity_series.iloc[-1] / equity_series.iloc[0]) - 1) * 100
    
    # Drawdown
    rolling_max = equity_series.cummax()
    drawdown = (equity_series - rolling_max) / rolling_max
    max_drawdown = abs(drawdown.min()) * 100
    
    # Sharpe ratio (annualized, assuming daily data)
    sharpe = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() > 0 else 0
    
    # Sortino ratio
    downside_returns = returns[returns < 0]
    downside_std = downside_returns.std()
    sortino = (returns.mean() / downside_std) * np.sqrt(252) if downside_std > 0 else 0
    
    # Win rate (days with positive returns)
    win_rate = (returns > 0).sum() / len(returns) * 100 if len(returns) > 0 else 0
    
    # Omega ratio (sum of gains / sum of losses)
    gains = returns[returns > 0].sum()
    losses = abs(returns[returns < 0].sum())
    omega = gains / losses if losses > 0 else 2.0
    
    return {
        "net_profit": round(net_profit, 2),
        "max_drawdown": round(max_drawdown, 2),
        "sharpe_ratio": round(sharpe, 2),
        "sortino_ratio": round(sortino, 2),
        "omega_ratio": round(omega, 2),
        "win_rate": round(win_rate, 1),
        "total_trades": len(returns),
    }


def classify_allocation(state: str) -> str:
    """Classify state into allocation category."""
    if pd.isna(state) or state == "WARMUP":
        return "Warmup"
    state_upper = str(state).upper()
    if "GOLD" in state_upper or "XAUT" in state_upper:
        return "Gold"
    if state_upper == "CASH":
        return "Cash"
    return "Crypto"


@router.get("/data", response_model=EMRSResponse)
async def get_emrs_data():
    """Get EMRS data including signal, metrics, and equity curve."""
    
    # Fetch data from GitHub
    df = fetch_csv_from_github(GITHUB_CSV_URL)
    
    # Parse dates
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date').reset_index(drop=True)
    
    if df.empty:
        raise HTTPException(status_code=500, detail="No EMRS data available")

    # Get current signal
    last_row = df.iloc[-1]
    prev_row = df.iloc[-2] if len(df) > 1 else last_row
    
    # Detect pending state (if last two rows have same equity)
    is_pending = abs(last_row['System_Equity'] - prev_row['System_Equity']) < 0.01
    
    current_signal = EMRSSignal(
        date=last_row['Date'].strftime('%Y-%m-%d'),
        signal=str(last_row.get('State', 'UNKNOWN')),
        allocation=classify_allocation(last_row.get('State', '')),
        equity=round(last_row['System_Equity'], 2),
        is_pending=is_pending,
    )
    
    # Calculate metrics
    metrics_dict = calc_metrics(df['System_Equity'])
    metrics = EMRSMetrics(**metrics_dict)
    
    # Prepare equity curve for chart (sample if too large, but always include recent data)
    max_points = 500
    if len(df) > max_points:
        step = len(df) // max_points
        # Sample older data, but keep last 7 days complete
        cutoff = len(df) - 7
        df_sampled_old = df.iloc[:cutoff:step]
        df_recent = df.iloc[cutoff:]
        df_sampled = pd.concat([df_sampled_old, df_recent])
    else:
        df_sampled = df
    
    equity_curve = []
    for _, row in df_sampled.iterrows():
        equity_curve.append({
            "date": row['Date'].strftime('%Y-%m-%d'),
            "equity": round(row['System_Equity'], 2),
            "benchmark": round(row.get('BTC_Equity', 100), 2),
            "state": str(row.get('State', 'UNKNOWN')),
        })
    
    return EMRSResponse(
        current_signal=current_signal,
        metrics=metrics,
        equity_curve=equity_curve,
        last_updated=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/signal")
async def get_current_signal():
    """Get just the current EMRS signal (lightweight endpoint)."""
    df = fetch_csv_from_github(GITHUB_CSV_URL)
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date').reset_index(drop=True)

    if df.empty:
        raise HTTPException(status_code=500, detail="No EMRS data available")

    last_row = df.iloc[-1]
    prev_row = df.iloc[-2] if len(df) > 1 else last_row
    is_pending = abs(last_row['System_Equity'] - prev_row['System_Equity']) < 0.01

    return {
        "date": last_row['Date'].strftime('%Y-%m-%d'),
        "signal": str(last_row.get('State', 'UNKNOWN')),
        "allocation": classify_allocation(last_row.get('State', '')),
        "is_pending": is_pending,
    }
