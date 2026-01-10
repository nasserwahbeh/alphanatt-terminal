"""
EMRS Cron Job - Run independently on Railway
"""
import sys
import os
os.environ['PYTHONUNBUFFERED'] = '1'

from datetime import datetime, timezone

print("=" * 60, flush=True)
print("EMRS UPDATE", flush=True)
print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
print("=" * 60, flush=True)

try:
    from daily_update_emrs import run_update
    run_update()
    print("\n[OK] EMRS update completed!", flush=True)
except Exception as e:
    print(f"\n[FAIL] EMRS update failed: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
