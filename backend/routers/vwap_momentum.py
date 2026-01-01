from fastapi import APIRouter, HTTPException
from typing import List, Optional, Dict
from datetime import datetime, timezone, timedelta
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc
from logging_config import get_logger

log = get_logger("vwap_momentum")

router = APIRouter()

# Zone definitions for frontend coloring/logic compatibility
ZONES = {
    "extremeOversold": {"min": -99, "max": -2},
    "oversold": {"min": -2, "max": -1},
    "neutral": {"min": -1, "max": 1},
    "overbought": {"min": 1, "max": 2},
    "extremeOverbought": {"min": 2, "max": 99}
}

@router.get("/data")
async def get_vwap_momentum_data(days: int = 730):
    """
    Get VWAP Momentum (MVRV Z-Score Proxy) data.

    Args:
        days: Number of days to fetch.
              The frontend might pass a specific number, but we defaulting/overriding
              to 2018-01-01 if needed or using the passed value if relevant.
              The user requested "adjust the days parameter to be however many days... that begins it at 1 1 2018".
    """
    try:
        # Display from 2018-01-01, but fetch enough warmup data for valid z-scores
        # Need 565 days warmup (200 DMA + 365 rolling std) before first valid z-score
        display_start = datetime(2018, 1, 1, tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        days_since_2018 = (now - display_start).days

        # Fetch data: days since 2018 + 600 days warmup buffer (for valid z-scores at 2018-01-01)
        fetch_days = max(days, days_since_2018 + 600)

        df = get_btc_ohlc(fetch_days, "close")

        if df.empty:
            raise HTTPException(status_code=500, detail="Empty dataset")

        # MVRV Z-Score Proxy Calculation
        # Market Value = Price
        # Realized Value Proxy = 155 DMA (ChartInspect uses 155d VWAP)
        # Z-Score = (Price - 155DMA) / rolling_std(155DMA, 365 days)
        c = df["Close"]
        realized = c.rolling(155).mean()
        z_score_raw = (c - realized) / realized.rolling(365).std()

        # Scale z-scores to fit [-3, 10] range (ChartInspect behavior)
        # This ensures oscillator never exceeds chart bounds
        z_valid = z_score_raw.dropna()
        if not z_valid.empty:
            z_min, z_max = z_valid.min(), z_valid.max()
            if z_max > z_min:
                z_score = -3 + (z_score_raw - z_min) * 13 / (z_max - z_min)
            else:
                z_score = z_score_raw
        else:
            z_score = z_score_raw

        # Filter to start from 2018-01-01 for display (warmup data is not shown)
        display_mask = df.index >= pd.Timestamp("2018-01-01")
        df_trimmed = df[display_mask].copy()
        z_score_trimmed = z_score[display_mask].copy()

        # Construct response data
        chart_data = []
        for date, price in df_trimmed["Close"].items():
            z = z_score_trimmed.get(date, 0)
            chart_data.append({
                "date": date.strftime("%Y-%m-%d"),
                "z_score": round(float(z), 4) if not pd.isna(z) else 0,
                "price": round(float(price), 2)
            })

        # Subsample if too many points (browser perf)
        # ChartInspect has daily bars since 2018, that's ~2500 points.
        # Might be fine, or we can subsample slightly.
        # User said "daily bars", so we keep daily.

        current_z = chart_data[-1]["z_score"] if chart_data else 0

        # Determine zone
        current_zone = "Neutral"
        zone_color = "#c4a000"
        for name, limits in ZONES.items():
            if limits["min"] <= current_z < limits["max"]:
                current_zone = name
                # Map simplified colors
                if name == "extremeOversold": zone_color = "#0f5132"
                elif name == "oversold": zone_color = "#198754"
                elif name == "overbought": zone_color = "#fd7e14"
                elif name == "extremeOverbought": zone_color = "#dc3545"
                break

        return {
            "data": chart_data,
            "current_z_score": current_z,
            "current_zone": current_zone,
            "zone_color": zone_color,
            "assets_analyzed": 1, # Just BTC for now as proxy
            "vwap_period": 155,   # Using 155 DMA as the 'realized' proxy (ChartInspect)
            "last_updated": datetime.now(timezone.utc).isoformat()
        }

    except ValueError as e:
        log.error(f"ValueError in VWAP momentum: {e}")
        raise HTTPException(status_code=500, detail=f"No BTC data available: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Unexpected error in VWAP momentum: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch VWAP momentum data: {str(e)}")
