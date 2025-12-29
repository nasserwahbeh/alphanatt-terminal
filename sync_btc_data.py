"""
Sync BTC Daily Price Data
=========================
Script to pre-populate the BTC daily price cache for the DCA engine.
Run this locally before deploying to avoid timeouts.

Usage:
    python sync_btc_data.py
"""

import os
import sys
import json
import time
import requests
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from dotenv import load_dotenv
load_dotenv()

# Configuration
CACHE_DIR = Path(__file__).parent / "backend" / "data"
BTC_CACHE_FILE = CACHE_DIR / "btc_daily_cache.json"
PRO_API_URL = "https://pro-api.coingecko.com/api/v3"
DAYS_TO_SYNC = 730  # 2 years


def get_api_key():
    key = os.getenv("COINGECKO_API_KEY")
    if not key:
        raise ValueError("COINGECKO_API_KEY not found in environment")
    return key


def fetch_btc_price_for_date(date: str, api_key: str) -> float:
    """Fetch BTC price for a specific date."""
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
    raise ValueError(f"No price data for {date}")


def load_cache():
    """Load existing cache."""
    CACHE_DIR.mkdir(exist_ok=True)
    if not BTC_CACHE_FILE.exists():
        return {}
    
    with open(BTC_CACHE_FILE, 'r') as f:
        cache = json.load(f)
    return cache.get('prices', {})


def save_cache(prices: dict):
    """Save cache to file."""
    CACHE_DIR.mkdir(exist_ok=True)
    cache = {
        'last_updated': datetime.now(timezone.utc).isoformat(),
        'prices': prices
    }
    with open(BTC_CACHE_FILE, 'w') as f:
        json.dump(cache, f, indent=2)


def main():
    print("=" * 60)
    print("BTC Daily Price Data Sync")
    print("=" * 60)
    
    api_key = get_api_key()
    print(f"API Key: {api_key[:8]}...")
    
    # Load existing cache
    cached_prices = load_cache()
    print(f"Existing cache: {len(cached_prices)} days")
    
    # Determine date range
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    start_date = today - timedelta(days=DAYS_TO_SYNC)
    
    # Find all dates needed
    all_dates = []
    current = start_date
    while current <= yesterday:
        all_dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)
    
    # Find missing dates
    missing_dates = [d for d in all_dates if d not in cached_prices]
    print(f"Total dates needed: {len(all_dates)}")
    print(f"Missing dates: {len(missing_dates)}")
    
    if not missing_dates:
        print("\n✅ Cache is up to date!")
        return
    
    print(f"\nFetching {len(missing_dates)} missing dates...")
    print("(Press Ctrl+C to stop - progress will be saved)\n")
    
    fetched = 0
    errors = 0
    
    try:
        for i, date in enumerate(missing_dates):
            try:
                price = fetch_btc_price_for_date(date, api_key)
                cached_prices[date] = price
                fetched += 1
                print(f"[{i+1}/{len(missing_dates)}] {date}: ${price:,.2f}")
                
                # Save every 10 fetches to preserve progress
                if fetched % 10 == 0:
                    save_cache(cached_prices)
                    print(f"  (saved to cache)")
                
            except Exception as e:
                print(f"[{i+1}/{len(missing_dates)}] {date}: ERROR - {e}")
                errors += 1
            
            # Rate limit: ~28 calls per minute to be safe
            time.sleep(2.2)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        # Always save progress
        save_cache(cached_prices)
        print("\n" + "=" * 60)
        print(f"Summary:")
        print(f"  - Fetched: {fetched} days")
        print(f"  - Errors: {errors}")
        print(f"  - Total cached: {len(cached_prices)} days")
        print(f"  - Remaining: {len(missing_dates) - fetched}")
        print(f"\nCache saved to: {BTC_CACHE_FILE}")
        print("=" * 60)


if __name__ == "__main__":
    main()
