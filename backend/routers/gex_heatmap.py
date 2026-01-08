"""GEX Heatmap - Gamma Exposure visualization from Deribit options data."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import numpy as np
import httpx
import asyncio
from scipy.ndimage import gaussian_filter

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
    """Build the GEX heatmap data using 1D price profile approach like KingFisher."""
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
    batch_size = 30
    all_tickers = []

    for i in range(0, len(options_with_oi), batch_size):
        batch = options_with_oi[i:i + batch_size]
        ticker_tasks = [get_ticker(opt["instrument_name"]) for opt in batch]
        try:
            tickers = await asyncio.gather(*ticker_tasks, return_exceptions=True)
            all_tickers.extend([t for t in tickers if isinstance(t, dict)])
        except Exception:
            continue

    # Aggregate GEX by strike price (1D profile approach)
    strike_gex = {}  # strike -> total GEX at that strike
    all_ivs = []     # collect IVs for range calculation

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

        if mark_iv > 0:
            all_ivs.append(mark_iv)

        # GEX calculation: OI * Gamma * 100 (contract size) * Spot
        # Calls contribute positive GEX, Puts contribute negative GEX
        gex = open_interest * gamma * 100 * price
        if option_type == "P":
            gex = -gex

        # Aggregate by strike
        if strike not in strike_gex:
            strike_gex[strike] = 0
        strike_gex[strike] += gex

    if len(strike_gex) < 5:
        raise HTTPException(status_code=404, detail="Insufficient GEX data")

    # Sort strikes and get corresponding GEX values
    sorted_strikes = np.array(sorted(strike_gex.keys()))
    sorted_gex = np.array([strike_gex[s] for s in sorted_strikes])

    # Define grid bounds
    # Price range: ±25% from current price
    price_min = price * 0.75
    price_max = price * 1.25

    # IV range from data
    if all_ivs:
        iv_min = max(20, np.percentile(all_ivs, 10))
        iv_max = min(100, np.percentile(all_ivs, 90))
    else:
        iv_min, iv_max = 30, 70

    # High resolution grids for smooth Kingfisher-like appearance
    n_price = 200  # Dense price rows for smooth vertical gradients
    n_iv = 100     # Dense IV columns for smooth horizontal gradients
    price_levels = np.linspace(price_min, price_max, n_price)
    iv_levels = np.linspace(iv_min, iv_max, n_iv)

    # Interpolate 1D GEX profile to dense price grid
    gex_profile = np.interp(
        price_levels,
        sorted_strikes,
        sorted_gex,
        left=0,
        right=0
    )

    # Create meshgrid for vectorized 2D surface computation
    IV, PRICE = np.meshgrid(iv_levels, price_levels)
    iv_center = (iv_min + iv_max) / 2
    iv_range = iv_max - iv_min

    # Vectorized IV modulation - higher IV amplifies GEX
    iv_factors = 1 + 0.25 * (IV - iv_center) / iv_range

    # Vectorized price deviation from current price
    price_deviations = np.abs(PRICE - price) / price

    # Price-IV interaction term for organic 2D distribution
    interactions = 1 + 0.15 * price_deviations * (IV / iv_center - 1)

    # Build 2D heatmap with modulation
    heatmap = np.outer(gex_profile, np.ones(n_iv)) * iv_factors * interactions

    # Apply 2D Gaussian smoothing for professional gradient appearance
    heatmap = gaussian_filter(heatmap, sigma=(3, 4), mode='reflect')

    # Calculate current ATM IV
    atm_ivs = [iv for iv in all_ivs if abs(sorted_strikes[np.argmin(np.abs(sorted_strikes - price))] - price) / price < 0.1]
    current_iv = float(np.mean(atm_ivs)) if atm_ivs else float(np.mean(all_ivs)) if all_ivs else 50.0

    # Calculate gamma flip (where aggregated GEX crosses zero)
    gamma_flip = None
    for i in range(len(sorted_strikes) - 1):
        g1, g2 = sorted_gex[i], sorted_gex[i + 1]
        if g1 * g2 < 0:  # Sign change
            s1, s2 = sorted_strikes[i], sorted_strikes[i + 1]
            gamma_flip = float(s1 + (s2 - s1) * abs(g1) / (abs(g1) + abs(g2)))
            break

    # Total GEX
    total_gex = float(np.sum(sorted_gex))

    # Get min/max for symmetric color scale
    gex_min = float(np.nanmin(heatmap))
    gex_max = float(np.nanmax(heatmap))
    abs_max = max(abs(gex_min), abs(gex_max))
    gex_min = -abs_max
    gex_max = abs_max

    return {
        "heatmap": heatmap.tolist(),
        "price_levels": price_levels.tolist(),
        "iv_levels": iv_levels.tolist(),
        "current_price": price,
        "current_iv": current_iv,
        "gex_min": gex_min,
        "gex_max": gex_max,
        "total_gex": total_gex,
        "gamma_flip": gamma_flip,
        "asset": asset.upper(),
        "last_updated": datetime.now(timezone.utc).isoformat()
    }


@router.get("/data")
async def get_gex_data(asset: str = Query(default="BTC", pattern="^(BTC|ETH)$")):
    """Get GEX heatmap data for BTC or ETH."""
    try:
        return await build_gex_heatmap(asset)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Deribit API error: {e}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
