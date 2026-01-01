"""Seasonality Analysis - Bitcoin monthly/weekly patterns."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc
from cache import cached

router = APIRouter()

class SeasonalityResponse(BaseModel):
    heatmap: List[Dict]
    monthly_averages: List[Dict]
    monthly_medians: List[Dict]
    years_analyzed: int
    current_month: int
    current_month_avg: float
    last_updated: str


def get_btc_data() -> pd.DataFrame:
    """Get 10 years of BTC daily data (Analyst plan)."""
    try:
        return get_btc_ohlc(3650, "close")  # 10 years
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))


def calc_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate daily and monthly returns."""
    df = df.copy()
    df["daily_return"] = df["Close"].pct_change()
    df["month"] = df.index.month
    df["year"] = df.index.year
    return df.dropna()


def monthly_heatmap(df: pd.DataFrame) -> List[Dict]:
    """Generate year × month heatmap."""
    monthly = df.groupby(["year", "month"])["daily_return"].apply(lambda x: (1 + x).prod() - 1).unstack()
    return [
        {"year": int(year), **{f"month_{m}": round(float(monthly.loc[year, m]) * 100, 2) if m in monthly.columns and pd.notna(monthly.loc[year, m]) else None for m in range(1, 13)}}
        for year in monthly.index
    ]


def monthly_averages(df: pd.DataFrame) -> List[Dict]:
    """Average return per month across all years."""
    monthly = df.groupby(["year", "month"])["daily_return"].apply(lambda x: (1 + x).prod() - 1)
    avgs = monthly.groupby("month").mean() * 100
    return [{"month": int(m), "avg_return": round(float(avgs.get(m, 0)), 2), "month_name": datetime(2000, m, 1).strftime("%b")} for m in range(1, 13)]


def monthly_medians(df: pd.DataFrame) -> List[Dict]:
    """Median return per month across all years."""
    monthly = df.groupby(["year", "month"])["daily_return"].apply(lambda x: (1 + x).prod() - 1)
    meds = monthly.groupby("month").median() * 100
    return [{"month": int(m), "median_return": round(float(meds.get(m, 0)), 2), "month_name": datetime(2000, m, 1).strftime("%b")} for m in range(1, 13)]


@router.get("/data", response_model=SeasonalityResponse)
@cached(ttl=3600, key_prefix="seasonality")  # Cache for 1 hour (data doesn't change often)
async def get_seasonality_data():
    df = calc_returns(get_btc_data())
    years = df["year"].nunique()
    current_month = datetime.now().month
    
    monthly = df.groupby(["year", "month"])["daily_return"].apply(lambda x: (1 + x).prod() - 1)
    avg_current = float(monthly.xs(current_month, level="month").mean()) * 100 if current_month in monthly.index.get_level_values("month") else 0
    
    return SeasonalityResponse(
        heatmap=monthly_heatmap(df), monthly_averages=monthly_averages(df),
        monthly_medians=monthly_medians(df),
        years_analyzed=years, current_month=current_month, current_month_avg=round(avg_current, 2),
        last_updated=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/month/{month}")
async def get_month_analysis(month: int):
    if not 1 <= month <= 12:
        raise HTTPException(status_code=400, detail="Month must be 1-12")
    
    df = calc_returns(get_btc_data())
    monthly = df.groupby(["year", "month"])["daily_return"].apply(lambda x: (1 + x).prod() - 1)
    month_data = monthly.xs(month, level="month") * 100
    
    return {
        "month": month, "month_name": datetime(2000, month, 1).strftime("%B"),
        "years": [{"year": int(y), "return": round(float(r), 2)} for y, r in month_data.items()],
        "avg_return": round(float(month_data.mean()), 2), "median_return": round(float(month_data.median()), 2),
        "positive_years": int((month_data > 0).sum()), "negative_years": int((month_data < 0).sum()),
    }


@router.get("/granular/{month}")
async def get_granular_seasonality(month: int):
    if not 1 <= month <= 12:
        raise HTTPException(status_code=400, detail="Month must be 1-12")
    
    df = calc_returns(get_btc_data())
    month_df = df[df["month"] == month].copy()
    month_df["day"] = month_df.index.day
    
    daily_avg = month_df.groupby("day")["daily_return"].mean() * 100
    return {
        "month": month, "month_name": datetime(2000, month, 1).strftime("%B"),
        "daily_averages": [{"day": int(d), "avg_return": round(float(r), 3)} for d, r in daily_avg.items()],
    }


@router.get("/cumulative")
async def get_cumulative_seasonality():
    df = calc_returns(get_btc_data())
    df["day_of_year"] = df.index.dayofyear
    
    # Average cumulative return by day of year
    yearly = df.groupby("year").apply(lambda x: (1 + x["daily_return"]).cumprod() - 1)
    avg_cumulative = yearly.groupby(yearly.index.get_level_values(1).dayofyear).mean() * 100
    
    return {
        "data": [{"day": int(d), "cumulative_return": round(float(r), 2)} for d, r in avg_cumulative.items()],
        "years_analyzed": df["year"].nunique(),
    }
