"""
Seasonality Analysis API Router
===============================
Historical performance patterns.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np
import yfinance as yf
import calendar

router = APIRouter()


class SeasonalityResponse(BaseModel):
    """Seasonality analysis response."""
    heatmap_data: List[dict]
    monthly_avg: List[dict]
    seasonal_chart: List[dict]
    last_updated: str


def get_btc_data() -> pd.DataFrame:
    """Fetch historical BTC data."""
    try:
        df = yf.download("BTC-USD", period="max", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[['Close']].rename(columns={'Close': 'close'})
        return df
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data: {str(e)}")


@router.get("/data", response_model=SeasonalityResponse)
async def get_seasonality_data(
    month: int = Query(default=None, ge=1, le=12, description="Specific month (1-12)"),
):
    """Get seasonality analysis data."""
    
    df = get_btc_data()
    
    # Monthly returns
    df_monthly = df['close'].resample('ME').last().pct_change() * 100
    df_monthly = df_monthly.to_frame(name='Return')
    df_monthly['Year'] = df_monthly.index.year
    df_monthly['Month'] = df_monthly.index.month
    
    # Pivot for heatmap
    pivot = df_monthly.pivot(index='Year', columns='Month', values='Return')
    
    # Heatmap data
    heatmap_data = []
    for year in pivot.index:
        for month_num in pivot.columns:
            val = pivot.loc[year, month_num]
            if pd.notna(val):
                heatmap_data.append({
                    "year": int(year),
                    "month": int(month_num),
                    "month_name": calendar.month_abbr[month_num],
                    "return": round(float(val), 2),
                })
    
    # Monthly averages
    monthly_avg = []
    avg_by_month = pivot.mean()
    median_by_month = pivot.median()
    for m in range(1, 13):
        monthly_avg.append({
            "month": m,
            "month_name": calendar.month_abbr[m],
            "avg_return": round(float(avg_by_month.get(m, 0)), 2),
            "median_return": round(float(median_by_month.get(m, 0)), 2),
        })
    
    # Seasonal chart (for selected month or current month)
    target_month = month or datetime.now().month
    
    df['Year'] = df.index.year
    df['Month'] = df.index.month
    df['Day'] = df.index.day
    
    # Filter to target month
    df_month = df[df['Month'] == target_month]
    
    # Get last 10 years
    available_years = sorted(df_month['Year'].unique())[-10:]
    
    seasonal_chart = []
    for year in available_years:
        year_data = df_month[df_month['Year'] == year]['close'].values
        if len(year_data) > 0:
            # Normalize to 100 at start
            normalized = (year_data / year_data[0]) * 100
            for day_idx, val in enumerate(normalized):
                seasonal_chart.append({
                    "year": int(year),
                    "day": day_idx + 1,
                    "value": round(float(val), 2),
                })
    
    return SeasonalityResponse(
        heatmap_data=heatmap_data,
        monthly_avg=monthly_avg,
        seasonal_chart=seasonal_chart,
        last_updated=datetime.utcnow().isoformat(),
    )


@router.get("/month/{month}")
async def get_month_data(month: int):
    """Get detailed data for a specific month."""
    if not 1 <= month <= 12:
        raise HTTPException(status_code=400, detail="Month must be 1-12")
    
    df = get_btc_data()
    
    df_monthly = df['close'].resample('ME').last().pct_change() * 100
    df_monthly = df_monthly.to_frame(name='Return')
    df_monthly['Year'] = df_monthly.index.year
    df_monthly['Month'] = df_monthly.index.month
    
    month_data = df_monthly[df_monthly['Month'] == month]
    
    return {
        "month": month,
        "month_name": calendar.month_name[month],
        "avg_return": round(float(month_data['Return'].mean()), 2),
        "median_return": round(float(month_data['Return'].median()), 2),
        "best_year": int(month_data.loc[month_data['Return'].idxmax(), 'Year']) if len(month_data) > 0 else None,
        "worst_year": int(month_data.loc[month_data['Return'].idxmin(), 'Year']) if len(month_data) > 0 else None,
        "positive_rate": round((month_data['Return'] > 0).sum() / len(month_data) * 100, 1) if len(month_data) > 0 else 0,
    }
