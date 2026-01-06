"""Bitcoin Power Law - Log-log regression model with deviation percentiles."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import pandas as pd
import numpy as np
from scipy import stats
import yfinance as yf
from coingecko_client import get_db
from cache import cached
from logging_config import get_logger

log = get_logger("power_law")

router = APIRouter()

# Bitcoin Genesis Date (first recorded price on exchanges ~July 17, 2010)
GENESIS_DATE = datetime(2010, 7, 17, tzinfo=timezone.utc)


class PowerLawDataPoint(BaseModel):
    date: str
    price: float
    days_since_genesis: int
    predicted_price: float
    log_deviation: float
    deviation_percentile: float


class PowerLawResponse(BaseModel):
    data: List[PowerLawDataPoint]
    regression_a: float  # Intercept in log space
    regression_b: float  # Slope (power law exponent)
    r_squared: float
    support_multiplier: float
    resistance_multiplier: float
    current_price: float
    current_percentile: float
    fair_value: float
    last_updated: str


def get_full_btc_history() -> pd.DataFrame:
    """
    Fetch full BTC history by combining:
    - yfinance: 2011-01-01 to 10 years ago (historical data)
    - CoinGecko: last 10 years (recent data)
    """
    try:
        # Calculate 10 years ago
        today = datetime.now(timezone.utc)
        ten_years_ago = today - timedelta(days=3650)
        ten_years_ago_str = ten_years_ago.strftime("%Y-%m-%d")

        # 1. Fetch historical data from yfinance (2011 to 10 years ago)
        log.info(f"Fetching historical BTC data from yfinance (2011-01-01 to {ten_years_ago_str})")
        btc = yf.Ticker("BTC-USD")
        df_historical = btc.history(start="2011-01-01", end=ten_years_ago_str)

        if not df_historical.empty:
            df_historical = df_historical[["Close"]].copy()
            df_historical.index = pd.to_datetime(df_historical.index).tz_localize(None)
            log.info(f"Got {len(df_historical)} historical data points from yfinance")
        else:
            df_historical = pd.DataFrame(columns=["Close"])
            log.warning("No historical data from yfinance")

        # 2. Fetch recent data from CoinGecko (last 10 years)
        log.info("Fetching recent BTC data from CoinGecko (last 10 years)")
        df_recent = get_db().get_ohlc("bitcoin", "daily", 3650)

        if df_recent.empty:
            raise ValueError("No recent BTC data from CoinGecko")

        # Rename CoinGecko columns for consistency
        df_recent = df_recent.rename(columns={
            "open": "Open", "high": "High", "low": "Low",
            "close": "Close", "volume": "Volume"
        })
        df_recent = df_recent[["Close"]].copy()
        df_recent.index = pd.to_datetime(df_recent.index).tz_localize(None)
        log.info(f"Got {len(df_recent)} recent data points from CoinGecko")

        # 3. Combine datasets
        df_combined = pd.concat([df_historical, df_recent])

        # Remove duplicates (keep CoinGecko data for overlapping dates - more reliable)
        df_combined = df_combined[~df_combined.index.duplicated(keep='last')]

        # Sort by date
        df_combined = df_combined.sort_index()

        log.info(f"Combined dataset: {len(df_combined)} total data points from {df_combined.index[0]} to {df_combined.index[-1]}")

        return df_combined

    except Exception as e:
        log.error(f"Failed to fetch BTC data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch BTC data: {str(e)}")


def calculate_power_law(df: pd.DataFrame) -> dict:
    """
    Calculate power law regression: log(price) = a + b * log(days)

    Returns regression parameters, support/resistance bounds, and deviation percentiles.
    """
    df = df.copy()

    # Calculate days since genesis for each date
    df["days_since_genesis"] = df.index.map(
        lambda x: (x.replace(tzinfo=timezone.utc) - GENESIS_DATE).days
    )

    # Filter out any dates before genesis and zero/negative prices
    df = df[(df["days_since_genesis"] > 0) & (df["Close"] > 0)]

    if len(df) < 100:
        raise HTTPException(status_code=500, detail="Insufficient data for power law calculation")

    # Log transform
    log_days = np.log10(df["days_since_genesis"].values)
    log_price = np.log10(df["Close"].values)

    # Linear regression on log-log data
    slope, intercept, r_value, p_value, std_err = stats.linregress(log_days, log_price)

    # Calculate predicted prices and deviations
    df["log_predicted"] = intercept + slope * log_days
    df["predicted_price"] = 10 ** df["log_predicted"]
    df["log_deviation"] = log_price - df["log_predicted"]

    # Calculate percentile rank of each deviation
    df["deviation_percentile"] = df["log_deviation"].rank(pct=True) * 100

    # Calculate support and resistance multipliers (based on historical range)
    # Support: ~10th percentile, Resistance: ~90th percentile
    deviation_10 = df["log_deviation"].quantile(0.10)
    deviation_90 = df["log_deviation"].quantile(0.90)

    support_multiplier = 10 ** deviation_10
    resistance_multiplier = 10 ** deviation_90

    # Current values
    current_price = float(df["Close"].iloc[-1])
    current_percentile = float(df["deviation_percentile"].iloc[-1])
    fair_value = float(df["predicted_price"].iloc[-1])

    # Sample data for display (target ~1000-1500 points to avoid rendering issues)
    # Keep all data for regression, but sample for frontend display
    target_points = 1200
    total_points = len(df)
    sample_interval = max(1, total_points // target_points)

    log.info(f"Sampling {total_points} data points with interval {sample_interval} for display")

    # Prepare data points for response (sampled)
    data_points = []
    for i, (idx, row) in enumerate(df.iterrows()):
        # Include every nth point, plus always include the last point
        if i % sample_interval == 0 or i == total_points - 1:
            data_points.append(PowerLawDataPoint(
                date=idx.strftime("%Y-%m-%d"),
                price=round(float(row["Close"]), 2),
                days_since_genesis=int(row["days_since_genesis"]),
                predicted_price=round(float(row["predicted_price"]), 2),
                log_deviation=round(float(row["log_deviation"]), 4),
                deviation_percentile=round(float(row["deviation_percentile"]), 1),
            ))

    log.info(f"Returning {len(data_points)} sampled data points")

    return {
        "data": data_points,
        "regression_a": round(intercept, 6),
        "regression_b": round(slope, 6),
        "r_squared": round(r_value ** 2, 4),
        "support_multiplier": round(support_multiplier, 4),
        "resistance_multiplier": round(resistance_multiplier, 4),
        "current_price": round(current_price, 2),
        "current_percentile": round(current_percentile, 1),
        "fair_value": round(fair_value, 2),
    }


@router.get("/data", response_model=PowerLawResponse)
@cached(ttl=3600, key_prefix="power_law")
async def get_power_law_data():
    """
    Get Bitcoin Power Law data with deviation percentiles.

    The power law model: log(price) = a + b * log(days_since_genesis)

    Returns:
        - Historical price data with predicted values and deviation percentiles
        - Regression parameters (a, b) and R-squared
        - Support and resistance multipliers
        - Current price, percentile, and fair value
    """
    df = get_full_btc_history()
    result = calculate_power_law(df)

    return PowerLawResponse(
        **result,
        last_updated=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/prediction")
async def get_power_law_prediction(days_ahead: int = 365):
    """
    Get power law price predictions for future dates.

    Args:
        days_ahead: Number of days to predict (default 365)
    """
    if days_ahead < 1 or days_ahead > 3650:
        raise HTTPException(status_code=400, detail="days_ahead must be between 1 and 3650")

    df = get_full_btc_history()
    result = calculate_power_law(df)

    # Get current days since genesis
    today = datetime.now(timezone.utc)
    current_days = (today - GENESIS_DATE).days

    # Calculate predictions
    predictions = []
    for d in range(0, days_ahead + 1, max(1, days_ahead // 50)):
        future_days = current_days + d
        log_predicted = result["regression_a"] + result["regression_b"] * np.log10(future_days)
        predicted_price = 10 ** log_predicted

        # Support and resistance
        support_price = predicted_price * result["support_multiplier"]
        resistance_price = predicted_price * result["resistance_multiplier"]

        future_date = today + pd.Timedelta(days=d)
        predictions.append({
            "date": future_date.strftime("%Y-%m-%d"),
            "days_since_genesis": future_days,
            "predicted_price": round(predicted_price, 2),
            "support_price": round(support_price, 2),
            "resistance_price": round(resistance_price, 2),
        })

    return {
        "predictions": predictions,
        "regression_a": result["regression_a"],
        "regression_b": result["regression_b"],
        "r_squared": result["r_squared"],
    }
