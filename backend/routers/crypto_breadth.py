"""Crypto Breadth50 - Percentage of top 250 tokens above their 50-day EMA.

On-demand updates: Checks if data is stale, computes new values if needed.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from logging_config import get_logger
import pandas as pd
import numpy as np
import os
import time

log = get_logger("crypto_breadth")

router = APIRouter()

CSV_FILENAME = "crypto_breadth_results.csv"
LOOKBACK_DAYS = 100  # Days of price data needed for EMA50

# In-memory cache
_breadth_cache: Optional[pd.DataFrame] = None
_cache_date: Optional[str] = None

# Tokens to exclude (stablecoins, wrapped tokens)
EXCLUDE_TOKENS = {
    'tether', 'usd-coin', 'dai', 'binance-usd', 'trueusd', 'pax-dollar',
    'frax', 'usdd', 'gemini-dollar', 'first-digital-usd', 'pyusd',
    'wrapped-bitcoin', 'wrapped-steth', 'wrapped-eeth', 'staked-ether',
    'binance-peg-weth', 'bridged-usdc-polygon-pos-bridge'
}

# Zone definitions (0-1 scale)
ZONES = {
    "extremeOversold": {"min": 0.0, "max": 0.2, "color": "#0f5132"},     # 0-20%
    "oversold": {"min": 0.2, "max": 0.4, "color": "#198754"},            # 20-40%
    "neutral": {"min": 0.4, "max": 0.6, "color": "#c4a000"},             # 40-60%
    "overbought": {"min": 0.6, "max": 0.8, "color": "#fd7e14"},          # 60-80%
    "extremeOverbought": {"min": 0.8, "max": 1.0, "color": "#dc3545"},   # 80-100%
}


class BreadthDataPoint(BaseModel):
    date: str
    breadth50: float
    price: float


class CryptoBreadthResponse(BaseModel):
    data: List[BreadthDataPoint]
    current_breadth50: float
    current_btc_price: float
    tokens_tracked: int
    tokens_above_ema: int
    current_zone: str
    zone_color: str
    last_updated: str


def load_breadth_data() -> pd.DataFrame:
    """Load pre-computed breadth data from CSV."""
    paths_to_try = [
        CSV_FILENAME,
        os.path.join("backend", CSV_FILENAME),
        os.path.join(os.path.dirname(__file__), "..", CSV_FILENAME),
    ]

    for path in paths_to_try:
        if os.path.exists(path):
            log.info(f"Loading breadth data from: {path}")
            df = pd.read_csv(path)
            df['date'] = pd.to_datetime(df['date'])
            return df

    raise FileNotFoundError(f"Could not find {CSV_FILENAME} in any expected location")


def get_zone(breadth: float) -> tuple:
    """Return zone name and color for breadth value."""
    for name, limits in ZONES.items():
        if limits["min"] <= breadth < limits["max"]:
            return format_zone_name(name), limits["color"]
    # Handle edge case of exactly 1.0
    return "Extreme Overbought", ZONES["extremeOverbought"]["color"]


def format_zone_name(zone_key: str) -> str:
    """Convert camelCase zone key to display name."""
    if zone_key == "extremeOversold":
        return "Extreme Oversold"
    elif zone_key == "oversold":
        return "Oversold"
    elif zone_key == "neutral":
        return "Neutral"
    elif zone_key == "overbought":
        return "Overbought"
    elif zone_key == "extremeOverbought":
        return "Extreme Overbought"
    return zone_key


def calculate_ema50(prices: pd.Series) -> pd.Series:
    """Calculate 50-day Exponential Moving Average."""
    return prices.ewm(span=50, adjust=False).mean()


def get_top_250_tokens(db) -> list:
    """Fetch current top 250 tokens by market cap."""
    coins = db.get_top_coins_list(250)
    if not coins:
        return []
    return [c for c in coins if c["id"] not in EXCLUDE_TOKENS]


def fetch_recent_prices(coin_id: str, db, days: int = LOOKBACK_DAYS) -> pd.DataFrame:
    """Fetch recent price data for a coin (last N days only)."""
    from_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    to_ts = int(datetime.now(timezone.utc).timestamp())

    try:
        df = db.get_coin_historical_prices(coin_id, from_ts, to_ts)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
        return df
    except Exception:
        return pd.DataFrame()


def compute_today_breadth(existing_df: pd.DataFrame) -> pd.DataFrame:
    """Compute breadth for today and append to existing data."""
    global _breadth_cache

    from coingecko_client import get_db
    db = get_db()

    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_str = today.strftime('%Y-%m-%d')

    log.info(f"Computing breadth for {today_str}...")

    # Get top 250 tokens
    tokens = get_top_250_tokens(db)
    if not tokens:
        log.warning("Could not fetch top tokens list")
        return existing_df

    log.info(f"Fetching {LOOKBACK_DAYS}-day prices for {len(tokens)} tokens...")

    # Fetch recent prices for each token
    token_data = {}
    btc_price = None

    for i, token in enumerate(tokens):
        coin_id = token["id"]
        if (i + 1) % 50 == 0:
            log.info(f"  Fetched {i + 1}/{len(tokens)} tokens")

        df = fetch_recent_prices(coin_id, db, LOOKBACK_DAYS)
        if not df.empty and len(df) >= 50:
            df['ema50'] = calculate_ema50(df['price'])
            token_data[coin_id] = df.set_index('date')

            if coin_id == "bitcoin" and not df.empty:
                btc_price = df['price'].iloc[-1]

        time.sleep(0.05)  # Rate limiting buffer

    log.info(f"Loaded price data for {len(token_data)} tokens with 50+ days")

    # Calculate breadth for today
    tokens_tracked = 0
    tokens_above_ema = 0

    for coin_id, df in token_data.items():
        df_to_date = df[df.index <= today]
        if len(df_to_date) < 50:
            continue

        current_price = df_to_date['price'].iloc[-1]
        current_ema = df_to_date['ema50'].iloc[-1]

        tokens_tracked += 1
        if current_price > current_ema:
            tokens_above_ema += 1

    breadth50 = tokens_above_ema / tokens_tracked if tokens_tracked > 0 else 0

    # Create new row
    new_row = pd.DataFrame([{
        'date': today_str,
        'breadth50': breadth50,
        'btc_price': btc_price,
        'tokens_tracked': tokens_tracked,
        'tokens_above_ema': tokens_above_ema
    }])

    # Append to existing data
    result = pd.concat([existing_df, new_row], ignore_index=True)
    result['btc_price'] = result['btc_price'].ffill()

    log.info(f"Breadth50 for {today_str}: {breadth50:.1%} ({tokens_above_ema}/{tokens_tracked})")

    return result


def get_breadth_data_with_update() -> pd.DataFrame:
    """Load breadth data, update if stale."""
    global _breadth_cache, _cache_date

    today_str = datetime.now(timezone.utc).strftime('%Y-%m-%d')

    # Return from cache if fresh
    if _breadth_cache is not None and _cache_date == today_str:
        return _breadth_cache

    # Load from CSV
    df = load_breadth_data()
    df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')

    # Check if stale
    last_date = df['date'].iloc[-1]

    if last_date < today_str:
        log.info(f"Breadth data stale (last: {last_date}, today: {today_str}). Updating...")
        df['date'] = pd.to_datetime(df['date'])
        df = compute_today_breadth(df)
        df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')

    # Cache result
    _breadth_cache = df
    _cache_date = today_str

    return df


@router.get("/data", response_model=CryptoBreadthResponse)
async def get_crypto_breadth_data(days: int = 365):
    """
    Get Breadth50 indicator data with on-demand updates.

    Args:
        days: Number of days of historical data to return (default: 365)

    Returns:
        CryptoBreadthResponse with time series data and current status
    """
    try:
        df = get_breadth_data_with_update()
    except FileNotFoundError as e:
        log.error(f"Breadth data not found: {e}")
        raise HTTPException(
            status_code=503,
            detail="Breadth data not yet available. CSV file missing."
        )

    # Sort by date and filter to requested days
    df = df.sort_values('date')
    if days < len(df):
        df = df.tail(days)

    # Get latest values
    latest = df.iloc[-1]
    zone_name, zone_color = get_zone(latest['breadth50'])

    # Build response data
    data = []
    for _, row in df.iterrows():
        data.append(BreadthDataPoint(
            date=row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date']),
            breadth50=round(float(row['breadth50']), 4),
            price=round(float(row['btc_price']), 2) if pd.notna(row['btc_price']) else 0.0
        ))

    # Use the actual date from the data, not current time
    latest_date = latest['date']
    if hasattr(latest_date, 'isoformat'):
        last_updated_str = latest_date.isoformat()
    else:
        last_updated_str = str(latest_date)

    return CryptoBreadthResponse(
        data=data,
        current_breadth50=round(float(latest['breadth50']), 4),
        current_btc_price=round(float(latest['btc_price']), 2) if pd.notna(latest['btc_price']) else 0.0,
        tokens_tracked=int(latest['tokens_tracked']),
        tokens_above_ema=int(latest['tokens_above_ema']),
        current_zone=zone_name,
        zone_color=zone_color,
        last_updated=last_updated_str
    )
