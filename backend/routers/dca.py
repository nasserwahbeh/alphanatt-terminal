"""
DCA Engine API Router
=====================
Bitcoin DCA with ML-optimized periods.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import numpy as np
import json
import os
import requests
import time

router = APIRouter()

# Cache file for BTC daily data
CACHE_DIR = Path(__file__).parent.parent / "data"
BTC_CACHE_FILE = CACHE_DIR / "btc_daily_cache.json"

# CoinGecko API configuration
PRO_API_URL = "https://pro-api.coingecko.com/api/v3"


class DCASignal(BaseModel):
    """Current DCA signal."""
    zscore: float
    label: str  # "UNDERVALUED", "FAIR VALUE", "OVERVALUED"
    signal_type: str  # "BUY", "SELL", "NONE"
    color: str


class DCAResponse(BaseModel):
    """DCA engine response."""
    current_price: float
    confirmed_date: str
    signal: DCASignal
    zscore_history: List[dict]
    last_updated: str


def get_coingecko_api_key() -> Optional[str]:
    """Get CoinGecko API key from environment."""
    return os.getenv("COINGECKO_API_KEY")


def fetch_btc_price_for_date(date: str) -> Optional[float]:
    """
    Fetch BTC price for a specific date using /coins/{id}/history endpoint.
    
    Args:
        date: Date in YYYY-MM-DD format
        
    Returns:
        USD price at 00:00 UTC or None if failed
    """
    api_key = get_coingecko_api_key()
    if not api_key:
        print("No CoinGecko API key found")
        return None
    
    # Convert YYYY-MM-DD to DD-MM-YYYY (CoinGecko format)
    dt = datetime.strptime(date, "%Y-%m-%d")
    cg_date = dt.strftime("%d-%m-%Y")
    
    headers = {
        "Accept": "application/json",
        "x-cg-pro-api-key": api_key
    }
    
    params = {
        "date": cg_date,
        "localization": "false"
    }
    
    try:
        response = requests.get(
            f"{PRO_API_URL}/coins/bitcoin/history",
            headers=headers,
            params=params,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        if "market_data" in data and "current_price" in data["market_data"]:
            return data["market_data"]["current_price"].get("usd")
        return None
        
    except Exception as e:
        print(f"Error fetching BTC price for {date}: {e}")
        return None


def load_btc_cache() -> Dict[str, float]:
    """Load cached BTC data from file."""
    CACHE_DIR.mkdir(exist_ok=True)
    
    if not BTC_CACHE_FILE.exists():
        return {}
    
    try:
        with open(BTC_CACHE_FILE, 'r') as f:
            cache = json.load(f)
        return cache.get('prices', {})
    except Exception as e:
        print(f"Error loading BTC cache: {e}")
        return {}


def save_btc_cache(prices: Dict[str, float]):
    """Save BTC data to cache file."""
    CACHE_DIR.mkdir(exist_ok=True)
    
    try:
        cache = {
            'last_updated': datetime.now(timezone.utc).isoformat(),
            'prices': prices
        }
        
        with open(BTC_CACHE_FILE, 'w') as f:
            json.dump(cache, f, indent=2)
        
        print(f"Saved {len(prices)} days to BTC cache")
    except Exception as e:
        print(f"Error saving BTC cache: {e}")


def get_bitcoin_data(days: int = 730) -> pd.DataFrame:
    """
    Fetch Bitcoin daily price data using /coins/{id}/history endpoint.
    
    Uses a local cache file to store historical data. Only fetches
    new data from CoinGecko when needed (incremental updates).
    
    Note: CoinGecko Basic plan limits daily data to 2 years (730 days).
    
    Returns:
        DataFrame with columns: Close (index is datetime)
    """
    # Cap at 730 days for Basic plan
    days = min(days, 730)
    
    print(f"DCA: Getting {days} days of BTC data...")
    print(f"DCA: COINGECKO_API_KEY present: {bool(get_coingecko_api_key())}")
    
    # Load existing cache
    cached_prices = load_btc_cache()
    print(f"DCA: Loaded {len(cached_prices)} days from cache")
    
    # Determine date range
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)  # Last confirmed close
    start_date = today - timedelta(days=days)
    
    # Find missing dates
    all_dates = []
    current = start_date
    while current <= yesterday:
        all_dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)
    
    missing_dates = [d for d in all_dates if d not in cached_prices]
    print(f"DCA: Need to fetch {len(missing_dates)} missing days")
    
    # Fetch missing dates (with rate limiting)
    if missing_dates:
        # Limit to fetching 30 days per request to avoid timeouts
        # For initial sync, this might take multiple calls
        fetch_limit = 30
        dates_to_fetch = missing_dates[:fetch_limit]
        
        print(f"DCA: Fetching {len(dates_to_fetch)} dates from CoinGecko...")
        
        for date in dates_to_fetch:
            price = fetch_btc_price_for_date(date)
            if price is not None:
                cached_prices[date] = price
                print(f"  {date}: ${price:,.2f}")
            
            # Rate limiting - CoinGecko allows ~30 calls/min on basic plan
            time.sleep(2.1)
        
        # Save updated cache
        save_btc_cache(cached_prices)
    
    # Filter to requested date range and convert to DataFrame
    filtered_prices = {d: p for d, p in cached_prices.items() if d in all_dates}
    
    if not filtered_prices:
        raise HTTPException(status_code=500, detail="No BTC data available")
    
    # Create DataFrame
    df = pd.DataFrame([
        {'date': pd.to_datetime(d), 'Close': p}
        for d, p in sorted(filtered_prices.items())
    ])
    df.set_index('date', inplace=True)
    
    print(f"DCA: Returning {len(df)} daily data points")
    return df


def calculate_zscore(df: pd.DataFrame) -> pd.Series:
    """
    Calculate composite Z-score from multiple valuation models.
    Simplified version using moving averages.
    """
    close = df['Close']
    
    # Model 1: Price vs 200-day SMA
    sma_200 = close.rolling(200, min_periods=100).mean()
    z1 = (close - sma_200) / close.rolling(200, min_periods=100).std()
    
    # Model 2: Price vs 50-day SMA
    sma_50 = close.rolling(50, min_periods=25).mean()
    z2 = (close - sma_50) / close.rolling(50, min_periods=25).std()
    
    # Model 3: Log price deviation from trend
    log_close = np.log(close)
    log_trend = log_close.rolling(365, min_periods=180).mean()
    z3 = (log_close - log_trend) / log_close.rolling(365, min_periods=180).std()
    
    # Composite (average of all z-scores)
    zscore = (z1 + z2 + z3) / 3
    
    return zscore.fillna(0)


def get_signal_from_zscore(z: float) -> DCASignal:
    """Convert Z-score to signal."""
    if z <= -1.5:
        return DCASignal(
            zscore=round(z, 2),
            label="UNDERVALUED",
            signal_type="BUY",
            color="#4ecdc4",  # turquoise
        )
    elif z >= 1.5:
        return DCASignal(
            zscore=round(z, 2),
            label="OVERVALUED",
            signal_type="SELL",
            color="#f97316",  # orange
        )
    else:
        return DCASignal(
            zscore=round(z, 2),
            label="FAIR VALUE",
            signal_type="NONE",
            color="#64748b",  # gray
        )


@router.get("/data", response_model=DCAResponse)
async def get_dca_data():
    """Get DCA engine data."""
    
    # Use 730 days (2 years) - CoinGecko Basic plan limit
    df = get_bitcoin_data(730)
    zscore = calculate_zscore(df)
    
    # Current values (use confirmed close - yesterday)
    current_price = float(df['Close'].iloc[-1])
    current_zscore = float(zscore.iloc[-1])
    confirmed_date = df.index[-1].strftime('%Y-%m-%d')
    
    signal = get_signal_from_zscore(current_zscore)
    
    # Build Z-score history - include ALL daily data points
    zscore_history = []
    for i in range(len(zscore)):
        if pd.notna(zscore.iloc[i]) and pd.notna(df['Close'].iloc[i]):
            zscore_history.append({
                "date": df.index[i].strftime('%Y-%m-%d'),
                "zscore": round(float(zscore.iloc[i]), 3),
                "price": round(float(df['Close'].iloc[i]), 2),
            })
    
    return DCAResponse(
        current_price=round(current_price, 2),
        confirmed_date=confirmed_date,
        signal=signal,
        zscore_history=zscore_history,
        last_updated=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/signal")
async def get_current_dca_signal():
    """Get just the current DCA signal."""
    df = get_bitcoin_data(400)
    zscore = calculate_zscore(df)
    
    current_zscore = float(zscore.iloc[-1])
    signal = get_signal_from_zscore(current_zscore)
    
    return {
        "zscore": signal.zscore,
        "label": signal.label,
        "signal_type": signal.signal_type,
        "price": round(float(df['Close'].iloc[-1]), 2),
    }


@router.get("/sync")
async def sync_btc_data():
    """
    Manually trigger a sync of BTC data from CoinGecko.
    Use this to populate the cache initially or to catch up on missing data.
    """
    # Load existing cache
    cached_prices = load_btc_cache()
    
    # Determine date range
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    start_date = today - timedelta(days=730)
    
    # Find missing dates
    all_dates = []
    current = start_date
    while current <= yesterday:
        all_dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)
    
    missing_dates = [d for d in all_dates if d not in cached_prices]
    
    # Fetch missing dates (limit to prevent timeout)
    fetch_limit = 50
    dates_to_fetch = missing_dates[:fetch_limit]
    fetched = 0
    
    for date in dates_to_fetch:
        price = fetch_btc_price_for_date(date)
        if price is not None:
            cached_prices[date] = price
            fetched += 1
        time.sleep(2.1)  # Rate limit
    
    # Save updated cache
    save_btc_cache(cached_prices)
    
    return {
        "total_cached": len(cached_prices),
        "total_needed": len(all_dates),
        "missing_before_sync": len(missing_dates),
        "fetched_this_sync": fetched,
        "remaining": len(missing_dates) - fetched,
        "message": f"Call this endpoint again to continue syncing" if len(missing_dates) > fetched else "Sync complete!"
    }
