"""
Crypto Breadth50 Cron Job - Run independently on Railway
"""
import sys
import os
os.environ['PYTHONUNBUFFERED'] = '1'

from datetime import datetime, timezone

print("=" * 60, flush=True)
print("CRYPTO BREADTH50 UPDATE", flush=True)
print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
print("=" * 60, flush=True)

try:
    from daily_update_breadth import main
    main()
    print("\n[OK] Breadth50 update completed!", flush=True)
except Exception as e:
    print(f"\n[FAIL] Breadth50 update failed: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
