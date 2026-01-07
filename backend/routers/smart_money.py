"""Smart Money - Top traders and trade analytics."""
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

class TopTrader(BaseModel):
    rank: int
    address: str
    address_label: Optional[str] = None
    bought_usd: float
    sold_usd: float
    pnl_usd: float
    pnl_percentage: Optional[float] = None
    trade_count: int
    is_profitable: bool
    explorer_url: str


class RecentTrade(BaseModel):
    timestamp: str
    type: str  # "buy" or "sell"
    amount_token: float
    amount_usd: float
    price_usd: float
    trader_address: str
    tx_hash: Optional[str] = None
    explorer_url: str


class TokenInfo(BaseModel):
    name: str
    symbol: str
    address: str
    network: str
    network_name: str
    price_usd: Optional[float] = None


class SmartMoneyMetrics(BaseModel):
    total_buy_volume_usd: float
    total_sell_volume_usd: float
    net_flow_usd: float
    flow_signal: str  # "ACCUMULATING", "DISTRIBUTING", "NEUTRAL"
    profitable_traders_pct: float
    avg_pnl_usd: float


class SmartMoneyResponse(BaseModel):
    token: TokenInfo
    top_traders: List[TopTrader]
    recent_trades: List[RecentTrade]
    metrics: SmartMoneyMetrics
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

def calculate_smart_money_metrics(traders: List[TopTrader], trades: List[RecentTrade]) -> SmartMoneyMetrics:
    """Calculate aggregate smart money metrics."""
    if not traders:
        return SmartMoneyMetrics(
            total_buy_volume_usd=0,
            total_sell_volume_usd=0,
            net_flow_usd=0,
            flow_signal="NEUTRAL",
            profitable_traders_pct=0,
            avg_pnl_usd=0,
        )

    total_buy = sum(t.bought_usd for t in traders)
    total_sell = sum(t.sold_usd for t in traders)
    net_flow = total_buy - total_sell

    # Determine flow signal
    if net_flow > total_buy * 0.1:  # Net inflow > 10% of buys
        flow_signal = "ACCUMULATING"
    elif net_flow < -total_sell * 0.1:  # Net outflow > 10% of sells
        flow_signal = "DISTRIBUTING"
    else:
        flow_signal = "NEUTRAL"

    profitable_count = sum(1 for t in traders if t.is_profitable)
    profitable_pct = (profitable_count / len(traders)) * 100 if traders else 0

    avg_pnl = sum(t.pnl_usd for t in traders) / len(traders) if traders else 0

    return SmartMoneyMetrics(
        total_buy_volume_usd=round(total_buy, 2),
        total_sell_volume_usd=round(total_sell, 2),
        net_flow_usd=round(net_flow, 2),
        flow_signal=flow_signal,
        profitable_traders_pct=round(profitable_pct, 1),
        avg_pnl_usd=round(avg_pnl, 2),
    )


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


@router.get("/data/{network}/{token_address}", response_model=SmartMoneyResponse)
async def get_smart_money_data(network: str, token_address: str):
    """
    Get comprehensive smart money/top traders data for a token.

    - **network**: Blockchain network (eth, solana, base, arbitrum, polygon_pos, bsc)
    - **token_address**: Token contract address
    """
    if network not in NETWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported network. Use one of: {list(NETWORKS.keys())}")

    network_info = NETWORKS[network]

    try:
        # Fetch token info
        token_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}")
        token_attrs = token_data.get("data", {}).get("attributes", {})

        # Fetch recent trades (top_traders endpoint doesn't exist, derive from trades)
        trades_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/trades")
        trades_list = trades_data.get("data", [])

        # Aggregate trades by trader address to build top traders
        trader_stats = {}
        for trade in trades_list:
            attrs = trade.get("attributes", {})
            trader_addr = attrs.get("tx_from_address", "")
            if not trader_addr:
                continue

            if trader_addr not in trader_stats:
                trader_stats[trader_addr] = {
                    "bought_usd": 0,
                    "sold_usd": 0,
                    "trade_count": 0,
                }

            volume = float(attrs.get("volume_in_usd", 0) or 0)
            kind = attrs.get("kind", "").lower()

            if kind == "buy":
                trader_stats[trader_addr]["bought_usd"] += volume
            else:
                trader_stats[trader_addr]["sold_usd"] += volume
            trader_stats[trader_addr]["trade_count"] += 1

        # Build top traders list (sorted by total volume)
        sorted_traders = sorted(
            trader_stats.items(),
            key=lambda x: x[1]["bought_usd"] + x[1]["sold_usd"],
            reverse=True
        )[:50]  # Top 50 by volume

        top_traders = []
        for i, (address, stats) in enumerate(sorted_traders):
            bought = stats["bought_usd"]
            sold = stats["sold_usd"]
            pnl = sold - bought  # Simplified PnL (sell - buy)

            top_traders.append(TopTrader(
                rank=i + 1,
                address=address,
                address_label=None,
                bought_usd=round(bought, 2),
                sold_usd=round(sold, 2),
                pnl_usd=round(pnl, 2),
                pnl_percentage=round((pnl / bought) * 100, 2) if bought > 0 else 0,
                trade_count=stats["trade_count"],
                is_profitable=pnl > 0,
                explorer_url=f"{network_info['explorer']}/{address}",
            ))

        # Process recent trades
        recent_trades = []
        for trade in trades_list[:100]:  # Last 100 trades
            attrs = trade.get("attributes", {})

            # Determine trade type
            trade_type = "buy" if attrs.get("kind", "").lower() == "buy" else "sell"

            # Parse timestamp
            ts = attrs.get("block_timestamp")
            if ts:
                if isinstance(ts, (int, float)):
                    ts = ts / 1000 if ts > 1e12 else ts
                    timestamp = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
                else:
                    timestamp = str(ts)
            else:
                timestamp = datetime.now(timezone.utc).isoformat()

            trader_addr = attrs.get("tx_from_address", "")

            recent_trades.append(RecentTrade(
                timestamp=timestamp,
                type=trade_type,
                amount_token=float(attrs.get("volume_in_usd", 0) or 0) / max(float(attrs.get("price_to_in_usd", 1) or 1), 0.0001),
                amount_usd=float(attrs.get("volume_in_usd", 0) or 0),
                price_usd=float(attrs.get("price_to_in_usd", 0) or 0),
                trader_address=trader_addr,
                tx_hash=attrs.get("tx_hash"),
                explorer_url=f"{network_info['explorer']}/{trader_addr}",
            ))

        # Calculate metrics
        metrics = calculate_smart_money_metrics(top_traders, recent_trades)

        # Build token info
        token_info = TokenInfo(
            name=token_attrs.get("name", "Unknown"),
            symbol=token_attrs.get("symbol", "???").upper(),
            address=token_address,
            network=network,
            network_name=network_info["name"],
            price_usd=float(token_attrs.get("price_usd", 0) or 0),
        )

        return SmartMoneyResponse(
            token=token_info,
            top_traders=top_traders,
            recent_trades=recent_trades,
            metrics=metrics,
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail="Token not found on this network")
        raise HTTPException(status_code=500, detail=f"CoinGecko API error: {e.response.status_code}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch smart money data: {str(e)}")


