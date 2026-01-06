"""Bitcoin Treasury Tracker - Institutional holdings from CoinGecko Public Treasury API."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import requests
import os
from cache import cached
from logging_config import get_logger

log = get_logger("treasury")

router = APIRouter()

API_URL = "https://pro-api.coingecko.com/api/v3"
API_KEY = os.getenv("COINGECKO_API_KEY", "")

# Entity configurations
ENTITIES = {
    "strategy": {"name": "Strategy (MSTR)", "color": "#4ecdc4"},
    "united-states": {"name": "US Government", "color": "#a855f7"},
}


# ─────────────────────────────────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────────────────────────────────

class HoldingDataPoint(BaseModel):
    timestamp: int
    holdings: float
    holdings_usd: float


class TransactionDataPoint(BaseModel):
    date: int
    type: str  # "buy" or "sell"
    amount: float
    value_usd: float
    holding_balance: float
    avg_entry_usd: float


class EntityTreasuryResponse(BaseModel):
    entity_id: str
    entity_name: str
    color: str
    current_holdings: float
    current_value_usd: float
    avg_entry_price: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    holdings_history: List[HoldingDataPoint]
    transactions: List[TransactionDataPoint]
    last_updated: str


class CombinedTreasuryResponse(BaseModel):
    btc_price: float
    entities: List[EntityTreasuryResponse]
    last_updated: str


# ─────────────────────────────────────────────────────────────────────────
# API Helpers
# ─────────────────────────────────────────────────────────────────────────

def _api_call(endpoint: str, params: dict = None) -> Any:
    """Make authenticated API call to CoinGecko Pro."""
    headers = {"x-cg-pro-api-key": API_KEY} if API_KEY else {}
    try:
        r = requests.get(f"{API_URL}{endpoint}", params=params or {}, headers=headers, timeout=30)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        log.error(f"API call failed: {endpoint} - {e}")
        raise HTTPException(status_code=502, detail=f"CoinGecko API error: {str(e)}")


def get_btc_price() -> float:
    """Get current BTC price."""
    try:
        data = _api_call("/simple/price", {"ids": "bitcoin", "vs_currencies": "usd"})
        return data.get("bitcoin", {}).get("usd", 0)
    except Exception:
        return 0


def fetch_holdings_chart(entity_id: str, days: str = "max") -> Dict[str, List]:
    """Fetch historical holdings chart for an entity."""
    data = _api_call(
        f"/public_treasury/{entity_id}/bitcoin/holding_chart",
        {"days": days, "include_empty_intervals": "true"}
    )
    return data


def fetch_transactions(entity_id: str, per_page: int = 250) -> List[Dict]:
    """Fetch transaction history for an entity."""
    data = _api_call(
        f"/public_treasury/{entity_id}/transaction_history",
        {"per_page": per_page, "order": "date_desc", "coin_ids": "bitcoin"}
    )
    return data.get("transactions", [])


# ─────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────

@router.get("/entities")
async def get_entities():
    """Get list of available treasury entities."""
    return [
        {"id": entity_id, "name": config["name"], "color": config["color"]}
        for entity_id, config in ENTITIES.items()
    ]


@router.get("/data", response_model=EntityTreasuryResponse)
@cached(ttl=300, key_prefix="treasury_entity")
async def get_entity_treasury(
    entity: str = Query(default="strategy", description="Entity ID: strategy, united-states")
):
    """Get treasury data for a single entity."""
    if entity not in ENTITIES:
        raise HTTPException(status_code=400, detail=f"Unknown entity: {entity}. Valid: {list(ENTITIES.keys())}")

    entity_config = ENTITIES[entity]
    btc_price = get_btc_price()

    # Fetch holdings history
    holdings_data = fetch_holdings_chart(entity, days="max")
    holdings_history = []

    if holdings_data.get("holdings") and holdings_data.get("holding_value_in_usd"):
        holdings_list = holdings_data["holdings"]
        value_list = holdings_data["holding_value_in_usd"]

        # Create a map of timestamp -> value for joining
        value_map = {int(v[0]): v[1] for v in value_list}

        for h in holdings_list:
            ts = int(h[0])
            holdings_history.append(HoldingDataPoint(
                timestamp=ts,
                holdings=h[1],
                holdings_usd=value_map.get(ts, h[1] * btc_price)
            ))

    # Fetch transactions
    tx_data = fetch_transactions(entity)
    transactions = []

    for tx in tx_data:
        transactions.append(TransactionDataPoint(
            date=tx.get("date", 0),
            type=tx.get("type", "buy"),
            amount=tx.get("holding_net_change", 0),
            value_usd=tx.get("transaction_value_usd", 0),
            holding_balance=tx.get("holding_balance", 0),
            avg_entry_usd=tx.get("average_entry_value_usd", 0)
        ))

    # Calculate current stats from latest transaction
    current_holdings = 0
    current_value_usd = 0
    avg_entry_price = 0

    if transactions:
        latest = transactions[0]  # Most recent (date_desc order)
        current_holdings = latest.holding_balance
        avg_entry_price = latest.avg_entry_usd
        current_value_usd = current_holdings * btc_price
    elif holdings_history:
        latest = holdings_history[-1]
        current_holdings = latest.holdings
        current_value_usd = latest.holdings_usd

    # Calculate unrealized P&L
    unrealized_pnl = 0
    unrealized_pnl_pct = 0
    if avg_entry_price > 0 and current_holdings > 0:
        cost_basis = current_holdings * avg_entry_price
        unrealized_pnl = current_value_usd - cost_basis
        unrealized_pnl_pct = (unrealized_pnl / cost_basis) * 100

    return EntityTreasuryResponse(
        entity_id=entity,
        entity_name=entity_config["name"],
        color=entity_config["color"],
        current_holdings=current_holdings,
        current_value_usd=current_value_usd,
        avg_entry_price=avg_entry_price,
        unrealized_pnl=unrealized_pnl,
        unrealized_pnl_pct=unrealized_pnl_pct,
        holdings_history=holdings_history,
        transactions=transactions,
        last_updated=datetime.now(timezone.utc).isoformat()
    )


@router.get("/combined", response_model=CombinedTreasuryResponse)
@cached(ttl=300, key_prefix="treasury_combined")
async def get_combined_treasury():
    """Get treasury data for all entities combined."""
    btc_price = get_btc_price()
    entities = []

    for entity_id in ENTITIES.keys():
        try:
            entity_data = await get_entity_treasury(entity=entity_id)
            entities.append(entity_data)
        except Exception as e:
            log.error(f"Failed to fetch {entity_id}: {e}")
            continue

    return CombinedTreasuryResponse(
        btc_price=btc_price,
        entities=entities,
        last_updated=datetime.now(timezone.utc).isoformat()
    )
