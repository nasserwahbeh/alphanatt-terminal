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
        # Calculate days from 2018-01-01 to today to ensure we cover the requested range
        start_date = datetime(2018, 1, 1, tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        days_since_2018 = (now - start_date).days

        # If the requested days is less than the full history (e.g. default),
        # we still might want to fetch enough to calculate the indicators,
        # but strictly returning 2018+ for the chart.
        # However, user explicit instruction: "adjust the 'days' paramater to be however many days... that begins it at 1 1 2018"
        # So we force 'days' to be at least days_since_2018 if the request implies "All" or similar.
        # But usually 'days' in get_btc_ohlc is the lookback.

        fetch_days = max(days, days_since_2018 + 200) # +200 for moving average warming

        df = get_btc_ohlc(fetch_days, "close")

        if df.empty:
            raise HTTPException(status_code=500, detail="Empty dataset")

        # Filter to start from 2018-01-01 for the final output
        # But first calculate indicators on the full dataset to have accurate values at the start

        # MVRV Z-Score Proxy Calculation (from metrics.py)
        # Market Value = Price
        # Realized Value Proxy = 200 DMA
        # Z-Score = (Market - Realized) / StdDev(Market)
        # (Metrics.py uses realized.rolling(365).std() or similar)

        c = df["Close"]
        realized = c.rolling(200).mean()
        # Using specific formula to match 'metrics.py' style or standard z-score
        # Standard MVRV Z-Score uses on-chain Realized Cap.
        # Proxy: (Price - 200SMA) / STD(Price)
        # Metrics.py used: ((c - realized) / realized.rolling(365).std())
        # We will use that to be consistent with "Combined MVRV Z-Score" title if it comes from there.

        z_score = ((c - realized) / realized.rolling(365).std()).fillna(0)

        # Trim to 2018-01-01
        # coingecko_client.py: df.index = df.index.tz_localize(None) -> It is naive.
        # So we compare with naive timestamp
        mask = df.index >= pd.Timestamp("2018-01-01")

        df_trimmed = df[mask].copy()
        z_score_trimmed = z_score[mask].copy()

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
            "vwap_period": 200,   # Using 200 DMA as the 'realized' proxy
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