@router.get("/traders/{network}/{token_address}", response_model=List[TopTrader])
async def get_top_traders(network: str, token_address: str, limit: int = 50):
    """
    Get top traders only (lightweight endpoint).
    Derived from recent trades data.

    - **network**: Blockchain network
    - **token_address**: Token contract address
    - **limit**: Number of traders to return (max 50)
    """
    if network not in NETWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported network")

    network_info = NETWORKS[network]

    try:
        trades_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/trades")
        trades_list = trades_data.get("data", [])

        # Aggregate trades by trader address
        trader_stats = {}
        for trade in trades_list:
            attrs = trade.get("attributes", {})
            trader_addr = attrs.get("tx_from_address", "")
            if not trader_addr:
                continue

            if trader_addr not in trader_stats:
                trader_stats[trader_addr] = {
                    "bought_usd": 0,
                    "sold_usd": 0,
                    "trade_count": 0,
                }

            volume = float(attrs.get("volume_in_usd", 0) or 0)
            kind = attrs.get("kind", "").lower()

            if kind == "buy":
                trader_stats[trader_addr]["bought_usd"] += volume
            else:
                trader_stats[trader_addr]["sold_usd"] += volume
            trader_stats[trader_addr]["trade_count"] += 1

        # Build sorted traders list
        sorted_traders = sorted(
            trader_stats.items(),
            key=lambda x: x[1]["bought_usd"] + x[1]["sold_usd"],
            reverse=True
        )[:min(limit, 50)]

        top_traders = []
        for i, (address, stats) in enumerate(sorted_traders):
            bought = stats["bought_usd"]
            sold = stats["sold_usd"]
            pnl = sold - bought

            top_traders.append(TopTrader(
                rank=i + 1,
                address=address,
                address_label=None,
                bought_usd=round(bought, 2),
                sold_usd=round(sold, 2),
                pnl_usd=round(pnl, 2),
                pnl_percentage=round((pnl / bought) * 100, 2) if bought > 0 else 0,
                trade_count=stats["trade_count"],
                is_profitable=pnl > 0,
                explorer_url=f"{network_info['explorer']}/{address}",
            ))

        return top_traders

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch top traders: {str(e)}")


@router.get("/trades/{network}/{token_address}", response_model=List[RecentTrade])
async def get_recent_trades(network: str, token_address: str, limit: int = 100):
    """
    Get recent trades only (lightweight endpoint).
    Returns the last 300 trades in the past 24 hours.
    """
    if network not in NETWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported network")

    network_info = NETWORKS[network]

    try:
        trades_data = await coingecko_onchain(f"/networks/{network}/tokens/{token_address}/trades")
        trades_list = trades_data.get("data", [])

        recent_trades = []
        for trade in trades_list[:min(limit, 300)]:
            attrs = trade.get("attributes", {})
            trade_type = "buy" if attrs.get("kind", "").lower() == "buy" else "sell"

            ts = attrs.get("block_timestamp")
            if ts:
                if isinstance(ts, (int, float)):
                    ts = ts / 1000 if ts > 1e12 else ts
                    timestamp = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
                else:
                    timestamp = str(ts)
            else:
                timestamp = datetime.now(timezone.utc).isoformat()

            trader_addr = attrs.get("tx_from_address", "")

            recent_trades.append(RecentTrade(
                timestamp=timestamp,
                type=trade_type,
                amount_token=float(attrs.get("volume_in_usd", 0) or 0) / max(float(attrs.get("price_to_in_usd", 1) or 1), 0.0001),
                amount_usd=float(attrs.get("volume_in_usd", 0) or 0),
                price_usd=float(attrs.get("price_to_in_usd", 0) or 0),
                trader_address=trader_addr,
                tx_hash=attrs.get("tx_hash"),
                explorer_url=f"{network_info['explorer']}/{trader_addr}",
            ))

        return recent_trades

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch trades: {str(e)}")
