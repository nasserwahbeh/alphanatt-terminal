"""
Composite Fair Value Cron Job - Run independently on Railway
"""
import sys
import os
os.environ['PYTHONUNBUFFERED'] = '1'

from datetime import datetime, timezone

print("=" * 60, flush=True)
print("COMPOSITE FAIR VALUE UPDATE", flush=True)
print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
print("=" * 60, flush=True)

try:
    from daily_update_composite_fv import main
    main()
    print("\n[OK] Fair Value update completed!", flush=True)
except Exception as e:
    print(f"\n[FAIL] Fair Value update failed: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
