"""
CoinGecko Database Sync Script
==============================
Daily cron script to sync all tracked coins with CoinGecko API.
Run at 00:30 UTC (after CoinGecko daily data is available at 00:10 UTC).

Usage:
    python sync_coingecko_db.py
    python sync_coingecko_db.py --full  # Force full historical sync
"""

import os
import sys
import argparse
from datetime import datetime, timezone
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from coingecko_client import CoinGeckoClient, COIN_ID_MAP


def main():
    parser = argparse.ArgumentParser(description="Sync CoinGecko price data to local database")
    parser.add_argument("--full", action="store_true", help="Force full historical sync (5 years)")
    parser.add_argument("--years", type=int, default=5, help="Years of historical data for full sync")
    parser.add_argument("--coins", nargs="+", help="Specific coins to sync (default: all tracked)")
    parser.add_argument("--top", type=int, default=0, help="Also sync top N coins by market cap")
    args = parser.parse_args()
    
    print("=" * 60)
    print("COINGECKO DATABASE SYNC")
    print("=" * 60)
    print(f"Started at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    
    try:
        client = CoinGeckoClient()
    except ValueError as e:
        print(f"ERROR: {e}")
        print("Please set COINGECKO_API_KEY in your .env file")
        sys.exit(1)
    
    # Determine which coins to sync
    if args.coins:
        coin_ids = args.coins
    else:
        coin_ids = list(COIN_ID_MAP.values())
    
    print(f"\nSyncing {len(coin_ids)} tracked coins...")
    
    # If full sync requested, we need to clear sync status to force refetch
    if args.full:
        print("Full sync requested - fetching complete history")
        import sqlite3
        with sqlite3.connect(client.db_path) as conn:
            conn.execute("DELETE FROM sync_status")
            conn.commit()
    
    # Sync tracked coins
    results = client.sync_all_coins(coin_ids, years_back=args.years)
    
    # Optionally sync top N coins
    if args.top > 0:
        print(f"\nFetching top {args.top} coins by market cap...")
        top_coins = client.get_top_coins(args.top)
        
        # Filter out stablecoins
        stablecoins = {"usdt", "usdc", "busd", "dai", "tusd", "usdp", "usdd", "frax", "fdusd"}
        top_ids = [c["id"] for c in top_coins if c["symbol"].lower() not in stablecoins]
        
        print(f"Syncing {len(top_ids)} top coins (excluding stablecoins)...")
        for coin_id in top_ids:
            if coin_id not in results:  # Don't re-sync already synced coins
                results[coin_id] = client.sync_coin(coin_id, years_back=2)  # 2 years for top coins
    
    # Summary
    success = sum(results.values())
    failed = len(results) - success
    
    print("\n" + "=" * 60)
    print("SYNC SUMMARY")
    print("=" * 60)
    print(f"Total coins: {len(results)}")
    print(f"Successful:  {success}")
    print(f"Failed:      {failed}")
    
    if failed > 0:
        print("\nFailed coins:")
        for coin_id, success in results.items():
            if not success:
                print(f"  - {coin_id}")
    
    # Get database stats
    import sqlite3
    with sqlite3.connect(client.db_path) as conn:
        price_count = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
        coin_count = conn.execute("SELECT COUNT(DISTINCT coin_id) FROM price_history").fetchone()[0]
    
    print(f"\nDatabase stats:")
    print(f"  Total price records: {price_count:,}")
    print(f"  Unique coins:        {coin_count}")
    print(f"  Database path:       {client.db_path}")
    
    print(f"\nCompleted at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
