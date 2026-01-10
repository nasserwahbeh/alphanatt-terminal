"""
OHLC Sync Cron Job - Run independently on Railway
"""
import sys
import os
os.environ['PYTHONUNBUFFERED'] = '1'

from datetime import datetime, timezone

print("=" * 60, flush=True)
print("OHLC SYNC", flush=True)
print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
print("=" * 60, flush=True)

try:
    from daily_sync_ohlc import main
    main()
    print("\n[OK] OHLC sync completed!", flush=True)
except Exception as e:
    print(f"\n[FAIL] OHLC sync failed: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
