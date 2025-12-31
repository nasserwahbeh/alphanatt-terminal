"""Daily sync job - Updates CoinGecko OHLC database."""
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from datetime import datetime
from coingecko_client import get_db, COINS

# Check if this is first run (for full history backfill)
FIRST_RUN_FLAG = Path(__file__).parent.parent / "backend" / ".sync_initialized"


def main():
    """Sync all tracked coins + top coins by market cap."""
    print(f"\n{'='*60}")
    print(f"OHLC Sync Job - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")

    db = get_db()
    first_run = not FIRST_RUN_FLAG.exists()

    if first_run:
        print("*** FIRST RUN - Full history backfill enabled ***\n")

    # Sync Bitcoin with full history (daily + hourly + 5m)
    print("Syncing Bitcoin...")
    try:
        db.sync_coin("bitcoin", ["daily", "1h", "5m"], full_history=first_run)
    except Exception as e:
        print(f"  bitcoin: ERROR - {e}")

    # Sync other tracked coins (daily + hourly)
    print("\nSyncing tracked coins...")
    for coin in list(COINS.values())[1:20]:  # Skip bitcoin, next 19
        try:
            db.sync_coin(coin, ["daily", "1h"], full_history=first_run)
        except Exception as e:
            print(f"  {coin}: ERROR - {e}")

    # Sync top coins by market cap (daily only, for VWAP momentum)
    print("\nSyncing top coins by market cap (daily)...")
    try:
        top = db.get_top_coins(50)
        stables = {"usdt", "usdc", "busd", "dai", "tusd", "usdp", "usdd", "frax", "fdusd"}
        synced = set(COINS.values())

        for coin in top:
            cid = coin["id"]
            sym = coin.get("symbol", "").lower()
            if sym in stables or cid in synced:
                continue
            try:
                db.sync_coin(cid, ["daily"], full_history=first_run)
                synced.add(cid)
            except Exception as e:
                print(f"  {cid}: ERROR - {e}")
            if len(synced) >= 50:
                break
    except Exception as e:
        print(f"  Top coins fetch failed: {e}")

    # Mark as initialized
    if first_run:
        FIRST_RUN_FLAG.touch()
        print("\n*** Initial sync complete - future runs will be incremental ***")

    # Summary
    stats = db.get_sync_stats()
    print(f"\n{'='*60}")
    print(f"Sync complete. {len(stats)} coin/granularity pairs in database.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
