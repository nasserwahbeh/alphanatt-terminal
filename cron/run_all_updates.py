"""
Combined Daily Update Runner
============================
Runs both EMRS and Composite Fair Value updates in sequence.
Deployed on Railway as a cron job running at 00:01 UTC daily.
"""

import sys
import traceback
from datetime import datetime, timezone


def run_emrs_update():
    """Run the EMRS backtest update."""
    print("\n" + "=" * 70)
    print("RUNNING EMRS UPDATE")
    print("=" * 70)
    
    try:
        from daily_update_emrs import run_update
        run_update()
        print("\n✅ EMRS update completed successfully!")
        return True
    except Exception as e:
        print(f"\n❌ EMRS update failed: {e}")
        traceback.print_exc()
        return False


def run_composite_fv_update():
    """Run the Composite Fair Value model update."""
    print("\n" + "=" * 70)
    print("RUNNING COMPOSITE FAIR VALUE UPDATE")
    print("=" * 70)
    
    try:
        from daily_update_composite_fv import main as fv_main
        fv_main()
        print("\n✅ Composite Fair Value update completed successfully!")
        return True
    except Exception as e:
        print(f"\n❌ Composite Fair Value update failed: {e}")
        traceback.print_exc()
        return False


def main():
    """Run all daily updates."""
    start_time = datetime.now(timezone.utc)
    
    print("=" * 70)
    print("ALPHANATT TERMINAL - DAILY DATA UPDATE")
    print("=" * 70)
    print(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    
    results = {}
    
    # Run EMRS update
    results['EMRS'] = run_emrs_update()
    
    # Run Composite Fair Value update
    results['Composite_FV'] = run_composite_fv_update()
    
    # Summary
    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()
    
    print("\n" + "=" * 70)
    print("DAILY UPDATE SUMMARY")
    print("=" * 70)
    print(f"Duration: {duration:.1f} seconds")
    print(f"\nResults:")
    for task, success in results.items():
        status = "✅ Success" if success else "❌ Failed"
        print(f"  {task}: {status}")
    
    print(f"\nCompleted at: {end_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    
    # Exit with error if any task failed
    if not all(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
