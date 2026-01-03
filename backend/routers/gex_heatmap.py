"""GEX Heatmap - Gamma Exposure visualization from Deribit options data."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import numpy as np
import httpx
import asyncio

router = APIRouter()

DERIBIT_API = "https://www.deribit.com/api/v2"


class GEXHeatmapResponse(BaseModel):
    heatmap: List[List[float]]
    price_levels: List[float]
    iv_levels: List[int]
    current_price: float
    current_iv: float
    gex_min: float
    gex_max: float
    total_gex: float
    gamma_flip: Optional[float]
    asset: str
    last_updated: str


async def deribit(endpoint: str, params: dict = None):
    """Make request to Deribit API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(f"{DERIBIT_API}{endpoint}", params=params or {})
        r.raise_for_status()
        d = r.json()
        return d.get("result", d)


async def get_index_price(currency: str) -> float:
    """Get current index price."""
    index_name = f"{currency.lower()}_usd"
    result = await deribit("/public/get_index_price", {"index_name": index_name})
    return result["index_price"]


async def get_book_summary(currency: str) -> List:
    """Get book summary with open interest for all options."""
    return await deribit("/public/get_book_summary_by_currency", {
        "currency": currency.upper(),
        "kind": "option"
    })


async def get_ticker(instrument_name: str) -> dict:
    """Get ticker with greeks for a specific instrument."""
    return await deribit("/public/ticker", {"instrument_name": instrument_name})


def parse_instrument_name(name: str) -> Optional[dict]:
    """Parse Deribit instrument name like BTC-31JAN25-95000-C."""
    parts = name.split("-")
    if len(parts) != 4:
        return None
    try:
        return {
            "currency": parts[0],
            "expiry": parts[1],
            "strike": float(parts[2]),
            "option_type": parts[3]  # C or P
        }
    except (ValueError, IndexError):
        return None


