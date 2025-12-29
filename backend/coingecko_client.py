"""
CoinGecko API Client with SQLite Caching
=========================================
Centralized client for fetching crypto price data from CoinGecko Pro API.
Implements rate limiting (250 req/min for Basic plan) and local SQLite caching.

Basic Plan Limits:
- Rate limit: 250 requests/minute
- Daily historical data: 2 years max
- Hourly historical data: 2 years max
- 5-Minutely data: 1 day only
- OHLC data: 180 days max

Usage:
    from coingecko_client import CoinGeckoClient
    
    client = CoinGeckoClient()
    prices = client.get_historical_prices("bitcoin", "2023-01-01", "2024-12-31")
"""

import os
import time
import sqlite3
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Optional, List, Dict, Any
from pathlib import Path
from dotenv import load_dotenv

# Load from .env file only if it exists (local development)
# Railway sets env vars directly, so this won't interfere
env_file = Path(__file__).parent.parent / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    # Try current directory too (for when running directly from backend/)
    local_env = Path(__file__).parent / ".env"
    if local_env.exists():
        load_dotenv(local_env)

# CoinGecko API base URLs
PRO_BASE_URL = "https://pro-api.coingecko.com/api/v3"
FREE_BASE_URL = "https://api.coingecko.com/api/v3"

# Default database location (same directory as this file when running in backend)
DEFAULT_DB_PATH = Path(__file__).parent / "coingecko_cache.db"

# ==========================================
# CoinGecko Basic Plan Limits
# ==========================================
# Rate limit: 250 requests/minute
# Daily historical data: 2 years max
# Hourly historical data: 2 years max  
# 5-Minutely data: 1 day only
# OHLC data: 180 days max
# ==========================================
BASIC_PLAN_DAILY_YEARS = 2  # Max years of daily data
BASIC_PLAN_OHLC_DAYS = 180  # Max days for OHLC endpoint

# Coin ID mapping (symbols to CoinGecko IDs)
COIN_ID_MAP = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "XRP": "ripple",
    "BNB": "binancecoin",
    "DOGE": "dogecoin",
    "ADA": "cardano",
    "LINK": "chainlink",
    "HYPE": "hyperliquid",
    "SUI": "sui",
    "GOLD": "pax-gold",  # Gold-backed stablecoin for gold price
    "AVAX": "avalanche-2",
    "DOT": "polkadot",
    "MATIC": "matic-network",
    "LTC": "litecoin",
    "ATOM": "cosmos",
    "UNI": "uniswap",
    "TRX": "tron",
    "NEAR": "near",
    "ICP": "internet-computer",
}

# Reverse mapping
SYMBOL_FROM_ID = {v: k for k, v in COIN_ID_MAP.items()}


class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, max_requests: int = 250, per_seconds: int = 60):
        self.max_requests = max_requests
        self.per_seconds = per_seconds
        self.requests = []
        self.lock = Lock()
    
    def wait_if_needed(self):
        """Wait if we've exceeded the rate limit."""
        with self.lock:
            now = time.time()
            # Remove old requests outside the window
            self.requests = [r for r in self.requests if now - r < self.per_seconds]
            
            if len(self.requests) >= self.max_requests:
                # Wait until the oldest request expires
                sleep_time = self.per_seconds - (now - self.requests[0]) + 0.1
                if sleep_time > 0:
                    print(f"Rate limit reached. Waiting {sleep_time:.1f}s...")
                    time.sleep(sleep_time)
                    # Clear old requests after waiting
                    now = time.time()
                    self.requests = [r for r in self.requests if now - r < self.per_seconds]
            
            self.requests.append(time.time())


