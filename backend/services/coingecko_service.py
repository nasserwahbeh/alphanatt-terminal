"""
CoinGecko Service for Backend
=============================
FastAPI-compatible service wrapper for the CoinGecko client.
Provides async-ready functions for backend routers.
"""

import os
import sys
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


def get_coingecko_client() -> CoinGeckoClient:
    """Get or create a CoinGecko client instance."""
    return get_client()


def get_btc_price_history(days: int = 1500) -> pd.DataFrame:
    """
    Get BTC price history compatible with yfinance format.
    
    Args:
        days: Number of days of history
        
    Returns:
        DataFrame with columns: Close, Volume (index is datetime)
    """
    try:
        client = get_coingecko_client()
        df = client.get_btc_price_history(days=days)
        return df
    except Exception as e:
        print(f"Error fetching BTC price history: {e}")
        return pd.DataFrame()


def get_coin_price_history(coin_id: str, days: int = 1500) -> pd.DataFrame:
    """
    Get historical price data for any coin.
    
    Args:
        coin_id: CoinGecko coin ID or symbol (e.g., 'bitcoin' or 'BTC')
        days: Number of days of history
        
    Returns:
        DataFrame with columns: Close, Volume (index is datetime)
    """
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


def get_gold_price_history(days: int = 1500) -> pd.DataFrame:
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
        days = 1095  # Default 3 years
    
    df = get_btc_price_history(days)
    
    if not df.empty:
        # Add OHLCV-like columns for compatibility
        df["Open"] = df["Close"]
        df["High"] = df["Close"]
        df["Low"] = df["Close"]
    
    return df
