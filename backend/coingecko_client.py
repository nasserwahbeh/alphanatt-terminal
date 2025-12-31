"""CoinGecko Production Database - Multi-granularity OHLC with auto-sync."""
import sqlite3
import os
import time
import logging
import requests
from constants import DAYS_TWO_YEARS, DAYS_TEN_YEARS, CHART_MAX_POINTS
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Any
from pathlib import Path
import pandas as pd
import numpy as np
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

log = logging.getLogger(__name__)

API_URL = "https://pro-api.coingecko.com/api/v3"
DB_PATH = Path(__file__).parent / "coingecko.db"

# Symbol → CoinGecko ID
COINS = {
    "BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana", "XRP": "ripple",
    "BNB": "binancecoin", "ADA": "cardano", "DOGE": "dogecoin", "AVAX": "avalanche-2",
    "DOT": "polkadot", "LINK": "chainlink", "MATIC": "matic-network", "UNI": "uniswap",
    "ATOM": "cosmos", "LTC": "litecoin", "ETC": "ethereum-classic", "XLM": "stellar",
    "NEAR": "near", "APT": "aptos", "ARB": "arbitrum", "OP": "optimism",
}

# Granularity config: seconds per candle
GRANULARITY = {"5m": 300, "1h": 3600, "daily": 86400}


