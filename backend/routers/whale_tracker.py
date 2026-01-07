"""Whale Tracker - Top token holders and holder distribution analytics."""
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

# Supported networks (CoinGecko network IDs)
NETWORKS = {
    "eth": {"name": "Ethereum", "explorer": "https://etherscan.io/address"},
    "solana": {"name": "Solana", "explorer": "https://solscan.io/account"},
    "base": {"name": "Base", "explorer": "https://basescan.org/address"},
    "arbitrum": {"name": "Arbitrum", "explorer": "https://arbiscan.io/address"},
    "polygon_pos": {"name": "Polygon", "explorer": "https://polygonscan.com/address"},
    "bsc": {"name": "BNB Chain", "explorer": "https://bscscan.com/address"},
}


# ─────────────────────────────────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────────────────────────────────

class TokenHolder(BaseModel):
    rank: int
    address: str
    address_label: Optional[str] = None
    balance: float
    percentage: float
    usd_value: Optional[float] = None
    explorer_url: str


class HolderChartPoint(BaseModel):
    date: str
    holder_count: int


class TokenInfo(BaseModel):
    name: str
    symbol: str
    address: str
    network: str
    network_name: str
    price_usd: Optional[float] = None
    market_cap_usd: Optional[float] = None
    total_supply: Optional[float] = None


class WhaleResponse(BaseModel):
    token: TokenInfo
    top_holders: List[TokenHolder]
    holder_chart: List[HolderChartPoint]
    concentration_metrics: Dict
    last_updated: str


class NetworkInfo(BaseModel):
    id: str
    name: str
    explorer: str


# ─────────────────────────────────────────────────────────────────────────
# CoinGecko API Client
# ─────────────────────────────────────────────────────────────────────────

async def coingecko_onchain(endpoint: str, params: dict = None) -> dict:
    """Async call to CoinGecko onchain API."""
    headers = {"x-cg-pro-api-key": API_KEY} if API_KEY else {}
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(f"{API_URL}/onchain{endpoint}", params=params or {}, headers=headers)
        if r.status_code == 404:
            raise HTTPException(status_code=404, detail="Token not found on this network")
        r.raise_for_status()
        return r.json()


# ─────────────────────────────────────────────────────────────────────────
# Helper Functions
# ─────────────────────────────────────────────────────────────────────────

def calculate_concentration_metrics(holders: List[dict]) -> Dict:
    """Calculate whale concentration metrics."""
    if not holders:
        return {"top_10_percentage": 0, "top_50_percentage": 0, "gini_coefficient": 0}

    percentages = [h.get("percentage", 0) or 0 for h in holders]

    top_10 = sum(percentages[:10]) if len(percentages) >= 10 else sum(percentages)
    top_50 = sum(percentages[:50]) if len(percentages) >= 50 else sum(percentages)

    # Gini coefficient (measure of inequality)
    n = len(percentages)
    if n > 1 and sum(percentages) > 0:
        sorted_pct = sorted(percentages)
        cumsum = sum((i + 1) * p for i, p in enumerate(sorted_pct))
        gini = (2 * cumsum) / (n * sum(percentages)) - (n + 1) / n
    else:
        gini = 0

    return {
        "top_10_percentage": round(top_10, 2),
        "top_50_percentage": round(top_50, 2),
        "gini_coefficient": round(max(0, min(1, gini)), 4),
        "total_holders_shown": len(holders),
        "whale_count": sum(1 for p in percentages if p > 1),  # >1% = whale
    }


def truncate_address(address: str) -> str:
    """Truncate address for display."""
    if len(address) > 12:
        return f"{address[:6]}...{address[-4:]}"
    return address


# ─────────────────────────────────────────────────────────────────────────
# API Endpoints
# ─────────────────────────────────────────────────────────────────────────

@router.get("/networks", response_model=List[NetworkInfo])
async def get_supported_networks():
    """Get list of supported blockchain networks."""
    return [
        NetworkInfo(id=k, name=v["name"], explorer=v["explorer"])
        for k, v in NETWORKS.items()
    ]


