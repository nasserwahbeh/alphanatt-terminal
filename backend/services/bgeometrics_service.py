"""
BGeometrics On-Chain Metrics Service
=====================================
Free Bitcoin on-chain data API with SQLite caching.

API: https://bitcoin-data.com/v1/
Rate Limits: 8 requests/hour, 15 requests/day (free tier)

Available metrics:
- SOPR (Spent Output Profit Ratio)
- MVRV (Market Value to Realized Value)
- NUPL (Net Unrealized Profit/Loss)
- RHODL (Realized HODL Ratio)
- CDD (Coin Days Destroyed)
"""

import sqlite3
import json
import time
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add parent to path for logging import
sys.path.insert(0, str(Path(__file__).parent.parent))
from logging_config import get_logger

log = get_logger("bgeometrics")

from typing import Optional, Dict, List, Any
import requests

# Cache configuration
CACHE_DB = Path(__file__).parent.parent / "data" / "onchain_cache.db"
CACHE_TTL_HOURS = 12  # Cache for 12 hours
API_BASE_URL = "https://bitcoin-data.com/v1"


def init_cache_db():
    """Initialize the SQLite cache database."""
    CACHE_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(CACHE_DB))
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS metric_cache (
            metric_name TEXT PRIMARY KEY,
            data TEXT,
            fetched_at TEXT,
            expires_at TEXT
        )
    ''')
    conn.commit()
    conn.close()


def get_cached_data(metric_name: str) -> Optional[List[Dict]]:
    """Get cached data if still valid."""
    try:
        init_cache_db()
        conn = sqlite3.connect(str(CACHE_DB))
        cursor = conn.cursor()
        cursor.execute(
            "SELECT data, expires_at FROM metric_cache WHERE metric_name = ?",
            (metric_name,)
        )
        row = cursor.fetchone()
        conn.close()
        
        if row:
            data, expires_at = row
            if datetime.fromisoformat(expires_at) > datetime.now(timezone.utc).replace(tzinfo=None):
                return json.loads(data)
    except Exception as e:
        log.warning(f"Cache read error for {metric_name}: {e}")
    return None


def set_cached_data(metric_name: str, data: List[Dict]):
    """Store data in cache."""
    try:
        init_cache_db()
        conn = sqlite3.connect(str(CACHE_DB))
        cursor = conn.cursor()
        expires_at = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=CACHE_TTL_HOURS)).isoformat()
        cursor.execute('''
            INSERT OR REPLACE INTO metric_cache (metric_name, data, fetched_at, expires_at)
            VALUES (?, ?, ?, ?)
        ''', (metric_name, json.dumps(data), datetime.now(timezone.utc).isoformat(), expires_at))
        conn.commit()
        conn.close()
    except Exception as e:
        log.warning(f"Cache write error for {metric_name}: {e}")


def fetch_from_api(endpoint: str, timeout: int = 30) -> Optional[List[Dict]]:
    """Fetch data from BGeometrics API."""
    try:
        url = f"{API_BASE_URL}/{endpoint}"
        log.info(f"Fetching from BGeometrics: {url}")
        response = requests.get(url, timeout=timeout)
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 429:
            log.warning("BGeometrics rate limit reached")
            return None
        else:
            log.error(f"BGeometrics API error: {response.status_code}")
            return None
    except Exception as e:
        log.error(f"BGeometrics API error: {e}")
        return None


def get_metric_data(endpoint: str, metric_name: str, force_refresh: bool = False) -> List[Dict]:
    """Get metric data with caching."""
    if not force_refresh:
        cached = get_cached_data(metric_name)
        if cached:
            log.debug(f"Using cached data for {metric_name}")
            return cached
    
    data = fetch_from_api(endpoint)
    if data:
        set_cached_data(metric_name, data)
        return data
    
    # Return cached data even if expired as fallback
    cached = get_cached_data(metric_name)
    return cached if cached else []


# ============================================
# Metric Configuration
# ============================================

# Map: metric_name -> (endpoint, cache_name, value_key)
METRIC_CONFIG = {
    "sopr": ("sopr", "sopr", "sopr"),
    "mvrv_zscore": ("mvrv_zscore", "mvrv_zscore", "mvrv_zscore"),
    "nupl": ("nupl", "nupl", "nupl"),
    "rhodl": ("rhodl", "rhodl", "rhodl"),
    "puell": ("puell", "puell", "puell"),
    "cdd": ("cdd", "cdd", "cdd"),
    "reserve_risk": ("reserve_risk", "reserve_risk", "reserveRisk"),
    "funding_rate": ("funding_rate", "funding_rate", "fundingRate"),
}


def _fetch_metric(metric_name: str, days: int = 365) -> List[Dict]:
    """Generic metric fetcher using configuration.

    Args:
        metric_name: Name of metric from METRIC_CONFIG
        days: Number of days of data to return

    Returns:
        List of dicts with 'date' and 'value' keys
    """
    config = METRIC_CONFIG.get(metric_name)
    if not config:
        log.warning(f"Unknown metric: {metric_name}")
        return []

    endpoint, cache_name, value_key = config
    data = get_metric_data(endpoint, cache_name)

    if not data:
        return []

    result = []
    for item in data[-days:]:
        value = item.get(value_key)
        if value is not None:
            result.append({
                "date": item.get("d"),
                "value": float(value)
            })
    return result


# ============================================
# Individual Metric Functions (thin wrappers for backwards compatibility)
# ============================================

def get_sopr(days: int = 365) -> List[Dict]:
    """Get SOPR (Spent Output Profit Ratio) data."""
    return _fetch_metric("sopr", days)


def get_mvrv_zscore(days: int = 365) -> List[Dict]:
    """Get MVRV Z-Score data."""
    return _fetch_metric("mvrv_zscore", days)


def get_nupl(days: int = 365) -> List[Dict]:
    """Get NUPL (Net Unrealized Profit/Loss) data."""
    return _fetch_metric("nupl", days)


def get_rhodl_ratio(days: int = 365) -> List[Dict]:
    """Get RHODL Ratio data."""
    return _fetch_metric("rhodl", days)


def get_puell_multiple(days: int = 365) -> List[Dict]:
    """Get Puell Multiple data."""
    return _fetch_metric("puell", days)


def get_cdd(days: int = 365) -> List[Dict]:
    """Get Coin Days Destroyed data."""
    return _fetch_metric("cdd", days)


def get_reserve_risk(days: int = 365) -> List[Dict]:
    """Get Reserve Risk data."""
    return _fetch_metric("reserve_risk", days)


def get_funding_rate(days: int = 365) -> List[Dict]:
    """Get Funding Rate data."""
    return _fetch_metric("funding_rate", days)


# ============================================
# Sync All Metrics (for cron job)
# ============================================

def sync_all_metrics():
    """Sync all metrics from BGeometrics API (for daily cron)."""
    results = {}
    for metric_name, (endpoint, cache_name, _) in METRIC_CONFIG.items():
        log.info(f"Syncing {metric_name}...")
        data = fetch_from_api(endpoint)
        if data:
            set_cached_data(cache_name, data)
            results[metric_name] = len(data)
        else:
            results[metric_name] = 0
        time.sleep(1)  # Rate limit protection

    return results


# ============================================
# Public API for metrics.py
# ============================================

# Mapping from metrics.py metric_id to getter functions
METRIC_FUNCTIONS = {
    "mvrv_zscore": get_mvrv_zscore,
    "sth_sopr": get_sopr,  # STH-SOPR uses same endpoint
    "lth_sopr": get_sopr,  # LTH-SOPR uses same endpoint
    "nupl": get_nupl,
    "rhodl_ratio": get_rhodl_ratio,
    "puell_multiple": get_puell_multiple,
    "reserve_risk": get_reserve_risk,
    "funding_rate": get_funding_rate,
}


def fetch_metric_as_series(metric_id: str, days: int = 365):
    """Fetch metric data and return as pandas Series for metrics.py.

    Args:
        metric_id: The metric identifier from metrics.py
        days: Number of days of data to return

    Returns:
        pandas.Series with date index and metric values, or empty Series if unavailable
    """
    import pandas as pd

    getter = METRIC_FUNCTIONS.get(metric_id)
    if not getter:
        log.warning(f"Unknown metric_id for Series fetch: {metric_id}")
        return pd.Series(dtype=float)

    data = getter(days)
    if not data:
        return pd.Series(dtype=float)

    # Convert to pandas Series with date index
    dates = [pd.to_datetime(item["date"]) for item in data if item.get("date")]
    values = [item["value"] for item in data if item.get("value") is not None]

    if not dates or not values:
        return pd.Series(dtype=float)

    return pd.Series(values, index=dates)


def get_available_metrics() -> List[str]:
    """Return list of available metric IDs."""
    return list(METRIC_FUNCTIONS.keys())


if __name__ == "__main__":
    # Test the service
    print("Testing BGeometrics Service...")
    print(f"SOPR data points: {len(get_sopr())}")
    print(f"MVRV Z-Score data points: {len(get_mvrv_zscore())}")
    print(f"NUPL data points: {len(get_nupl())}")