class CoinGeckoClient:
    """CoinGecko API client with SQLite caching."""
    
    def __init__(self, db_path: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize the CoinGecko client.
        
        Args:
            db_path: Path to SQLite database. Defaults to backend/coingecko_cache.db
            api_key: CoinGecko API key. Defaults to COINGECKO_API_KEY env var.
                     Supports both Demo and Pro API keys.
        """
        self.api_key = api_key or os.getenv("COINGECKO_API_KEY")
        
        # Check for explicit API type override
        api_type = os.getenv("COINGECKO_API_TYPE", "").upper()
        
        if self.api_key:
            # Determine if it's a Demo or Pro key
            # Demo keys typically start with "CG-" and Pro keys don't
            # But allow explicit override via COINGECKO_API_TYPE env var
            if api_type == "PRO":
                self.base_url = PRO_BASE_URL
                self.header_name = "x-cg-pro-api-key"
                print("CoinGecko: Using Pro API (type=PRO)")
            elif api_type == "DEMO" or self.api_key.startswith("CG-"):
                # Demo API uses the regular URL with demo header
                self.base_url = "https://api.coingecko.com/api/v3"
                self.header_name = "x-cg-demo-api-key"
                print("CoinGecko: Using Demo API")
            else:
                # Default to Pro API for backwards compatibility
                self.base_url = PRO_BASE_URL
                self.header_name = "x-cg-pro-api-key"
                print("CoinGecko: Using Pro API (default)")
            
            self.rate_limiter = RateLimiter(max_requests=250, per_seconds=60)
        else:
            # No API key - use free tier
            self.base_url = FREE_BASE_URL
            self.header_name = None
            self.rate_limiter = RateLimiter(max_requests=10, per_seconds=60)
            print("CoinGecko: Using Free API (no key provided)")
        
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with required tables."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    coin_id TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    price REAL NOT NULL,
                    market_cap REAL,
                    volume REAL,
                    UNIQUE(coin_id, timestamp)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ohlc_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    coin_id TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    UNIQUE(coin_id, timestamp)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sync_status (
                    coin_id TEXT PRIMARY KEY,
                    last_synced_timestamp INTEGER NOT NULL,
                    last_synced_date TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_price_history_coin_timestamp ON price_history(coin_id, timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_ohlc_history_coin_timestamp ON ohlc_history(coin_id, timestamp)")
            conn.commit()
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        """Make a rate-limited request to the CoinGecko API."""
        self.rate_limiter.wait_if_needed()
        
        url = f"{self.base_url}{endpoint}"
        headers = {"Accept": "application/json"}
        
        # Add API key header with correct header name for Demo/Pro
        if self.api_key and self.header_name:
            headers[self.header_name] = self.api_key
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"API request failed: {e}")
            raise
    
    def get_coin_id(self, symbol: str) -> str:
        """Convert a symbol (e.g., 'BTC') to CoinGecko ID (e.g., 'bitcoin')."""
        return COIN_ID_MAP.get(symbol.upper(), symbol.lower())
    
    def get_symbol(self, coin_id: str) -> str:
        """Convert a CoinGecko ID to symbol."""
        return SYMBOL_FROM_ID.get(coin_id, coin_id.upper())
    
    def fetch_historical_prices(self, coin_id: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Fetch historical price data from CoinGecko API.
        
        Args:
            coin_id: CoinGecko coin ID (e.g., 'bitcoin')
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            
        Returns:
            DataFrame with columns: timestamp, price, market_cap, volume
        """
        # Convert date strings to Unix timestamps (required by CoinGecko API)
        start_dt = datetime.strptime(start_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        
        params = {
            "vs_currency": "usd",
            "from": int(start_dt.timestamp()),
            "to": int(end_dt.timestamp()),
        }
        
        print(f"  Fetching {coin_id} from {start_date} to {end_date}...")
        data = self._make_request(f"/coins/{coin_id}/market_chart/range", params)
        
        if not data or "prices" not in data:
            return pd.DataFrame()
        
        prices = data.get("prices", [])
        market_caps = data.get("market_caps", [])
        volumes = data.get("total_volumes", [])
        
        # Convert to DataFrame
        df = pd.DataFrame(prices, columns=["timestamp", "price"])
        df["timestamp"] = df["timestamp"] // 1000  # Convert ms to seconds
        
        # Add market cap and volume if available
        if market_caps:
            mc_df = pd.DataFrame(market_caps, columns=["ts", "market_cap"])
            mc_df["ts"] = mc_df["ts"] // 1000
            df = df.merge(mc_df, left_on="timestamp", right_on="ts", how="left").drop("ts", axis=1)
        else:
            df["market_cap"] = np.nan
        
        if volumes:
            vol_df = pd.DataFrame(volumes, columns=["ts", "volume"])
            vol_df["ts"] = vol_df["ts"] // 1000
            df = df.merge(vol_df, left_on="timestamp", right_on="ts", how="left").drop("ts", axis=1)
        else:
            df["volume"] = np.nan
        
        return df
    
    def _save_prices_to_db(self, coin_id: str, df: pd.DataFrame):
        """Save price data to SQLite database."""
        if df.empty:
            return
        
        with sqlite3.connect(self.db_path) as conn:
            for _, row in df.iterrows():
                try:
                    conn.execute("""
                        INSERT OR REPLACE INTO price_history (coin_id, timestamp, price, market_cap, volume)
                        VALUES (?, ?, ?, ?, ?)
                    """, (coin_id, int(row["timestamp"]), row["price"], 
                          row.get("market_cap"), row.get("volume")))
                except sqlite3.Error as e:
                    print(f"DB error: {e}")
            
            # Update sync status
            latest_ts = int(df["timestamp"].max())
            latest_date = datetime.fromtimestamp(latest_ts, tz=timezone.utc).strftime("%Y-%m-%d")
            conn.execute("""
                INSERT OR REPLACE INTO sync_status (coin_id, last_synced_timestamp, last_synced_date)
                VALUES (?, ?, ?)
            """, (coin_id, latest_ts, latest_date))
            conn.commit()
    
    def _get_prices_from_db(self, coin_id: str, start_ts: int, end_ts: int) -> pd.DataFrame:
        """Get cached price data from SQLite database."""
        with sqlite3.connect(self.db_path) as conn:
            query = """
                SELECT timestamp, price, market_cap, volume 
                FROM price_history 
                WHERE coin_id = ? AND timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp
            """
            df = pd.read_sql_query(query, conn, params=(coin_id, start_ts, end_ts))
        return df
    
    def _get_last_sync_date(self, coin_id: str) -> Optional[str]:
        """Get the last sync date for a coin."""
        with sqlite3.connect(self.db_path) as conn:
            result = conn.execute(
                "SELECT last_synced_date FROM sync_status WHERE coin_id = ?",
                (coin_id,)
            ).fetchone()
        return result[0] if result else None
    
    def get_historical_prices(self, coin_id: str, start_date: str, end_date: str, 
                              force_refresh: bool = False) -> pd.DataFrame:
        """
        Get historical price data, using cache when available.
        
        Args:
            coin_id: CoinGecko coin ID (e.g., 'bitcoin') or symbol (e.g., 'BTC')
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            force_refresh: If True, ignore cache and fetch from API
            
        Returns:
            DataFrame with columns: timestamp, price, market_cap, volume
            Index is datetime
        """
        # Convert symbol to coin_id if needed
        if coin_id.upper() in COIN_ID_MAP:
            coin_id = COIN_ID_MAP[coin_id.upper()]
        
        start_dt = datetime.strptime(start_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        start_ts = int(start_dt.timestamp())
        end_ts = int(end_dt.timestamp())
        
        if not force_refresh:
            # Try to get from cache first
            cached_df = self._get_prices_from_db(coin_id, start_ts, end_ts)
            
            if not cached_df.empty:
                # Check if we have enough data
                cached_start = cached_df["timestamp"].min()
                cached_end = cached_df["timestamp"].max()
                
                # If cache covers the requested range (with 1-day tolerance)
                if cached_start <= start_ts + 86400 and cached_end >= end_ts - 86400:
                    cached_df["date"] = pd.to_datetime(cached_df["timestamp"], unit="s", utc=True)
                    cached_df.set_index("date", inplace=True)
                    cached_df.index = cached_df.index.tz_localize(None)
                    return cached_df
        
        # Fetch from API
        df = self.fetch_historical_prices(coin_id, start_date, end_date)
        
        if not df.empty:
            self._save_prices_to_db(coin_id, df)
            df["date"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
            df.set_index("date", inplace=True)
            df.index = df.index.tz_localize(None)
        
        return df
    
    def get_ohlc_data(self, coin_id: str, days: int = 180) -> pd.DataFrame:
        """
        Get OHLC (candlestick) data for a coin.
        
        Args:
            coin_id: CoinGecko coin ID or symbol
            days: Number of days (max 180 for Basic plan)
            
        Returns:
            DataFrame with columns: timestamp, open, high, low, close
        """
        if coin_id.upper() in COIN_ID_MAP:
            coin_id = COIN_ID_MAP[coin_id.upper()]
        
        params = {
            "vs_currency": "usd",
            "days": min(days, 180)  # Basic plan limit
        }
        
        print(f"  Fetching OHLC for {coin_id} ({days} days)...")
        data = self._make_request(f"/coins/{coin_id}/ohlc", params)
        
        if not data:
            return pd.DataFrame()
        
        # Data format: [[timestamp, open, high, low, close], ...]
        df = pd.DataFrame(data, columns=["timestamp", "open", "high", "low", "close"])
        df["timestamp"] = df["timestamp"] // 1000  # Convert ms to seconds
        df["date"] = pd.to_datetime(df["timestamp"], unit="s", utc=True)
        df.set_index("date", inplace=True)
        df.index = df.index.tz_localize(None)
        
        return df
    
    def get_current_price(self, coin_ids: List[str]) -> Dict[str, float]:
        """
        Get current prices for multiple coins.
        
        Args:
            coin_ids: List of CoinGecko coin IDs or symbols
            
        Returns:
            Dict mapping coin_id to current USD price
        """
        # Convert symbols to IDs
        ids = [COIN_ID_MAP.get(c.upper(), c.lower()) for c in coin_ids]
        
        params = {
            "ids": ",".join(ids),
            "vs_currencies": "usd"
        }
        
        data = self._make_request("/simple/price", params)
        
        return {k: v.get("usd", 0) for k, v in data.items()} if data else {}
    
    def get_top_coins(self, n: int = 50) -> List[Dict]:
        """
        Get top N coins by market cap.
        
        Args:
            n: Number of coins to fetch
            
        Returns:
            List of coin data dicts with id, symbol, name, current_price, market_cap
        """
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": n,
            "page": 1,
            "sparkline": False
        }
        
        print(f"Fetching top {n} coins by market cap...")
        data = self._make_request("/coins/markets", params)
        
        return data if data else []
    
    def sync_coin(self, coin_id: str, years_back: int = BASIC_PLAN_DAILY_YEARS) -> bool:
        """
        Sync historical data for a coin.
        
        Args:
            coin_id: CoinGecko coin ID or symbol
            years_back: Number of years of historical data to fetch
            
        Returns:
            True if sync was successful
        """
        if coin_id.upper() in COIN_ID_MAP:
            coin_id = COIN_ID_MAP[coin_id.upper()]
        
        # Check last sync date
        last_sync = self._get_last_sync_date(coin_id)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        if last_sync:
            # Only fetch new data since last sync
            start_date = last_sync
        else:
            # Initial sync - fetch full history
            start_date = (datetime.now(timezone.utc) - timedelta(days=365 * years_back)).strftime("%Y-%m-%d")
        
        if start_date >= today:
            print(f"  {coin_id}: Already up to date")
            return True
        
        try:
            df = self.fetch_historical_prices(coin_id, start_date, today)
            if not df.empty:
                self._save_prices_to_db(coin_id, df)
                print(f"  {coin_id}: Synced {len(df)} data points")
            return True
        except Exception as e:
            print(f"  {coin_id}: Sync failed - {e}")
            return False
    
    def sync_all_coins(self, coin_ids: Optional[List[str]] = None, years_back: int = BASIC_PLAN_DAILY_YEARS) -> Dict[str, bool]:
        """
        Sync historical data for all tracked coins.
        
        Args:
            coin_ids: List of coin IDs to sync. If None, syncs all in COIN_ID_MAP
            years_back: Number of years of historical data
            
        Returns:
            Dict mapping coin_id to success status
        """
        if coin_ids is None:
            coin_ids = list(COIN_ID_MAP.values())
        else:
            coin_ids = [COIN_ID_MAP.get(c.upper(), c.lower()) for c in coin_ids]
        
        print(f"Syncing {len(coin_ids)} coins...")
        results = {}
        
        for coin_id in coin_ids:
            results[coin_id] = self.sync_coin(coin_id, years_back)
        
        success = sum(results.values())
        print(f"Sync complete: {success}/{len(coin_ids)} successful")
        
        return results
    
    def get_btc_price_history(self, days: int = 1500) -> pd.DataFrame:
        """
        Convenience method to get BTC price history.
        
        Args:
            days: Number of days of history
            
        Returns:
            DataFrame with OHLCV-like data (Close, Volume columns for compatibility)
        """
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        
        df = self.get_historical_prices("bitcoin", start_date, end_date)
        
        if not df.empty:
            # Rename for compatibility with existing code
            df = df.rename(columns={"price": "Close", "volume": "Volume"})
        
        return df
    
    def get_multi_coin_prices(self, coin_ids: List[str], start_date: str, end_date: str) -> pd.DataFrame:
        """
        Get historical prices for multiple coins, merged into a single DataFrame.
        
        Args:
            coin_ids: List of CoinGecko coin IDs or symbols
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            
        Returns:
            DataFrame with coin symbols as columns and dates as index
        """
        dfs = {}
        
        for coin_id in coin_ids:
            symbol = self.get_symbol(COIN_ID_MAP.get(coin_id.upper(), coin_id))
            df = self.get_historical_prices(coin_id, start_date, end_date)
            if not df.empty:
                dfs[symbol] = df["price"]
        
        if not dfs:
            return pd.DataFrame()
        
        result = pd.DataFrame(dfs)
        return result


# Singleton instance for convenience
_client_instance = None

def get_client() -> CoinGeckoClient:
    """Get or create a singleton CoinGecko client instance."""
    global _client_instance
    if _client_instance is None:
        _client_instance = CoinGeckoClient()
    return _client_instance


if __name__ == "__main__":
    # Test the client
    print("Testing CoinGecko Client...")
    
    try:
        client = CoinGeckoClient()
        
        # Test fetching BTC price
        print("\n1. Testing BTC price fetch...")
        btc_df = client.get_btc_price_history(days=30)
        print(f"   Got {len(btc_df)} days of BTC data")
        print(f"   Latest price: ${btc_df['Close'].iloc[-1]:,.2f}")
        
        # Test current prices
        print("\n2. Testing current prices...")
        prices = client.get_current_price(["bitcoin", "ethereum"])
        for coin, price in prices.items():
            print(f"   {coin}: ${price:,.2f}")
        
        # Test top coins
        print("\n3. Testing top coins...")
        top = client.get_top_coins(10)
        for i, coin in enumerate(top[:5], 1):
            print(f"   {i}. {coin['symbol'].upper()}: ${coin['current_price']:,.2f}")
        
        print("\n✅ All tests passed!")
        
    except ValueError as e:
        print(f"Error: {e}")
        print("Make sure COINGECKO_API_KEY is set in your .env file")
