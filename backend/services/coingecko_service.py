"""
CoinGecko Service for Backend
=============================
FastAPI-compatible service wrapper for the CoinGecko client.
Provides async-ready functions for backend routers.
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict
import pandas as pd

# Add parent directory (backend/) to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from coingecko_client import CoinGeckoClient, COIN_ID_MAP, get_client


# Cache for current prices (30-second TTL)
_price_cache = {}
_price_cache_time = {}
PRICE_CACHE_TTL = 30  # seconds

# BTC daily cache file path
CACHE_DIR = Path(__file__).parent.parent / "data"
BTC_CACHE_FILE = CACHE_DIR / "btc_daily_cache.json"


def get_coingecko_client() -> CoinGeckoClient:
    """Get or create a CoinGecko client instance."""
    return get_client()


def load_btc_cache() -> Dict[str, float]:
    """Load cached BTC prices from JSON file."""
    if not BTC_CACHE_FILE.exists():
        return {}
    
    try:
        with open(BTC_CACHE_FILE, 'r') as f:
            cache = json.load(f)
        return cache.get('prices', {})
    except Exception as e:
        print(f"Error loading BTC cache: {e}")
        return {}


def get_btc_price_history(days: int = 730) -> pd.DataFrame:
    """
    Get BTC price history from cached daily data.
    
    Uses the same cache file as the DCA engine for consistency.
    Falls back to CoinGecko API if cache is empty or insufficient.
    
    Args:
        days: Number of days of history (max 730 for Basic plan)
        
    Returns:
        DataFrame with columns: Close (index is datetime)
    """
    # Cap at 730 days for Basic plan
    days = min(days, 730)
    
    # Try to load from cache first
    cached_prices = load_btc_cache()
    
    if cached_prices:
        # Determine date range
        today = datetime.now(timezone.utc).date()
        yesterday = today - timedelta(days=1)
        start_date = today - timedelta(days=days)
        
        # Find all dates in range
        all_dates = []
        current = start_date
        while current <= yesterday:
            all_dates.append(current.strftime("%Y-%m-%d"))
            current += timedelta(days=1)
        
        # Filter cached data to requested range
        filtered_prices = {d: p for d, p in cached_prices.items() if d in all_dates}
        
        if len(filtered_prices) >= days * 0.8:  # Allow 20% missing
            # Create DataFrame from cache
            df = pd.DataFrame([
                {'date': pd.to_datetime(d), 'Close': p}
                for d, p in sorted(filtered_prices.items())
            ])
            df.set_index('date', inplace=True)
            print(f"BTC cache: Returning {len(df)} days from cache")
            return df
    
    # Fall back to CoinGecko API (with SQLite cache)
    print("BTC cache: Cache insufficient, falling back to CoinGecko API")
    try:
        client = get_coingecko_client()
        df = client.get_btc_price_history(days=days)
        return df
    except Exception as e:
        print(f"Error fetching BTC price history: {e}")
        return pd.DataFrame()


def get_coin_price_history(coin_id: str, days: int = 730) -> pd.DataFrame:
    """
    Get historical price data for any coin.
    
    Args:
        coin_id: CoinGecko coin ID or symbol (e.g., 'bitcoin' or 'BTC')
        days: Number of days of history
        
    Returns:
        DataFrame with columns: Close, Volume (index is datetime)
    """
    # For BTC, use the optimized cached function
    if coin_id.lower() in ['bitcoin', 'btc']:
        return get_btc_price_history(days)
    
    try:
        client = get_coingecko_client()
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        
        df = client.get_historical_prices(coin_id, start_date, end_date)
        
        if not df.empty:
            df = df.rename(columns={"price": "Close", "volume": "Volume"})
        
        return df
    except Exception as e:
        print(f"Error fetching {coin_id} price history: {e}")
        return pd.DataFrame()


def get_current_price(coin_id: str) -> Optional[float]:
    """
    Get current price for a coin with caching.
    
    Args:
        coin_id: CoinGecko coin ID or symbol
        
    Returns:
        Current USD price or None
    """
    # Normalize to coin ID
    if coin_id.upper() in COIN_ID_MAP:
        coin_id = COIN_ID_MAP[coin_id.upper()]
    
    # Check cache
    now = datetime.now().timestamp()
    if coin_id in _price_cache and (now - _price_cache_time.get(coin_id, 0)) < PRICE_CACHE_TTL:
        return _price_cache[coin_id]
    
    # For BTC, try to get latest from daily cache first
    if coin_id == 'bitcoin':
        cached_prices = load_btc_cache()
        if cached_prices:
            latest_date = max(cached_prices.keys())
            return cached_prices[latest_date]
    
    # Fetch fresh price
    try:
        client = get_coingecko_client()
        prices = client.get_current_price([coin_id])
        price = prices.get(coin_id)
        
        if price:
            _price_cache[coin_id] = price
            _price_cache_time[coin_id] = now
        
        return price
    except Exception as e:
        print(f"Error fetching current price for {coin_id}: {e}")
        return _price_cache.get(coin_id)  # Return stale cache if available


def get_multi_coin_history(coin_ids: List[str], days: int = 730) -> pd.DataFrame:
    """
    Get historical prices for multiple coins.
    
    Args:
        coin_ids: List of coin IDs or symbols
        days: Number of days of history
        
    Returns:
        DataFrame with coin symbols as columns (index is datetime)
    """
    try:
        client = get_coingecko_client()
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        
        return client.get_multi_coin_prices(coin_ids, start_date, end_date)
    except Exception as e:
        print(f"Error fetching multi-coin history: {e}")
        return pd.DataFrame()


def get_top_coins_prices(n: int = 50, days: int = 90) -> pd.DataFrame:
    """
    Get historical prices for top N coins by market cap.
    Useful for crypto breadth calculations.
    
    Args:
        n: Number of top coins
        days: Number of days of history
        
    Returns:
        DataFrame with coin symbols as columns (index is datetime)
    """
    try:
        client = get_coingecko_client()
        
        # Get top coins
        top_coins = client.get_top_coins(n)
        
        # Filter out stablecoins
        stablecoins = {"usdt", "usdc", "busd", "dai", "tusd", "usdp", "usdd", "frax", "fdusd"}
        coin_ids = [c["id"] for c in top_coins if c["symbol"].lower() not in stablecoins]
        
        # Get historical prices
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        
        return client.get_multi_coin_prices(coin_ids, start_date, end_date)
    except Exception as e:
        print(f"Error fetching top coins prices: {e}")
        return pd.DataFrame()


def get_ohlc_data(coin_id: str, days: int = 180) -> pd.DataFrame:
    """
    Get OHLC (candlestick) data for a coin.
    
    Args:
        coin_id: CoinGecko coin ID or symbol
        days: Number of days (max 180 for Basic plan)
        
    Returns:
        DataFrame with columns: open, high, low, close (index is datetime)
    """
    try:
        client = get_coingecko_client()
        return client.get_ohlc_data(coin_id, days)
    except Exception as e:
        print(f"Error fetching OHLC for {coin_id}: {e}")
        return pd.DataFrame()


def get_gold_price_history(days: int = 730) -> pd.DataFrame:
    """
    Get gold price history using PAX Gold token.
    
    Args:
        days: Number of days of history
        
    Returns:
        DataFrame with columns: Close, Volume (index is datetime)
    """
    return get_coin_price_history("pax-gold", days)


# Alias for backward compatibility
def download_btc_data(period: str = "3y") -> pd.DataFrame:
    """
    YFinance-compatible BTC data download.
    
    Args:
        period: Period string like "3y", "1500d", etc.
        
    Returns:
        DataFrame with OHLCV columns
    """
    # Parse period to days
    if period.endswith("y"):
        days = int(period[:-1]) * 365
    elif period.endswith("d"):
        days = int(period[:-1])
    else:
        days = 730  # Default 2 years (max for Basic plan)
    
    df = get_btc_price_history(days)
    
    if not df.empty:
        # Add OHLCV-like columns for compatibility
        df["Open"] = df["Close"]
        df["High"] = df["Close"]
        df["Low"] = df["Close"]
    
    return df