@router.get("/data/{network}/{token_address}", response_model=WhaleResponse)
async def get_whale_data(network: str, token_address: str):
    """
    Get comprehensive whale/holder data for a token.

    - **network**: Blockchain network (eth, solana, base, arbitrum, polygon_pos, bsc)
    - **token_address**: Token contract address
    """
    if network not in NETWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported network. Use one of: {list(NETWORKS.keys())}")

    network_info = NETWORKS[network]

    try:
        # Fetch token info first
        token_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}")
        token_attrs = token_data.get("data", {}).get("attributes", {})

        # Fetch top holders
        holders_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/top_holders")
        # Holders are in data.attributes.holders
        holders_list = holders_data.get("data", {}).get("attributes", {}).get("holders", [])

        # Fetch holder history chart
        try:
            chart_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/holders_chart")
            chart_list = chart_data.get("data", {}).get("attributes", {}).get("holder_count_chart", [])
        except Exception:
            chart_list = []

        # Process holders
        top_holders = []
        for i, h in enumerate(holders_list[:100]):  # Top 100
            address = h.get("address", "")
            balance = float(h.get("amount", 0) or 0)
            percentage = float(h.get("percentage", 0) or 0)
            usd_value = h.get("value")

            top_holders.append(TokenHolder(
                rank=i + 1,
                address=address,
                address_label=h.get("label"),
                balance=balance,
                percentage=percentage,
                usd_value=float(usd_value) if usd_value else None,
                explorer_url=f"{network_info['explorer']}/{address}",
            ))

        # Process holder chart
        holder_chart = []
        for point in chart_list:
            if isinstance(point, list) and len(point) >= 2:
                # Format: [timestamp_ms, holder_count]
                ts = point[0] / 1000 if point[0] > 1e12 else point[0]
                date_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
                holder_chart.append(HolderChartPoint(
                    date=date_str,
                    holder_count=int(point[1])
                ))

        # Calculate concentration metrics
        raw_holders = [{"percentage": h.percentage} for h in top_holders]
        concentration = calculate_concentration_metrics(raw_holders)

        # Build token info
        token_info = TokenInfo(
            name=token_attrs.get("name", "Unknown"),
            symbol=token_attrs.get("symbol", "???").upper(),
            address=token_address,
            network=network,
            network_name=network_info["name"],
            price_usd=float(token_attrs.get("price_usd", 0) or 0),
            market_cap_usd=float(token_attrs.get("market_cap_usd") or 0) if token_attrs.get("market_cap_usd") else None,
            total_supply=float(token_attrs.get("total_supply") or 0) if token_attrs.get("total_supply") else None,
        )

        return WhaleResponse(
            token=token_info,
            top_holders=top_holders,
            holder_chart=holder_chart,
            concentration_metrics=concentration,
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail="Token not found on this network")
        raise HTTPException(status_code=500, detail=f"CoinGecko API error: {e.response.status_code}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch whale data: {str(e)}")


@router.get("/holders/{network}/{token_address}", response_model=List[TokenHolder])
async def get_top_holders(network: str, token_address: str, limit: int = 100):
    """
    Get top token holders only (lightweight endpoint).

    - **network**: Blockchain network
    - **token_address**: Token contract address
    - **limit**: Number of holders to return (max 100)
    """
    if network not in NETWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported network")

    network_info = NETWORKS[network]

    try:
        holders_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/top_holders")
        holders_list = holders_data.get("data", {}).get("attributes", {}).get("holders", [])

        top_holders = []
        for i, h in enumerate(holders_list[:min(limit, 100)]):
            address = h.get("address", "")

            top_holders.append(TokenHolder(
                rank=i + 1,
                address=address,
                address_label=h.get("label"),
                balance=float(h.get("amount", 0) or 0),
                percentage=float(h.get("percentage", 0) or 0),
                usd_value=float(h.get("value")) if h.get("value") else None,
                explorer_url=f"{network_info['explorer']}/{address}",
            ))

        return top_holders

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch holders: {str(e)}")


@router.get("/chart/{network}/{token_address}", response_model=List[HolderChartPoint])
async def get_holder_chart(network: str, token_address: str):
    """
    Get historical holder count chart only (lightweight endpoint).
    """
    if network not in NETWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported network")

    try:
        chart_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/holders_chart")
        chart_list = chart_data.get("data", {}).get("attributes", {}).get("holder_count_chart", [])

        holder_chart = []
        for point in chart_list:
            if isinstance(point, list) and len(point) >= 2:
                ts = point[0] / 1000 if point[0] > 1e12 else point[0]
                date_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
                holder_chart.append(HolderChartPoint(
                    date=date_str,
                    holder_count=int(point[1])
                ))

        return holder_chart

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch holder chart: {str(e)}")
