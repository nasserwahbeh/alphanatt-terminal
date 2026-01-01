"""Crypto Breadth - Percentage of altcoins with positive price change.

Uses CoinGecko /coins/markets API with price_change_percentage parameter
to calculate market breadth without requiring historical data sync.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
from coingecko_client import get_db
from logging_config import get_logger
from cache import cached

log = get_logger("crypto_breadth")

router = APIRouter()


class BreadthDataPoint(BaseModel):
    date: str
    breadth_50: float  # % with positive 30d change (proxy for above 50 MA)
    breadth_200: float  # % with positive 200d change (proxy for above 200 MA)
    price: float


class CoinBreadthInfo(BaseModel):
    symbol: str
    name: str
    current_price: float
    price_change_7d: Optional[float]
    price_change_30d: Optional[float]
    price_change_200d: Optional[float]
    above_30d: bool
    above_200d: bool


class BreadthResponse(BaseModel):
    data: List[BreadthDataPoint]
    current_breadth_50: float
    current_breadth_200: float
    current_btc_price: float
    coins_tracked: int
    coins_above_30d: int
    coins_above_200d: int
    coin_details: List[CoinBreadthInfo]
    last_updated: str


def calculate_current_breadth() -> dict:
    """
    Calculate current crypto breadth using /coins/markets API.

    Uses price_change_percentage to determine if coins are "above" their moving averages:
    - price_change_percentage_30d > 0 → proxy for above 50-day MA
    - price_change_percentage_200d > 0 → proxy for above 200-day MA
    """
    db = get_db()

    # Fetch top 100 coins with price change data
    log.info("Fetching market data for breadth calculation...")
    coins = db.get_markets_with_price_change(100)

    if not coins:
        raise ValueError("No market data available from CoinGecko API")

    log.info(f"Received {len(coins)} coins from API")

    # Filter out stablecoins and wrapped tokens
    stablecoins = {'tether', 'usd-coin', 'dai', 'binance-usd', 'trueusd', 'pax-dollar',
                   'frax', 'usdd', 'gemini-dollar', 'first-digital-usd'}
    wrapped = {'wrapped-bitcoin', 'wrapped-steth', 'wrapped-eeth'}
    exclude = stablecoins | wrapped

    # Get BTC price
    btc_price = 0
    for coin in coins:
        if coin.get('id') == 'bitcoin':
            btc_price = coin.get('current_price', 0)
            break

    # Calculate breadth (exclude BTC itself from altcoin breadth)
    above_30d = 0
    above_200d = 0
    total_valid = 0
    coin_details = []

    for coin in coins:
        coin_id = coin.get('id', '')
        if coin_id in exclude or coin_id == 'bitcoin':
            continue

        # Get price changes
        change_7d = coin.get('price_change_percentage_7d_in_currency')
        change_30d = coin.get('price_change_percentage_30d_in_currency')
        change_200d = coin.get('price_change_percentage_200d_in_currency')

        # Skip if no data
        if change_30d is None and change_200d is None:
            continue

        total_valid += 1

        is_above_30d = (change_30d or 0) > 0
        is_above_200d = (change_200d or 0) > 0

        if is_above_30d:
            above_30d += 1
        if is_above_200d:
            above_200d += 1

        coin_details.append(CoinBreadthInfo(
            symbol=coin.get('symbol', '').upper(),
            name=coin.get('name', ''),
            current_price=coin.get('current_price', 0),
            price_change_7d=change_7d,
            price_change_30d=change_30d,
            price_change_200d=change_200d,
            above_30d=is_above_30d,
            above_200d=is_above_200d,
        ))

    if total_valid == 0:
        raise ValueError("No valid altcoin data after filtering")

    breadth_50 = above_30d / total_valid
    breadth_200 = above_200d / total_valid

    log.info(f"Breadth calculated: {total_valid} coins, {above_30d} above 30d ({breadth_50:.1%}), {above_200d} above 200d ({breadth_200:.1%})")

    return {
        "breadth_50": breadth_50,
        "breadth_200": breadth_200,
        "btc_price": btc_price,
        "total_coins": total_valid,
        "above_30d": above_30d,
        "above_200d": above_200d,
        "coin_details": coin_details,
    }


@router.get("/data", response_model=BreadthResponse)
@cached(ttl=300, key_prefix="crypto_breadth")
async def get_crypto_breadth(days: int = 365):
    """Get crypto breadth data - percentage of altcoins with positive price momentum."""
    try:
        result = calculate_current_breadth()

        # Create a single current data point (no historical data available with this approach)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = [
            BreadthDataPoint(
                date=today,
                breadth_50=round(result["breadth_50"], 4),
                breadth_200=round(result["breadth_200"], 4),
                price=round(result["btc_price"], 2)
            )
        ]

        return BreadthResponse(
            data=data,
            current_breadth_50=round(result["breadth_50"], 4),
            current_breadth_200=round(result["breadth_200"], 4),
            current_btc_price=round(result["btc_price"], 2),
            coins_tracked=result["total_coins"],
            coins_above_30d=result["above_30d"],
            coins_above_200d=result["above_200d"],
            coin_details=result["coin_details"][:20],  # Top 20 for display
            last_updated=datetime.now(timezone.utc).isoformat()
        )

    except Exception as e:
        log.error(f"Crypto breadth calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