async def build_gex_heatmap(asset: str = "BTC") -> dict:
    """Build the GEX heatmap data."""
    currency = asset.upper()

    # Fetch current price and book summary concurrently
    price, book_summary = await asyncio.gather(
        get_index_price(currency),
        get_book_summary(currency)
    )

    # Filter for options with open interest
    options_with_oi = [
        opt for opt in book_summary
        if opt.get("open_interest", 0) > 0 and opt.get("instrument_name")
    ]

    if not options_with_oi:
        raise HTTPException(status_code=404, detail="No options data available")

    # Fetch tickers for options with OI to get greeks (batch in groups)
    batch_size = 20
    all_tickers = []

    for i in range(0, len(options_with_oi), batch_size):
        batch = options_with_oi[i:i + batch_size]
        ticker_tasks = [get_ticker(opt["instrument_name"]) for opt in batch]
        try:
            tickers = await asyncio.gather(*ticker_tasks, return_exceptions=True)
            all_tickers.extend([t for t in tickers if isinstance(t, dict)])
        except Exception:
            continue

    # Calculate GEX per strike
    strike_gex = {}
    strike_iv = {}

    for ticker in all_tickers:
        instrument = ticker.get("instrument_name", "")
        parsed = parse_instrument_name(instrument)
        if not parsed:
            continue

        strike = parsed["strike"]
        option_type = parsed["option_type"]

        # Get gamma and open interest
        greeks = ticker.get("greeks", {})
        gamma = greeks.get("gamma", 0) or 0
        open_interest = ticker.get("open_interest", 0) or 0
        mark_iv = ticker.get("mark_iv", 0) or 0

        if gamma == 0 or open_interest == 0:
            continue

        # GEX calculation: OI * Gamma * 100 (contract size) * Spot
        # For calls: positive gamma exposure for dealers (they sell calls)
        # For puts: negative gamma exposure for dealers (they sell puts)
        # The sign convention: positive = dealers long gamma, negative = dealers short gamma

        # Standard GEX: assume dealers are net short options
        # Calls contribute positive GEX, Puts contribute negative GEX
        gex = open_interest * gamma * 100 * price

        if option_type == "P":
            gex = -gex  # Puts have opposite effect

        if strike not in strike_gex:
            strike_gex[strike] = 0
            strike_iv[strike] = []

        strike_gex[strike] += gex
        if mark_iv > 0:
            strike_iv[strike].append(mark_iv)

    if not strike_gex:
        raise HTTPException(status_code=404, detail="No GEX data calculated")

    # Get strikes and sort
    strikes = sorted(strike_gex.keys())

    # Define price range around current price (±50% for crypto)
    price_min = price * 0.5
    price_max = price * 1.5

    # Filter strikes within range
    strikes = [s for s in strikes if price_min <= s <= price_max]

    if len(strikes) < 5:
        # Fall back to all strikes if too few
        strikes = sorted(strike_gex.keys())

    # Create price levels for Y-axis (more granular)
    n_price_levels = 50
    price_levels = np.linspace(min(strikes), max(strikes), n_price_levels).tolist()

    # IV levels for X-axis (30 to 80)
    iv_levels = list(range(30, 81, 2))
    n_iv_levels = len(iv_levels)

    # Build heatmap matrix
    heatmap = np.zeros((n_price_levels, n_iv_levels))

    # Calculate current ATM IV
    atm_options = [
        (s, iv) for s, ivs in strike_iv.items()
        for iv in ivs
        if abs(s - price) / price < 0.05  # Within 5% of spot
    ]
    current_iv = np.mean([iv for _, iv in atm_options]) if atm_options else 50

    # Interpolate GEX across the grid
    for i, p_level in enumerate(price_levels):
        # Find nearest strike and its GEX
        nearest_strike = min(strikes, key=lambda s: abs(s - p_level))
        base_gex = strike_gex.get(nearest_strike, 0)

        # Get IV at this strike
        ivs_at_strike = strike_iv.get(nearest_strike, [current_iv])
        avg_iv = np.mean(ivs_at_strike) if ivs_at_strike else current_iv

        for j, iv_level in enumerate(iv_levels):
            # Scale GEX based on IV distance from actual IV
            # Higher IV = more gamma exposure
            iv_factor = iv_level / avg_iv if avg_iv > 0 else 1

            # Distance from current price affects GEX magnitude
            price_factor = 1 - abs(p_level - price) / (max(price_levels) - min(price_levels)) * 0.5

            heatmap[i, j] = base_gex * iv_factor * price_factor

    # Calculate gamma flip (where GEX crosses zero)
    gamma_flip = None
    gex_values = [(s, strike_gex[s]) for s in sorted(strike_gex.keys())]
    for i in range(len(gex_values) - 1):
        s1, g1 = gex_values[i]
        s2, g2 = gex_values[i + 1]
        if g1 * g2 < 0:  # Sign change
            # Linear interpolation to find zero crossing
            gamma_flip = s1 + (s2 - s1) * abs(g1) / (abs(g1) + abs(g2))
            break

    # Total GEX
    total_gex = sum(strike_gex.values())

    # Get min/max for color scale
    gex_min = float(np.min(heatmap))
    gex_max = float(np.max(heatmap))

    # Normalize to make colorscale symmetric around zero
    abs_max = max(abs(gex_min), abs(gex_max))
    gex_min = -abs_max
    gex_max = abs_max

    return {
        "heatmap": heatmap.tolist(),
        "price_levels": price_levels,
        "iv_levels": iv_levels,
        "current_price": price,
        "current_iv": float(current_iv),
        "gex_min": gex_min,
        "gex_max": gex_max,
        "total_gex": total_gex,
        "gamma_flip": gamma_flip,
        "asset": asset.upper(),
        "last_updated": datetime.now(timezone.utc).isoformat()
    }


@router.get("/data")
async def get_gex_data(asset: str = Query(default="BTC", regex="^(BTC|ETH)$")):
    """Get GEX heatmap data for BTC or ETH."""
    try:
        return await build_gex_heatmap(asset)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Deribit API error: {e}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
