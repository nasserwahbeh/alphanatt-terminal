"""NFT Analytics - Collection floor prices, market data, and marketplace comparison."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timezone
import httpx
import os

router = APIRouter()

# CoinGecko Pro API
API_URL = "https://pro-api.coingecko.com/api/v3"
API_KEY = os.getenv("COINGECKO_API_KEY", "")


# ─────────────────────────────────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────────────────────────────────

class NFTCollection(BaseModel):
    id: str
    name: str
    symbol: Optional[str] = None
    contract_address: Optional[str] = None
    asset_platform: Optional[str] = None
    image_url: Optional[str] = None
    floor_price_usd: Optional[float] = None
    floor_price_native: Optional[float] = None
    native_currency: Optional[str] = None
    market_cap_usd: Optional[float] = None
    volume_24h_usd: Optional[float] = None
    volume_24h_native: Optional[float] = None
    change_24h: Optional[float] = None
    total_supply: Optional[int] = None
    owners_count: Optional[int] = None


class NFTChartPoint(BaseModel):
    date: str
    floor_price_usd: Optional[float] = None
    floor_price_native: Optional[float] = None
    market_cap_usd: Optional[float] = None
    volume_24h_usd: Optional[float] = None


class MarketplaceTicker(BaseModel):
    marketplace: str
    marketplace_url: Optional[str] = None
    floor_price_usd: Optional[float] = None
    floor_price_native: Optional[float] = None
    native_currency: Optional[str] = None
    volume_24h_usd: Optional[float] = None


class NFTDetailResponse(BaseModel):
    collection: NFTCollection
    price_history: List[NFTChartPoint]
    marketplace_prices: List[MarketplaceTicker]
    arbitrage_opportunity: Optional[Dict] = None
    last_updated: str


class NFTCollectionsResponse(BaseModel):
    collections: List[NFTCollection]
    total: int
    page: int
    per_page: int
    last_updated: str


# ─────────────────────────────────────────────────────────────────────────
# CoinGecko API Client
# ─────────────────────────────────────────────────────────────────────────

async def coingecko_api(endpoint: str, params: dict = None) -> dict:
    """Async call to CoinGecko API."""
    headers = {"x-cg-pro-api-key": API_KEY} if API_KEY else {}
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(f"{API_URL}{endpoint}", params=params or {}, headers=headers)
        if r.status_code == 404:
            raise HTTPException(status_code=404, detail="NFT collection not found")
        r.raise_for_status()
        return r.json()


# ─────────────────────────────────────────────────────────────────────────
# Helper Functions
# ─────────────────────────────────────────────────────────────────────────

def detect_arbitrage(tickers: List[MarketplaceTicker]) -> Optional[Dict]:
    """Detect arbitrage opportunities between marketplaces."""
    usd_prices = [(t.marketplace, t.floor_price_usd) for t in tickers if t.floor_price_usd and t.floor_price_usd > 0]

    if len(usd_prices) < 2:
        return None

    sorted_prices = sorted(usd_prices, key=lambda x: x[1])
    lowest = sorted_prices[0]
    highest = sorted_prices[-1]

    spread_pct = ((highest[1] - lowest[1]) / lowest[1]) * 100

    if spread_pct >= 5:  # 5% or more = opportunity
        return {
            "buy_on": lowest[0],
            "buy_price_usd": round(lowest[1], 2),
            "sell_on": highest[0],
            "sell_price_usd": round(highest[1], 2),
            "spread_percentage": round(spread_pct, 2),
            "potential_profit_usd": round(highest[1] - lowest[1], 2),
        }

    return None


# ─────────────────────────────────────────────────────────────────────────
# API Endpoints
# ─────────────────────────────────────────────────────────────────────────

@router.get("/collections", response_model=NFTCollectionsResponse)
async def get_nft_collections(
    page: int = 1,
    per_page: int = 50,
    order: str = "market_cap_usd_desc"
):
    """
    Get top NFT collections by market cap.

    - **page**: Page number (default 1)
    - **per_page**: Results per page (max 250, default 50)
    - **order**: Sort order (market_cap_usd_desc, volume_24h_desc, floor_price_usd_desc)
    """
    try:
        data = await coingecko_api("/nfts/markets", {
            "per_page": min(per_page, 250),
            "page": page,
            "order": order,
        })

        collections = []
        for item in data:
            # Handle nested price objects
            floor_price = item.get("floor_price", {})
            market_cap = item.get("market_cap", {})
            volume_24h = item.get("volume_24h", {})
            change_24h = item.get("floor_price_24h_percentage_change", {})
            image = item.get("image", {})

            collections.append(NFTCollection(
                id=item.get("id", ""),
                name=item.get("name", "Unknown"),
                symbol=item.get("symbol"),
                contract_address=item.get("contract_address"),
                asset_platform=item.get("asset_platform_id"),
                image_url=image.get("small") if isinstance(image, dict) else image,
                floor_price_usd=float(floor_price.get("usd") or 0) if isinstance(floor_price, dict) and floor_price.get("usd") else None,
                floor_price_native=float(floor_price.get("native_currency") or 0) if isinstance(floor_price, dict) and floor_price.get("native_currency") else None,
                native_currency=item.get("native_currency"),
                market_cap_usd=float(market_cap.get("usd") or 0) if isinstance(market_cap, dict) and market_cap.get("usd") else None,
                volume_24h_usd=float(volume_24h.get("usd") or 0) if isinstance(volume_24h, dict) and volume_24h.get("usd") else None,
                volume_24h_native=float(volume_24h.get("native_currency") or 0) if isinstance(volume_24h, dict) and volume_24h.get("native_currency") else None,
                change_24h=float(change_24h.get("usd") or 0) if isinstance(change_24h, dict) and change_24h.get("usd") else (float(change_24h) if isinstance(change_24h, (int, float)) else None),
                total_supply=int(item.get("total_supply") or 0) if item.get("total_supply") else None,
                owners_count=int(item.get("number_of_unique_addresses") or 0) if item.get("number_of_unique_addresses") else None,
            ))

        return NFTCollectionsResponse(
            collections=collections,
            total=len(collections),
            page=page,
            per_page=per_page,
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch NFT collections: {str(e)}")


@router.get("/collection/{nft_id}", response_model=NFTDetailResponse)
async def get_nft_detail(nft_id: str, days: int = 90):
    """
    Get detailed NFT collection data including price history and marketplace comparison.

    - **nft_id**: CoinGecko NFT collection ID
    - **days**: Days of price history (default 90, max 365)
    """
    days = min(days, 365)

    try:
        # Fetch collection info
        nft_data = await coingecko_api(f"/nfts/{nft_id}")

        # Fetch price history
        chart_data = await coingecko_api(f"/nfts/{nft_id}/market_chart", {"days": str(days)})

        # Fetch marketplace tickers
        try:
            tickers_data = await coingecko_api(f"/nfts/{nft_id}/tickers")
        except Exception:
            tickers_data = {"tickers": []}

        # Build collection info
        collection = NFTCollection(
            id=nft_data.get("id", nft_id),
            name=nft_data.get("name", "Unknown"),
            symbol=nft_data.get("symbol"),
            contract_address=nft_data.get("contract_address"),
            asset_platform=nft_data.get("asset_platform_id"),
            image_url=nft_data.get("image", {}).get("small") if isinstance(nft_data.get("image"), dict) else nft_data.get("image"),
            floor_price_usd=float(nft_data.get("floor_price", {}).get("usd") or 0) if isinstance(nft_data.get("floor_price"), dict) else None,
            floor_price_native=float(nft_data.get("floor_price", {}).get("native_currency") or 0) if isinstance(nft_data.get("floor_price"), dict) else None,
            native_currency=nft_data.get("native_currency"),
            market_cap_usd=float(nft_data.get("market_cap", {}).get("usd") or 0) if isinstance(nft_data.get("market_cap"), dict) else None,
            volume_24h_usd=float(nft_data.get("volume_24h", {}).get("usd") or 0) if isinstance(nft_data.get("volume_24h"), dict) else None,
            volume_24h_native=float(nft_data.get("volume_24h", {}).get("native_currency") or 0) if isinstance(nft_data.get("volume_24h"), dict) else None,
            change_24h=float(nft_data.get("floor_price_24h_percentage_change", {}).get("usd") or 0) if isinstance(nft_data.get("floor_price_24h_percentage_change"), dict) else None,
            total_supply=int(nft_data.get("total_supply") or 0) if nft_data.get("total_supply") else None,
            owners_count=int(nft_data.get("number_of_unique_addresses") or 0) if nft_data.get("number_of_unique_addresses") else None,
        )

        # Process price history
        price_history = []
        floor_prices = chart_data.get("floor_price_usd", [])
        floor_native = chart_data.get("floor_price_native_currency", [])
        market_caps = chart_data.get("market_cap_usd", [])
        volumes = chart_data.get("h24_volume_usd", [])

        # Use floor prices as the base timeline
        for i, fp in enumerate(floor_prices):
            if isinstance(fp, list) and len(fp) >= 2:
                ts = fp[0] / 1000 if fp[0] > 1e12 else fp[0]
                date_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")

                point = NFTChartPoint(
                    date=date_str,
                    floor_price_usd=float(fp[1]) if fp[1] else None,
                    floor_price_native=float(floor_native[i][1]) if i < len(floor_native) and floor_native[i][1] else None,
                    market_cap_usd=float(market_caps[i][1]) if i < len(market_caps) and market_caps[i][1] else None,
                    volume_24h_usd=float(volumes[i][1]) if i < len(volumes) and volumes[i][1] else None,
                )
                price_history.append(point)

        # Process marketplace tickers
        marketplace_prices = []
        for ticker in tickers_data.get("tickers", []):
            marketplace_prices.append(MarketplaceTicker(
                marketplace=ticker.get("nft_marketplace_id", "Unknown"),
                marketplace_url=ticker.get("trade_url"),
                floor_price_usd=float(ticker.get("floor_price_in_usd") or 0) if ticker.get("floor_price_in_usd") else None,
                floor_price_native=float(ticker.get("floor_price_in_native_currency") or 0) if ticker.get("floor_price_in_native_currency") else None,
                native_currency=ticker.get("native_currency"),
                volume_24h_usd=float(ticker.get("h24_volume_in_usd") or 0) if ticker.get("h24_volume_in_usd") else None,
            ))

        # Check for arbitrage opportunities
        arbitrage = detect_arbitrage(marketplace_prices)

        return NFTDetailResponse(
            collection=collection,
            price_history=price_history,
            marketplace_prices=marketplace_prices,
            arbitrage_opportunity=arbitrage,
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail="NFT collection not found")
        raise HTTPException(status_code=500, detail=f"CoinGecko API error: {e.response.status_code}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch NFT data: {str(e)}")


@router.get("/collection/{nft_id}/chart", response_model=List[NFTChartPoint])
async def get_nft_chart(nft_id: str, days: int = 90):
    """
    Get NFT price history chart only (lightweight endpoint).
    """
    days = min(days, 365)

    try:
        chart_data = await coingecko_api(f"/nfts/{nft_id}/market_chart", {"days": str(days)})

        price_history = []
        floor_prices = chart_data.get("floor_price_usd", [])
        floor_native = chart_data.get("floor_price_native_currency", [])
        market_caps = chart_data.get("market_cap_usd", [])
        volumes = chart_data.get("h24_volume_usd", [])

        for i, fp in enumerate(floor_prices):
            if isinstance(fp, list) and len(fp) >= 2:
                ts = fp[0] / 1000 if fp[0] > 1e12 else fp[0]
                date_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")

                price_history.append(NFTChartPoint(
                    date=date_str,
                    floor_price_usd=float(fp[1]) if fp[1] else None,
                    floor_price_native=float(floor_native[i][1]) if i < len(floor_native) and floor_native[i][1] else None,
                    market_cap_usd=float(market_caps[i][1]) if i < len(market_caps) and market_caps[i][1] else None,
                    volume_24h_usd=float(volumes[i][1]) if i < len(volumes) and volumes[i][1] else None,
                ))

        return price_history

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch NFT chart: {str(e)}")


@router.get("/collection/{nft_id}/marketplaces", response_model=List[MarketplaceTicker])
async def get_marketplace_comparison(nft_id: str):
    """
    Get marketplace price comparison for an NFT collection.
    """
    try:
        tickers_data = await coingecko_api(f"/nfts/{nft_id}/tickers")

        marketplace_prices = []
        for ticker in tickers_data.get("tickers", []):
            marketplace_prices.append(MarketplaceTicker(
                marketplace=ticker.get("nft_marketplace_id", "Unknown"),
                marketplace_url=ticker.get("trade_url"),
                floor_price_usd=float(ticker.get("floor_price_in_usd") or 0) if ticker.get("floor_price_in_usd") else None,
                floor_price_native=float(ticker.get("floor_price_in_native_currency") or 0) if ticker.get("floor_price_in_native_currency") else None,
                native_currency=ticker.get("native_currency"),
                volume_24h_usd=float(ticker.get("h24_volume_in_usd") or 0) if ticker.get("h24_volume_in_usd") else None,
            ))

        return marketplace_prices

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch marketplace data: {str(e)}")
