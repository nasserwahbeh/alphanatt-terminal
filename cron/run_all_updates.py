"""
Combined Daily Update Runner
============================
Runs EMRS, Composite Fair Value, and OHLC sync updates in sequence.
Deployed on Railway as a cron job running at 00:01 UTC daily.
"""

import sys
import os

# Force unbuffered output so logs appear in Railway
os.environ['PYTHONUNBUFFERED'] = '1'
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, 'reconfigure') else None

print("=" * 70, flush=True)
print("ALPHANATT TERMINAL - CRON JOB STARTING", flush=True)
print("=" * 70, flush=True)

try:
    import traceback
    from datetime import datetime, timezone
    print(f"[OK] Core imports successful", flush=True)
except Exception as e:
    print(f"[FAIL] Core import error: {e}", flush=True)
    sys.exit(1)


def run_emrs_update():
    """Run the EMRS backtest update."""
    print("\n" + "=" * 70, flush=True)
    print("RUNNING EMRS UPDATE", flush=True)
    print("=" * 70, flush=True)
    
    try:
        print("  Importing daily_update_emrs...", flush=True)
        from daily_update_emrs import run_update
        print("  Import successful, running update...", flush=True)
        run_update()
        print("\n✅ EMRS update completed successfully!", flush=True)
        return True
    except Exception as e:
        print(f"\n❌ EMRS update failed: {e}", flush=True)
        traceback.print_exc()
        return False


def run_composite_fv_update():
    """Run the Composite Fair Value model update."""
    print("\n" + "=" * 70, flush=True)
    print("RUNNING COMPOSITE FAIR VALUE UPDATE", flush=True)
    print("=" * 70, flush=True)
    
    try:
        print("  Importing daily_update_composite_fv...", flush=True)
        from daily_update_composite_fv import main as fv_main
        print("  Import successful, running update...", flush=True)
        fv_main()
        print("\n✅ Composite Fair Value update completed successfully!", flush=True)
        return True
    except Exception as e:
        print(f"\n❌ Composite Fair Value update failed: {e}", flush=True)
        traceback.print_exc()
        return False


def run_ohlc_sync():
    """Run the OHLC data sync."""
    print("\n" + "=" * 70, flush=True)
    print("RUNNING OHLC DATA SYNC", flush=True)
    print("=" * 70, flush=True)

    try:
        print("  Importing daily_sync_ohlc...", flush=True)
        from daily_sync_ohlc import main as sync_main
        print("  Import successful, running sync...", flush=True)
        sync_main()
        print("\n✅ OHLC sync completed successfully!", flush=True)
        return True
    except Exception as e:
        print(f"\n❌ OHLC sync failed: {e}", flush=True)
        traceback.print_exc()
        return False


def run_breadth_update():
    """Run the Crypto Breadth50 update."""
    print("\n" + "=" * 70, flush=True)
    print("RUNNING CRYPTO BREADTH50 UPDATE", flush=True)
    print("=" * 70, flush=True)

    try:
        print("  Importing daily_update_breadth...", flush=True)
        from daily_update_breadth import main as breadth_main
        print("  Import successful, running update...", flush=True)
        breadth_main()
        print("\n✅ Crypto Breadth50 update completed successfully!", flush=True)
        return True
    except Exception as e:
        print(f"\n❌ Crypto Breadth50 update failed: {e}", flush=True)
        traceback.print_exc()
        return False


def main():
    """Run all daily updates."""
    start_time = datetime.now(timezone.utc)

    print(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
    print(f"GITHUB_TOKEN set: {'Yes' if os.environ.get('GITHUB_TOKEN') else 'No'}", flush=True)

    results = {}

    # Run EMRS update (fast - uses Google Sheets)
    results['EMRS'] = run_emrs_update()

    # Run OHLC data sync (fast - updates BTC prices for Market Regime)
    results['OHLC_Sync'] = run_ohlc_sync()

    # Run Composite Fair Value update (medium - uses cached models or quick rebuild)
    results['Composite_FV'] = run_composite_fv_update()

    # Run Crypto Breadth50 update (last - can be slow on first run)
    results['Breadth50'] = run_breadth_update()

    # Summary
    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()
    
    print("\n" + "=" * 70, flush=True)
    print("DAILY UPDATE SUMMARY", flush=True)
    print("=" * 70, flush=True)
    print(f"Duration: {duration:.1f} seconds", flush=True)
    print(f"\nResults:", flush=True)
    for task, success in results.items():
        status = "✅ Success" if success else "❌ Failed"
        print(f"  {task}: {status}", flush=True)
    
    print(f"\nCompleted at: {end_time.strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
    
    # Exit with error if any task failed
    if not all(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"FATAL ERROR: {e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.exit(1)