class CoinGeckoDB:
    """Production SQLite database for CoinGecko price data."""
    
    def __init__(self, db_path: Path = DB_PATH):
        self.db = db_path
        self.api_key = os.getenv("COINGECKO_API_KEY", "")
        self._init_db()
        self._last_call = 0
        self._min_interval = 0.12  # 500 req/min
    
    def _init_db(self):
        with sqlite3.connect(self.db) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS ohlc (
                    coin TEXT, gran TEXT, ts INTEGER,
                    o REAL, h REAL, l REAL, c REAL, v REAL,
                    PRIMARY KEY (coin, gran, ts)
                );
                CREATE INDEX IF NOT EXISTS idx_ohlc ON ohlc(coin, gran, ts DESC);
                CREATE TABLE IF NOT EXISTS sync (
                    coin TEXT, gran TEXT, last_ts INTEGER, points INTEGER,
                    PRIMARY KEY (coin, gran)
                );
            """)
    
    def _rate_limit(self):
        elapsed = time.time() - self._last_call
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_call = time.time()
    
    def _api(self, endpoint: str, params: dict = None) -> Any:
        self._rate_limit()
        headers = {"x-cg-pro-api-key": self.api_key} if self.api_key else {}
        r = requests.get(f"{API_URL}{endpoint}", params=params or {}, headers=headers, timeout=30)
        r.raise_for_status()
        return r.json()
    
    # ─────────────────────────────────────────────────────────────────────────
    # Data Fetching
    # ─────────────────────────────────────────────────────────────────────────
    
    def fetch_data(self, coin: str, gran: str, from_ts: int, to_ts: int) -> pd.DataFrame:
        """Fetch OHLC data using the correct endpoint for each granularity."""
        coin = COINS.get(coin.upper(), coin.lower())

        if gran in ("daily", "1h"):
            # Use /ohlc/range for true OHLC (daily/hourly) - use ISO dates
            from_date = datetime.fromtimestamp(from_ts, tz=timezone.utc).strftime("%Y-%m-%d")
            to_date = datetime.fromtimestamp(to_ts, tz=timezone.utc).strftime("%Y-%m-%d")
            interval = "daily" if gran == "daily" else "hourly"
            data = self._api(f"/coins/{coin}/ohlc/range", {
                "vs_currency": "usd", "from": from_date, "to": to_date, "interval": interval
            })
            if not data:
                return pd.DataFrame()
            df = pd.DataFrame(data, columns=["ts", "o", "h", "l", "c"])
            df["ts"] = df["ts"] // 1000
            df["v"] = 0.0  # /ohlc/range doesn't include volume
        else:
            # 5m via /market_chart with days=1 (auto-granularity gives ~5min candles)
            data = self._api(f"/coins/{coin}/market_chart", {
                "vs_currency": "usd", "days": "1"
            })
            if not data or "prices" not in data:
                return pd.DataFrame()
            df = pd.DataFrame(data["prices"], columns=["ts", "c"])
            df["ts"] = df["ts"] // 1000
            df["o"] = df["h"] = df["l"] = df["c"]
            if "total_volumes" in data and data["total_volumes"]:
                vols = pd.DataFrame(data["total_volumes"], columns=["ts", "v"])
                vols["ts"] = vols["ts"] // 1000
                df = df.merge(vols, on="ts", how="left")
            else:
                df["v"] = 0.0
            df["v"] = df["v"].fillna(0)

        return df[["ts", "o", "h", "l", "c", "v"]]
    
    def fetch_liquidation_ohlc(self, coin: str, gran: str, days: int) -> pd.DataFrame:
        """
        Fetch OHLC data specifically for the liquidation heatmap.
        
        Args:
            coin: Coin ID or symbol (e.g., "BTC", "bitcoin")
            gran: Granularity - "5m", "1h", or "daily"
            days: Number of days to fetch
            
        Returns:
            DataFrame with columns: ts, Open, High, Low, Close
        """
        coin = COINS.get(coin.upper(), coin.lower())
        
        if gran == "5m":
            # 5m data is only available via /market_chart with days=1
            # CoinGecko auto-adjusts granularity: days=1 gives ~5min candles
            data = self._api(f"/coins/{coin}/market_chart", {
                "vs_currency": "usd", "days": "1"
            })
            if not data or "prices" not in data:
                return pd.DataFrame()
            
            df = pd.DataFrame(data["prices"], columns=["ts", "c"])
            df["ts"] = df["ts"] // 1000
            df["Open"] = df["High"] = df["Low"] = df["Close"] = df["c"]
            df = df.drop(columns=["c"])
            return df[["ts", "Open", "High", "Low", "Close"]]
        
        elif gran == "1h":
            # Hourly data via /ohlc/range with "hourly" interval
            # CoinGecko limits hourly data to ~31 days
            actual_days = min(days, 31)
            now = datetime.now(timezone.utc)
            from_date = (now - timedelta(days=actual_days)).strftime("%Y-%m-%d")
            to_date = now.strftime("%Y-%m-%d")
            
            data = self._api(f"/coins/{coin}/ohlc/range", {
                "vs_currency": "usd", 
                "from": from_date, 
                "to": to_date, 
                "interval": "hourly"
            })
            if not data:
                return pd.DataFrame()
            
            df = pd.DataFrame(data, columns=["ts", "Open", "High", "Low", "Close"])
            df["ts"] = df["ts"] // 1000
            return df
        
        else:  # daily
            # Daily data via /ohlc/range with "daily" interval
            # CoinGecko may limit the range per request, so chunk for large requests
            now = datetime.now(timezone.utc)
            all_data = []
            chunk_size = 180  # 180 days per chunk
            
            remaining_days = days
            end_date = now
            
            while remaining_days > 0:
                chunk_days = min(remaining_days, chunk_size)
                start_date = end_date - timedelta(days=chunk_days)
                
                try:
                    data = self._api(f"/coins/{coin}/ohlc/range", {
                        "vs_currency": "usd", 
                        "from": start_date.strftime("%Y-%m-%d"), 
                        "to": end_date.strftime("%Y-%m-%d"), 
                        "interval": "daily"
                    })
                    if data:
                        all_data.extend(data)
                except Exception as e:
                    log.warning(f"Failed to fetch daily OHLC for {coin}: {e}")
                
                end_date = start_date - timedelta(days=1)
                remaining_days -= chunk_days
            
            if not all_data:
                return pd.DataFrame()
            
            df = pd.DataFrame(all_data, columns=["ts", "Open", "High", "Low", "Close"])
            df["ts"] = df["ts"] // 1000
            df = df.drop_duplicates(subset=["ts"]).sort_values("ts").reset_index(drop=True)
            return df
    
    # ─────────────────────────────────────────────────────────────────────────
    # Database Operations
    # ─────────────────────────────────────────────────────────────────────────
    
    def save_ohlc(self, coin: str, gran: str, df: pd.DataFrame) -> int:
        if df.empty:
            return 0
        coin = COINS.get(coin.upper(), coin.lower())
        with sqlite3.connect(self.db) as conn:
            rows = [(coin, gran, int(r.ts), r.o, r.h, r.l, r.c, r.v) for r in df.itertuples()]
            conn.executemany("INSERT OR REPLACE INTO ohlc VALUES (?,?,?,?,?,?,?,?)", rows)
            pts = conn.execute("SELECT COUNT(*) FROM ohlc WHERE coin=? AND gran=?", (coin, gran)).fetchone()[0]
            conn.execute("INSERT OR REPLACE INTO sync VALUES (?,?,?,?)", (coin, gran, int(df.ts.max()), pts))
        return len(rows)
    
    def get_ohlc(self, coin: str, gran: str, days: int = 365, end_ts: int = None) -> pd.DataFrame:
        """Get OHLC from cache, fetch missing data automatically."""
        coin = COINS.get(coin.upper(), coin.lower())
        end_ts = end_ts or int(datetime.now(timezone.utc).timestamp())
        start_ts = end_ts - days * 86400
        
        # Check cache
        with sqlite3.connect(self.db) as conn:
            df = pd.read_sql_query(
                "SELECT ts, o, h, l, c, v FROM ohlc WHERE coin=? AND gran=? AND ts>=? AND ts<=? ORDER BY ts",
                conn, params=(coin, gran, start_ts, end_ts)
            )
        
        # If cache is recent enough, use it
        if not df.empty:
            latest = df.ts.max()
            if end_ts - latest < 86400:
                return self._to_df(df)
        
        # Fetch missing data
        fetch_from = int(df.ts.max()) + 1 if not df.empty else start_ts
        new_df = self.fetch_data(coin, gran, fetch_from, end_ts)
        if not new_df.empty:
            self.save_ohlc(coin, gran, new_df)
            df = pd.concat([df, new_df]).drop_duplicates("ts").sort_values("ts")
        
        return self._to_df(df)
    
    def _to_df(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        df = df.copy()
        df["date"] = pd.to_datetime(df["ts"], unit="s", utc=True)
        df.set_index("date", inplace=True)
        df.index = df.index.tz_localize(None)
        df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"}, inplace=True)
        return df[["open", "high", "low", "close", "volume", "ts"]]
    
    # ─────────────────────────────────────────────────────────────────────────
    # Derived Granularities
    # ─────────────────────────────────────────────────────────────────────────
    
    def get_ohlc_derived(self, coin: str, target_gran: str, days: int = 365) -> pd.DataFrame:
        """Derive 15m from 3×5m, 4h from 4×1h."""
        mapping = {"15m": ("5m", 3), "4h": ("1h", 4)}
        if target_gran not in mapping:
            return self.get_ohlc(coin, target_gran, days)
        
        src_gran, mult = mapping[target_gran]
        df = self.get_ohlc(coin, src_gran, days)
        if df.empty:
            return df
        
        src_secs = GRANULARITY[src_gran]
        target_secs = src_secs * mult
        df["bucket"] = (df["ts"] // target_secs) * target_secs
        
        agg = df.groupby("bucket").agg({
            "open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "ts": "last"
        }).reset_index(drop=True)
        agg["date"] = pd.to_datetime(agg["ts"], unit="s", utc=True)
        agg.set_index("date", inplace=True)
        agg.index = agg.index.tz_localize(None)
        return agg
    
    # ─────────────────────────────────────────────────────────────────────────
    # Sync Operations
    # ─────────────────────────────────────────────────────────────────────────

    def _fetch_chunked(self, coin: str, gran: str, start_ts: int, end_ts: int, chunk_days: int = 180) -> int:
        """Fetch data in chunks to handle API limits. Returns total rows saved."""
        total_saved = 0
        current_start = start_ts
        chunk_secs = chunk_days * 86400

        while current_start < end_ts:
            current_end = min(current_start + chunk_secs, end_ts)
            try:
                df = self.fetch_data(coin, gran, current_start, current_end)
                if not df.empty:
                    saved = self.save_ohlc(coin, gran, df)
                    total_saved += saved
                    log.info(f"    chunk {datetime.fromtimestamp(current_start).date()} to {datetime.fromtimestamp(current_end).date()}: {saved} candles")
            except Exception as e:
                # If chunk fails, try smaller chunk or skip
                if chunk_days > 30:
                    # Try with smaller chunks
                    smaller_saved = self._fetch_chunked(coin, gran, current_start, current_end, chunk_days // 2)
                    total_saved += smaller_saved
                else:
                    log.warning(f"    chunk failed: {e}")
            current_start = current_end

        return total_saved

    def sync_coin(self, coin: str, granularities: List[str] = None, full_history: bool = True) -> Dict[str, int]:
        """
        Sync a coin's price data.

        Args:
            coin: Coin ID or symbol
            granularities: List of granularities to sync (default: daily, 1h)
            full_history: If True, backfill full history. If False, only fetch new data.
        """
        coin = COINS.get(coin.upper(), coin.lower())
        granularities = granularities or ["daily", "1h"]
        now = int(datetime.now(timezone.utc).timestamp())
        results = {}

        for gran in granularities:
            log.info(f"  {coin}/{gran}:")

            # Get current sync state
            with sqlite3.connect(self.db) as conn:
                row = conn.execute(
                    "SELECT MIN(ts), MAX(ts), COUNT(*) FROM ohlc WHERE coin=? AND gran=?",
                    (coin, gran)
                ).fetchone()

            min_ts, max_ts, count = row if row[0] else (None, None, 0)
            total_saved = 0

            # Determine target history based on granularity
            if gran == "5m":
                target_start = now - 1 * 86400      # 1 day (API limit)
                chunk_days = 1
            elif gran == "1h":
                target_start = now - 365 * 86400    # 1 year of hourly
                chunk_days = 30                      # 30-day chunks for hourly
            else:  # daily
                target_start = now - 3650 * 86400   # 10 years
                chunk_days = 180                     # 180-day chunks for daily

            if full_history and (min_ts is None or min_ts > target_start + 86400):
                # Backfill historical data
                backfill_end = min_ts - 1 if min_ts else now
                log.info(f"    backfilling from {datetime.fromtimestamp(target_start).date()}...")
                total_saved += self._fetch_chunked(coin, gran, target_start, backfill_end, chunk_days)

            # Fetch new data (incremental update)
            if max_ts:
                fetch_start = max_ts + 1
                if fetch_start < now:
                    log.info(f"    updating from {datetime.fromtimestamp(fetch_start).date()}...")
                    try:
                        df = self.fetch_data(coin, gran, fetch_start, now)
                        if not df.empty:
                            saved = self.save_ohlc(coin, gran, df)
                            total_saved += saved
                            log.info(f"    +{saved} new candles")
                    except Exception as e:
                        log.warning(f"    update failed: {e}")
            elif not full_history:
                # No existing data and not doing full history - just get recent
                recent_start = now - 30 * 86400
                log.info(f"    fetching last 30 days...")
                try:
                    df = self.fetch_data(coin, gran, recent_start, now)
                    if not df.empty:
                        total_saved = self.save_ohlc(coin, gran, df)
                        log.info(f"    saved {total_saved} candles")
                except Exception as e:
                    log.warning(f"    failed: {e}")

            results[gran] = total_saved

        return results

    def sync_all(self, coins: List[str] = None, full_history: bool = False):
        """Sync all tracked coins. Use full_history=True for initial setup."""
        coins = coins or list(COINS.values())
        for coin in coins:
            log.info(f"[{coin}]")
            self.sync_coin(coin, full_history=full_history)

    def update(self, coins: List[str] = None):
        """Quick incremental update - fetch only new data since last sync."""
        coins = coins or list(COINS.values())[:10]  # Top 10 by default
        for coin in coins:
            log.info(f"[{coin}]")
            self.sync_coin(coin, full_history=False)
    
    def get_sync_stats(self) -> Dict[str, Any]:
        with sqlite3.connect(self.db) as conn:
            rows = conn.execute("SELECT coin, gran, last_ts, points FROM sync ORDER BY coin, gran").fetchall()
        return {f"{r[0]}/{r[1]}": {"last": datetime.fromtimestamp(r[2]).isoformat(), "points": r[3]} for r in rows}
    
    # ─────────────────────────────────────────────────────────────────────────
    # Utility
    # ─────────────────────────────────────────────────────────────────────────
    
    def get_current_price(self, coins: List[str]) -> Dict[str, float]:
        ids = ",".join(COINS.get(c.upper(), c.lower()) for c in coins)
        data = self._api("/simple/price", {"ids": ids, "vs_currencies": "usd"})
        return {c: data.get(COINS.get(c.upper(), c.lower()), {}).get("usd", 0) for c in coins}
    
    def get_top_coins(self, n: int = 50) -> List[Dict]:
        return self._api("/coins/markets", {"vs_currency": "usd", "order": "market_cap_desc", "per_page": n})
    
    def get_global_data(self) -> Dict:
        return self._api("/global")


# Singleton
_db: Optional[CoinGeckoDB] = None

def get_db() -> CoinGeckoDB:
    global _db
    if _db is None:
        _db = CoinGeckoDB()
    return _db


# ─────────────────────────────────────────────────────────────────────────
# Shared BTC Data Utilities
# ─────────────────────────────────────────────────────────────────────────

def get_btc_ohlc(days: int = DAYS_TWO_YEARS, columns: str = "close") -> pd.DataFrame:
    """Fetch BTC daily OHLC data as a clean DataFrame.

    Args:
        days: Number of days of history (default 730 = 2 years, max 3650 = 10 years)
        columns: Which columns to return - "close", "ohlc", or "all"

    Returns:
        DataFrame with datetime index and requested columns.
        Column names are capitalized (Close, Open, High, Low, Volume).

    Raises:
        ValueError: If no BTC data is available
    """
    df = get_db().get_ohlc("bitcoin", "daily", days)
    if df.empty:
        raise ValueError("No BTC data available")

    # Rename columns to Title Case for consistency
    df = df.rename(columns={
        "open": "Open", "high": "High", "low": "Low",
        "close": "Close", "volume": "Volume"
    })

    if columns == "close":
        return df[["Close"]]
    elif columns == "ohlc":
        return df[["Open", "High", "Low", "Close"]]
    else:  # "all"
        return df


def subsample_dataframe(df: pd.DataFrame, max_points: int = CHART_MAX_POINTS) -> pd.DataFrame:
    """Subsample a DataFrame for chart display.

    Args:
        df: DataFrame to subsample
        max_points: Maximum number of data points to return

    Returns:
        Subsampled DataFrame with evenly spaced rows
    """
    step = max(1, len(df) // max_points)
    return df.iloc[::step]
