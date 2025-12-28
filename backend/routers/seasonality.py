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
import calendar

# Use CoinGecko for price data
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from backend.services.coingecko_service import get_btc_price_history

router = APIRouter()


class SeasonalityResponse(BaseModel):
    """Seasonality analysis response."""
    heatmap_data: List[dict]
    monthly_avg: List[dict]
    seasonal_chart: List[dict]
    last_updated: str


def get_btc_data() -> pd.DataFrame:
    """Fetch historical BTC data from CoinGecko."""
    try:
        df = get_btc_price_history(days=730)  # 2 years max for Basic plan
        if df.empty:
            raise HTTPException(status_code=500, detail="No BTC data available from CoinGecko")
        # CoinGecko only provides Close prices, so we duplicate for Open
        df['open'] = df['Close']
        df['close'] = df['Close']
        return df[['open', 'close']]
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


@router.get("/granular/{month}")
async def get_granular_seasonal_data(month: int, years_back: int = 10):
    """Get daily normalized price data for a specific month across multiple years.
    
    Returns each year's daily prices normalized to 100 at the start of the month,
    plus an average line across all years.
    """
    if not 1 <= month <= 12:
        raise HTTPException(status_code=400, detail="Month must be 1-12")
    
    df = get_btc_data()
    
    # Add date components
    df['Year'] = df.index.year
    df['Month'] = df.index.month
    df['Day'] = df.index.day
    
    # Filter to target month
    df_month = df[df['Month'] == month].copy()
    
    # Get available years (most recent years_back years)
    available_years = sorted(df_month['Year'].unique())[-years_back:]
    
    years_data = []
    all_normalized_by_day = {}  # {day: [list of values across years]}
    max_days = 0
    
    for year in available_years:
        year_data = df_month[df_month['Year'] == year]['close'].values
        if len(year_data) > 0:
            # Normalize to 100 at start
            first_value = year_data[0]
            normalized = (year_data / first_value) * 100
            
            days = []
            for day_idx, val in enumerate(normalized):
                day_num = day_idx + 1
                days.append({
                    "day": day_num,
                    "value": round(float(val), 2)
                })
                
                # Track for average calculation
                if day_num not in all_normalized_by_day:
                    all_normalized_by_day[day_num] = []
                all_normalized_by_day[day_num].append(float(val))
            
            max_days = max(max_days, len(days))
            
            years_data.append({
                "year": int(year),
                "days": days,
                "final_value": round(float(normalized[-1]), 2) if len(normalized) > 0 else 100
            })
    
    # Calculate average line
    average = []
    for day in range(1, max_days + 1):
        if day in all_normalized_by_day and len(all_normalized_by_day[day]) > 0:
            avg_val = sum(all_normalized_by_day[day]) / len(all_normalized_by_day[day])
            average.append({
                "day": day,
                "value": round(avg_val, 2)
            })
    
    return {
        "month": month,
        "month_name": calendar.month_name[month],
        "years_data": years_data,
        "average": average,
        "num_years": len(years_data),
        "max_days": max_days
    }


@router.get("/cumulative")
async def get_cumulative_seasonality(lookback: int = 20):
    """Get cumulative seasonality data for the entire year.
    
    Calculates average daily percent change (open to close) for each day of the year,
    then cumulates to show seasonal patterns.
    
    Based on TradingView's Seasonality Chart indicator.
    Uses intraday change (open -> close) not day-over-day change.
    """
    df = get_btc_data()
    
    # Calculate intraday percent change (open to close) - matches PineScript logic
    # (close - open) / open * 100
    df['intraday_pct'] = ((df['close'] - df['open']) / df['open']) * 100
    
    # Add date components
    df['Year'] = df.index.year
    df['Month'] = df.index.month
    df['Day'] = df.index.day
    
    current_year = df.index[-1].year
    start_year = current_year - lookback
    
    # Filter to lookback period
    df_filtered = df[df['Year'] >= start_year].copy()
    
    # Days in each month
    days_in_month = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    month_names = ["January", "February", "March", "April", "May", "June", 
                   "July", "August", "September", "October", "November", "December"]
    
    # For each day of year, calculate average percent change
    chart_data = []
    cumulative = 0.0
    day_of_year = 0
    
    for month_idx in range(12):
        month = month_idx + 1
        num_days = days_in_month[month_idx]
        
        for day in range(1, num_days + 1):
            # Get all historical values for this month/day
            mask = (df_filtered['Month'] == month) & (df_filtered['Day'] == day)
            day_data = df_filtered.loc[mask, 'intraday_pct'].dropna()
            
            if len(day_data) > 0:
                avg_change = day_data.mean()
            else:
                avg_change = 0.0
            
            cumulative += avg_change
            day_of_year += 1
            
            chart_data.append({
                "day_of_year": day_of_year,
                "month": month,
                "month_name": month_names[month_idx],
                "day": day,
                "avg_change": round(avg_change, 4),
                "cumulative": round(cumulative, 2),
            })
    
    # Calculate month start positions for x-axis labels
    month_starts = []
    pos = 0
    for month_idx in range(12):
        month_starts.append({
            "month": month_idx + 1,
            "month_name": month_names[month_idx],
            "day_of_year": pos + 1
        })
        pos += days_in_month[month_idx]
    
    return {
        "chart_data": chart_data,
        "month_starts": month_starts,
        "lookback_years": lookback,
        "total_days": len(chart_data),
        "final_cumulative": round(cumulative, 2)
    }


