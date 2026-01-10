"""
Daily OHLC Sync - Downloads cached BTC data from GitHub, syncs new candles.

Works on stateless Railway deployments by using GitHub as persistent storage:
1. Download existing CSV from GitHub (if local doesn't exist)
2. Import to SQLite for backend endpoints to use
3. Fetch only new candles since last cached date
4. Push updated CSV back to GitHub
"""
import pandas as pd
import requests
import sqlite3
import os
import base64
from datetime import datetime, timezone

from coingecko_client import get_db

CSV_FILENAME = "btc_ohlc_cache.csv"
GITHUB_RAW_URL = "https://raw.githubusercontent.com/nasserwahbeh/alphanatt-terminal/main/cron/btc_ohlc_cache.csv"


def fetch_csv_from_github() -> bool:
    """Download BTC OHLC cache from GitHub if local doesn't exist."""
    if os.path.exists(CSV_FILENAME):
        return True

    print("Fetching BTC OHLC cache from GitHub...", flush=True)
    try:
        resp = requests.get(GITHUB_RAW_URL, timeout=60)
        if resp.status_code == 200:
            with open(CSV_FILENAME, 'w') as f:
                f.write(resp.text)
            print(f"  Downloaded {len(resp.text)} bytes", flush=True)
            return True
        else:
            print(f"  GitHub fetch failed: {resp.status_code}", flush=True)
            return False
    except Exception as e:
        print(f"  GitHub fetch error: {e}", flush=True)
        return False


def import_csv_to_db(db) -> int:
    """Import CSV data into SQLite OHLC table."""
    if not os.path.exists(CSV_FILENAME):
        return 0

    df = pd.read_csv(CSV_FILENAME)
    if df.empty:
        return 0

    # Convert date to timestamp (seconds)
    df['ts'] = pd.to_datetime(df['date']).astype('int64') // 10**9

    # Rename columns to match DB schema (o, h, l, c, v)
    df = df.rename(columns={
        'open': 'o', 'high': 'h', 'low': 'l', 'close': 'c', 'volume': 'v'
    })

    # Insert into database
    with sqlite3.connect(db.db) as conn:
        # Ensure table exists
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ohlc (
                coin TEXT,
                gran TEXT,
                ts INTEGER,
                o REAL,
                h REAL,
                l REAL,
                c REAL,
                v REAL,
                PRIMARY KEY (coin, gran, ts)
            )
        """)

        # Insert rows
        rows = [('bitcoin', 'daily', r.ts, r.o, r.h, r.l, r.c, r.v) for r in df.itertuples()]
        conn.executemany(
            "INSERT OR REPLACE INTO ohlc VALUES (?,?,?,?,?,?,?,?)",
            rows
        )

    print(f"  Imported {len(df)} candles from cache", flush=True)
    return len(df)


def sync_new_data(db) -> int:
    """Fetch only new candles since last cached date."""
    # Get last timestamp in database
    with sqlite3.connect(db.db) as conn:
        row = conn.execute(
            "SELECT MAX(ts) FROM ohlc WHERE coin='bitcoin' AND gran='daily'"
        ).fetchone()
    last_ts = row[0] if row[0] else 0

    now = int(datetime.now(timezone.utc).timestamp())

    if last_ts >= now - 86400:  # Already up to date (within 1 day)
        print("  Already up to date", flush=True)
        return 0

    # Fetch new data
    start = last_ts + 1 if last_ts else now - (365 * 86400)  # Default: 1 year if no data
    print(f"  Fetching new data since {datetime.fromtimestamp(start).date()}...", flush=True)

    try:
        df = db.fetch_data("bitcoin", "daily", start, now)
        if not df.empty:
            saved = db.save_ohlc("bitcoin", "daily", df)
            print(f"  +{saved} new candles", flush=True)
            return saved
    except Exception as e:
        print(f"  Sync error: {e}", flush=True)
    return 0


def export_and_push_csv(db):
    """Export database to CSV and push to GitHub."""
    github_token = os.environ.get("GITHUB_TOKEN")
    if not github_token:
        print("  No GITHUB_TOKEN, skipping push", flush=True)
        return

    # Export from database
    with sqlite3.connect(db.db) as conn:
        df = pd.read_sql_query(
            "SELECT ts, o as open, h as high, l as low, c as close, v as volume "
            "FROM ohlc WHERE coin='bitcoin' AND gran='daily' ORDER BY ts",
            conn
        )

    if df.empty:
        return

    # Convert timestamp to date string
    df['date'] = pd.to_datetime(df['ts'], unit='s').dt.strftime('%Y-%m-%d')
    df = df[['date', 'open', 'high', 'low', 'close', 'volume']]

    csv_content = df.to_csv(index=False)

    # Save locally
    with open(CSV_FILENAME, 'w') as f:
        f.write(csv_content)

    # Push to GitHub
    repo = "nasserwahbeh/alphanatt-terminal"
    url = f"https://api.github.com/repos/{repo}/contents/cron/{CSV_FILENAME}"

    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json"
    }

    # Get current file SHA if exists
    response = requests.get(url, headers=headers)
    sha = response.json().get("sha") if response.status_code == 200 else None

    encoded_content = base64.b64encode(csv_content.encode()).decode()

    data = {
        "message": f"Update BTC OHLC cache - {datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
        "content": encoded_content,
    }
    if sha:
        data["sha"] = sha

    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        print(f"  Pushed {CSV_FILENAME} to GitHub", flush=True)
    else:
        print(f"  GitHub push failed: {response.status_code}", flush=True)


def main():
    """Sync BTC OHLC data using GitHub as persistent cache."""
    print(f"\n{'='*60}", flush=True)
    print(f"OHLC Sync - {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)
    print(f"{'='*60}", flush=True)

    db = get_db()

    # Step 1: Download cached data from GitHub
    fetch_csv_from_github()

    # Step 2: Import to SQLite
    import_csv_to_db(db)

    # Step 3: Sync new data from CoinGecko
    sync_new_data(db)

    # Step 4: Export and push updated CSV
    export_and_push_csv(db)

    # Summary
    with sqlite3.connect(db.db) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM ohlc WHERE coin='bitcoin' AND gran='daily'"
        ).fetchone()[0]
    print(f"\nBTC daily candles in database: {count}", flush=True)
    print("OHLC sync complete.", flush=True)


if __name__ == "__main__":
    main()
