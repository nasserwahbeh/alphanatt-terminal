"""GEX Heatmap - Gamma Exposure visualization from Deribit options data."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import numpy as np
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter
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
    """Build the GEX heatmap data with proper 2D interpolation."""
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

    # Collect raw data points for interpolation
    # Each option gives us a (strike, IV, GEX) point
    raw_points = []  # (strike, iv)
    raw_gex = []     # gex value at that point
    strike_gex = {}  # for gamma flip calculation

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

        if gamma == 0 or open_interest == 0 or mark_iv <= 0:
            continue

        # GEX calculation: OI * Gamma * 100 (contract size) * Spot
        # Calls contribute positive GEX, Puts contribute negative GEX
        gex = open_interest * gamma * 100 * price
        if option_type == "P":
            gex = -gex

        # Store raw point for interpolation
        raw_points.append([strike, mark_iv])
        raw_gex.append(gex)

        # Aggregate by strike for gamma flip calc
        if strike not in strike_gex:
            strike_gex[strike] = 0
        strike_gex[strike] += gex

    if len(raw_points) < 10:
        raise HTTPException(status_code=404, detail="Insufficient GEX data for interpolation")

    raw_points = np.array(raw_points)
    raw_gex = np.array(raw_gex)

    # Define grid bounds
    # Price range: ±30% from current price
    price_min = price * 0.7
    price_max = price * 1.3

    # IV range: from data or default 30-80
    iv_min = max(25, np.percentile(raw_points[:, 1], 5))
    iv_max = min(90, np.percentile(raw_points[:, 1], 95))

    # Create dense grid for smooth output
    n_price = 100
    n_iv = 50
    price_levels = np.linspace(price_min, price_max, n_price)
    iv_levels = np.linspace(iv_min, iv_max, n_iv)

    # Create meshgrid for interpolation
    price_grid, iv_grid = np.meshgrid(price_levels, iv_levels, indexing='ij')
    grid_points = np.column_stack([price_grid.ravel(), iv_grid.ravel()])

    # Interpolate using linear method (more stable than cubic for sparse data)
    # Fill value of 0 for points outside convex hull
    heatmap_flat = griddata(
        raw_points,
        raw_gex,
        grid_points,
        method='linear',
        fill_value=0
    )
    heatmap = heatmap_flat.reshape(n_price, n_iv)

    # Fill remaining NaNs with nearest neighbor
    nan_mask = np.isnan(heatmap)
    if nan_mask.any():
        heatmap_nearest = griddata(
            raw_points,
            raw_gex,
            grid_points,
            method='nearest'
        ).reshape(n_price, n_iv)
        heatmap[nan_mask] = heatmap_nearest[nan_mask]

    # Apply light Gaussian smoothing - sigma=1.5 for clean but readable appearance
    heatmap = gaussian_filter(heatmap, sigma=1.5)

    # Calculate current ATM IV
    atm_mask = np.abs(raw_points[:, 0] - price) / price < 0.05
    current_iv = float(np.mean(raw_points[atm_mask, 1])) if atm_mask.any() else 50.0

    # Calculate gamma flip (where aggregated GEX crosses zero)
    gamma_flip = None
    sorted_strikes = sorted(strike_gex.keys())
    for i in range(len(sorted_strikes) - 1):
        s1, s2 = sorted_strikes[i], sorted_strikes[i + 1]
        g1, g2 = strike_gex[s1], strike_gex[s2]
        if g1 * g2 < 0:  # Sign change
            gamma_flip = s1 + (s2 - s1) * abs(g1) / (abs(g1) + abs(g2))
            break

    # Total GEX
    total_gex = sum(strike_gex.values())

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
