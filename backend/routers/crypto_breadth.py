"""Crypto Breadth - Percentage of altcoins above their moving averages."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Tuple
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_db, COINS
from logging_config import get_logger
from cache import cached

log = get_logger("crypto_breadth")

router = APIRouter()

# Altcoins to track (exclude BTC since this is about altcoin breadth)
ALTCOINS = [coin for coin in COINS.keys() if coin != "BTC"]


class BreadthDataPoint(BaseModel):
    date: str
    breadth_50: float
    breadth_200: float
    price: float


class BreadthResponse(BaseModel):
    data: List[BreadthDataPoint]
    current_breadth_50: float
    current_breadth_200: float
    current_btc_price: float
    coins_tracked: int
    last_updated: str


def calculate_breadth(days: int = 365) -> Tuple[pd.DataFrame, int]:
    """
    Calculate crypto breadth for all tracked altcoins.

    Returns DataFrame with:
    - breadth_50: % of coins above their 50-day MA
    - breadth_200: % of coins above their 200-day MA
    - btc_price: BTC price for reference
    """
    db = get_db()

    # Get BTC price for reference
    btc_df = db.get_ohlc("BTC", "daily", days + 50)
    if btc_df.empty:
        raise ValueError("No BTC data available")

    # Collect all coins' above/below MA status into DataFrames
    all_above_50 = []
    all_above_200 = []
    coins_with_50 = []
    coins_with_200 = []

    log.info(f"Processing {len(ALTCOINS)} altcoins for breadth calculation...")

    for coin in ALTCOINS:
        try:
            df = db.get_ohlc(coin, "daily", days + 200)

            if df.empty:
                log.info(f"Skipping {coin}: no data available")
                continue

            if len(df) < 50:
                log.info(f"Skipping {coin}: only {len(df)} rows (need 50+ for 50-day MA)")
                continue

            close = df["close"]

            # Always calculate 50-day MA if we have enough data
            ma_50 = close.rolling(50).mean()
            above_50 = (close > ma_50).rename(coin)
            all_above_50.append(above_50)
            coins_with_50.append(coin)

            # Only calculate 200-day MA if we have enough data
            if len(df) >= 200:
                ma_200 = close.rolling(200).mean()
                above_200 = (close > ma_200).rename(coin)
                all_above_200.append(above_200)
                coins_with_200.append(coin)
            else:
                log.info(f"{coin}: only {len(df)} rows, using for 50-day only")

            log.debug(f"Processed {coin}: {len(df)} rows")

        except Exception as e:
            log.warning(f"Failed to process {coin}: {e}")
            continue

    if len(coins_with_50) == 0:
        raise ValueError(f"No altcoin data available. Tried {len(ALTCOINS)} coins but none had sufficient data.")

    log.info(f"Breadth 50: {len(coins_with_50)} coins - {coins_with_50}")
    log.info(f"Breadth 200: {len(coins_with_200)} coins - {coins_with_200}")

    # Combine into DataFrames - each column is a coin, each row is a date
    df_above_50 = pd.concat(all_above_50, axis=1)

    # Calculate breadth: mean across columns (coins) for each date
    breadth_50 = df_above_50.mean(axis=1)

    # Handle Breadth 200 separately - may have fewer coins
    if len(all_above_200) > 0:
        df_above_200 = pd.concat(all_above_200, axis=1)
        breadth_200 = df_above_200.mean(axis=1)
    else:
        # No coins have 200-day data, use NaN
        breadth_200 = pd.Series(np.nan, index=breadth_50.index)
        log.warning("No coins have enough data for 200-day MA, breadth_200 will be NaN")

    # Combine into result DataFrame
    result_df = pd.DataFrame({
        "breadth_50": breadth_50,
        "breadth_200": breadth_200,
    })

    # Add BTC price, aligned to the result index
    result_df["btc_price"] = btc_df["close"].reindex(result_df.index, method="ffill")

    # Drop rows where breadth_50 is NaN (MA warmup period)
    result_df = result_df.dropna(subset=["breadth_50", "btc_price"])

    # Fill NaN in breadth_200 with breadth_50 as fallback
    result_df["breadth_200"] = result_df["breadth_200"].fillna(result_df["breadth_50"])

    # Trim to requested days
    result_df = result_df.tail(days)

    return result_df, len(coins_with_50)


@router.get("/data", response_model=BreadthResponse)
@cached(ttl=300, key_prefix="crypto_breadth")
async def get_crypto_breadth(days: int = 730):
    """Get crypto breadth data - percentage of altcoins above their moving averages."""
    try:
        breadth_df, coin_count = calculate_breadth(days)

        if breadth_df.empty:
            raise HTTPException(status_code=500, detail="No breadth data available")

        # Subsample for chart display (max 500 points)
        step = max(1, len(breadth_df) // 500)
        sampled = breadth_df.iloc[::step]

        data = [
            BreadthDataPoint(
                date=idx.strftime("%Y-%m-%d"),
                breadth_50=round(float(row["breadth_50"]), 4),
                breadth_200=round(float(row["breadth_200"]), 4),
                price=round(float(row["btc_price"]), 2)
            )
            for idx, row in sampled.iterrows()
        ]

        # Get current values
        latest = breadth_df.iloc[-1]

        return BreadthResponse(
            data=data,
            current_breadth_50=round(float(latest["breadth_50"]), 4),
            current_breadth_200=round(float(latest["breadth_200"]), 4),
            current_btc_price=round(float(latest["btc_price"]), 2),
            coins_tracked=coin_count,
            last_updated=datetime.now(timezone.utc).isoformat()
        )

    except Exception as e:
        log.error(f"Crypto breadth calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
