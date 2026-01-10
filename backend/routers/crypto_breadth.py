"""Crypto Breadth50 - Percentage of top 250 tokens above their 50-day EMA.

Data is updated via separate cron job (cron/daily_update_breadth.py).
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime, timezone
from logging_config import get_logger
import pandas as pd
import numpy as np
import os

log = get_logger("crypto_breadth")

router = APIRouter()

CSV_FILENAME = "crypto_breadth_results.csv"

# Zone definitions (0-1 scale)
ZONES = {
    "extremeOversold": {"min": 0.0, "max": 0.2, "color": "#0f5132"},     # 0-20%
    "oversold": {"min": 0.2, "max": 0.4, "color": "#198754"},            # 20-40%
    "neutral": {"min": 0.4, "max": 0.6, "color": "#c4a000"},             # 40-60%
    "overbought": {"min": 0.6, "max": 0.8, "color": "#fd7e14"},          # 60-80%
    "extremeOverbought": {"min": 0.8, "max": 1.0, "color": "#dc3545"},   # 80-100%
}


class BreadthDataPoint(BaseModel):
    date: str
    breadth50: float
    price: float


class CryptoBreadthResponse(BaseModel):
    data: List[BreadthDataPoint]
    current_breadth50: float
    current_btc_price: float
    tokens_tracked: int
    tokens_above_ema: int
    current_zone: str
    zone_color: str
    last_updated: str


def load_breadth_data() -> pd.DataFrame:
    """Load pre-computed breadth data from CSV."""
    paths_to_try = [
        CSV_FILENAME,
        os.path.join("backend", CSV_FILENAME),
        os.path.join(os.path.dirname(__file__), "..", CSV_FILENAME),
    ]

    for path in paths_to_try:
        if os.path.exists(path):
            log.info(f"Loading breadth data from: {path}")
            df = pd.read_csv(path)
            df['date'] = pd.to_datetime(df['date'])
            return df

    raise FileNotFoundError(f"Could not find {CSV_FILENAME} in any expected location")


def get_zone(breadth: float) -> tuple:
    """Return zone name and color for breadth value."""
    for name, limits in ZONES.items():
        if limits["min"] <= breadth < limits["max"]:
            return format_zone_name(name), limits["color"]
    # Handle edge case of exactly 1.0
    return "Extreme Overbought", ZONES["extremeOverbought"]["color"]


def format_zone_name(zone_key: str) -> str:
    """Convert camelCase zone key to display name."""
    if zone_key == "extremeOversold":
        return "Extreme Oversold"
    elif zone_key == "oversold":
        return "Oversold"
    elif zone_key == "neutral":
        return "Neutral"
    elif zone_key == "overbought":
        return "Overbought"
    elif zone_key == "extremeOverbought":
        return "Extreme Overbought"
    return zone_key


@router.get("/data", response_model=CryptoBreadthResponse)
async def get_crypto_breadth_data(days: int = 365):
    """
    Get Breadth50 indicator data from pre-computed CSV.

    Args:
        days: Number of days of historical data to return (default: 365)

    Returns:
        CryptoBreadthResponse with time series data and current status
    """
    try:
        df = load_breadth_data()
    except FileNotFoundError as e:
        log.error(f"Breadth data not found: {e}")
        raise HTTPException(
            status_code=503,
            detail="Breadth data not yet available. Please run the daily update script first."
        )

    # Sort by date and filter to requested days
    df = df.sort_values('date')
    if days < len(df):
        df = df.tail(days)

    # Get latest values
    latest = df.iloc[-1]
    zone_name, zone_color = get_zone(latest['breadth50'])

    # Build response data
    data = []
    for _, row in df.iterrows():
        data.append(BreadthDataPoint(
            date=row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date']),
            breadth50=round(float(row['breadth50']), 4),
            price=round(float(row['btc_price']), 2) if pd.notna(row['btc_price']) else 0.0
        ))

    # Use the actual date from the data, not current time
    latest_date = latest['date']
    if hasattr(latest_date, 'isoformat'):
        last_updated_str = latest_date.isoformat()
    else:
        last_updated_str = str(latest_date)

    return CryptoBreadthResponse(
        data=data,
        current_breadth50=round(float(latest['breadth50']), 4),
        current_btc_price=round(float(latest['btc_price']), 2) if pd.notna(latest['btc_price']) else 0.0,
        tokens_tracked=int(latest['tokens_tracked']),
        tokens_above_ema=int(latest['tokens_above_ema']),
        current_zone=zone_name,
        zone_color=zone_color,
        last_updated=last_updated_str
    )
