"""
Daily Update Script for Crypto Breadth50 Indicator
===================================================
Computes Breadth50 = % of top 250 tokens above their 50-day EMA.
Historical data from Jan 1, 2018 to today.

First run: Full historical backfill (~250 API calls, ~30 min with rate limiting)
Subsequent runs: Incremental update (just fetch new data)

Usage:
    python daily_update_breadth.py

This generates: crypto_breadth_results.csv
"""

import pandas as pd
import numpy as np
import os
import time
import requests
from datetime import datetime, timezone, timedelta
from pathlib import Path

# CoinGecko client (copied from backend/)
from coingecko_client import get_db

CSV_FILENAME = "crypto_breadth_results.csv"
GITHUB_RAW_URL = "https://raw.githubusercontent.com/nasserwahbeh/alphanatt-terminal/main/cron/crypto_breadth_results.csv"

# Use naive datetime for comparison with pandas (pandas dates are tz-naive by default)
START_DATE = datetime(2018, 1, 1)
START_DATE_TZ = datetime(2018, 1, 1, tzinfo=timezone.utc)  # For API timestamp calculations

# For incremental updates, only fetch this many days of price data (enough for EMA50)
INCREMENTAL_LOOKBACK_DAYS = 100

# Tokens to exclude (stablecoins, wrapped tokens)
EXCLUDE_TOKENS = {
    'tether', 'usd-coin', 'dai', 'binance-usd', 'trueusd', 'pax-dollar',
    'frax', 'usdd', 'gemini-dollar', 'first-digital-usd', 'pyusd',
    'wrapped-bitcoin', 'wrapped-steth', 'wrapped-eeth', 'staked-ether',
    'binance-peg-weth', 'bridged-usdc-polygon-pos-bridge'
}


def fetch_csv_from_github() -> bool:
    """
    Download existing breadth CSV from GitHub if local doesn't exist.
    This enables incremental updates on stateless Railway deployments.
    """
    if os.path.exists(CSV_FILENAME):
        return True  # Already have local copy

    print(f"Fetching existing CSV from GitHub...", flush=True)
    try:
        response = requests.get(GITHUB_RAW_URL, timeout=30)
        if response.status_code == 200:
            with open(CSV_FILENAME, 'w') as f:
                f.write(response.text)
            print(f"  Downloaded {len(response.text)} bytes", flush=True)
            return True
        else:
            print(f"  GitHub fetch failed: {response.status_code}", flush=True)
            return False
    except Exception as e:
        print(f"  GitHub fetch error: {e}", flush=True)
        return False


def get_top_250_tokens() -> list:
    """Fetch current top 250 tokens by market cap."""
    print("Fetching top 250 tokens by market cap...", flush=True)
    db = get_db()
    coins = db.get_top_coins_list(250)

    if not coins:
        raise ValueError("No coins returned from CoinGecko API")

    # Filter out excluded tokens
    filtered = [c for c in coins if c["id"] not in EXCLUDE_TOKENS]
    print(f"  {len(filtered)} tokens after filtering out stablecoins/wrapped", flush=True)
    return filtered


def fetch_coin_history(coin_id: str, db) -> pd.DataFrame:
    """
    Fetch full historical daily prices for a coin.
    Uses cache in database, only fetches missing data.
    """
    from_ts = int(START_DATE_TZ.timestamp())
    to_ts = int(datetime.now(timezone.utc).timestamp())

    # Check cache first
    cached = db.get_breadth_prices(coin_id, START_DATE.strftime("%Y-%m-%d"))

    if not cached.empty:
        # Check if we have recent data
        cached['date'] = pd.to_datetime(cached['date'])
        last_date = cached['date'].max()
        days_since_last = (datetime.now(timezone.utc) - last_date.replace(tzinfo=timezone.utc)).days

        if days_since_last <= 1:
            # Up to date
            return cached

        # Only fetch new data since last cached date
        from_ts = int((last_date + timedelta(days=1)).replace(tzinfo=timezone.utc).timestamp())

    # Fetch from API
    new_df = db.get_coin_historical_prices(coin_id, from_ts, to_ts)

    if not new_df.empty:
        db.save_breadth_prices(coin_id, new_df)
        # Merge with cache
        if not cached.empty:
            cached['date'] = pd.to_datetime(cached['date']).dt.date
            new_df['date'] = pd.to_datetime(new_df['date']).dt.date if not isinstance(new_df['date'].iloc[0], type(cached['date'].iloc[0])) else new_df['date']
            combined = pd.concat([cached, new_df]).drop_duplicates(subset=['date'])
            return combined.sort_values('date').reset_index(drop=True)
        return new_df
    elif not cached.empty:
        return cached

    return pd.DataFrame()


def calculate_ema50(prices: pd.Series) -> pd.Series:
    """Calculate 50-day Exponential Moving Average."""
    return prices.ewm(span=50, adjust=False).mean()


def calculate_breadth50_series(token_prices: dict, btc_df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate daily Breadth50 values.

    For each date:
    1. For each token with 50+ days of data, calculate EMA50
    2. Check if current price > EMA50
    3. Breadth50 = tokens_above / tokens_tracked

    Args:
        token_prices: Dict of {coin_id: DataFrame with date, price columns}
        btc_df: DataFrame with BTC prices for overlay

    Returns:
        DataFrame with columns: date, breadth50, btc_price, tokens_tracked, tokens_above_ema
    """
    print("\nCalculating Breadth50 series...", flush=True)

    # Get all unique dates from 2018-01-01 onwards
    all_dates = set()
    for coin_id, df in token_prices.items():
        if not df.empty:
            dates = pd.to_datetime(df['date'])
            dates = dates[dates >= START_DATE]
            all_dates.update(dates.tolist())

    all_dates = sorted(all_dates)
    print(f"  Date range: {all_dates[0].strftime('%Y-%m-%d')} to {all_dates[-1].strftime('%Y-%m-%d')}", flush=True)
    print(f"  Total days: {len(all_dates)}", flush=True)

    # Prepare BTC price lookup
    btc_lookup = {}
    if not btc_df.empty:
        btc_df_copy = btc_df.copy()
        btc_df_copy['date'] = pd.to_datetime(btc_df_copy['date'])
        for _, row in btc_df_copy.iterrows():
            btc_lookup[row['date'].strftime('%Y-%m-%d')] = row['price']

    # Pre-process token data for efficiency
    token_data = {}
    for coin_id, df in token_prices.items():
        if df.empty:
            continue
        df_copy = df.copy()
        df_copy['date'] = pd.to_datetime(df_copy['date'])
        df_copy = df_copy.sort_values('date').reset_index(drop=True)
        df_copy['ema50'] = calculate_ema50(df_copy['price'])
        token_data[coin_id] = df_copy.set_index('date')

    print(f"  Processing {len(token_data)} tokens with valid price data...", flush=True)

    results = []
    progress_interval = max(1, len(all_dates) // 20)

    for i, date in enumerate(all_dates):
        if i % progress_interval == 0:
            progress = (i / len(all_dates)) * 100
            print(f"    Progress: {progress:.0f}%", flush=True)

        tokens_tracked = 0
        tokens_above_ema = 0

        for coin_id, df in token_data.items():
            # Get data up to this date
            df_to_date = df[df.index <= date]

            if len(df_to_date) < 50:
                continue  # Not enough data for valid EMA50

            current_price = df_to_date['price'].iloc[-1]
            current_ema = df_to_date['ema50'].iloc[-1]

            tokens_tracked += 1
            if current_price > current_ema:
                tokens_above_ema += 1

        # Calculate breadth
        breadth50 = tokens_above_ema / tokens_tracked if tokens_tracked > 0 else 0

        # Get BTC price for this date
        date_str = date.strftime('%Y-%m-%d')
        btc_price = btc_lookup.get(date_str)

        results.append({
            'date': date_str,
            'breadth50': breadth50,
            'btc_price': btc_price,
            'tokens_tracked': tokens_tracked,
            'tokens_above_ema': tokens_above_ema
        })

    print(f"    Progress: 100%", flush=True)

    df_results = pd.DataFrame(results)
    # Keep rows even without BTC price, but forward-fill BTC price
    df_results['btc_price'] = df_results['btc_price'].ffill().bfill()

    return df_results


def fetch_recent_prices(coin_id: str, db, days: int = INCREMENTAL_LOOKBACK_DAYS) -> pd.DataFrame:
    """
    Fetch recent price data for a coin (last N days only).
    Uses CoinGecko API directly - designed for incremental updates.
    """
    from_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
    to_ts = int(datetime.now(timezone.utc).timestamp())

    try:
        df = db.get_coin_historical_prices(coin_id, from_ts, to_ts)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
        return df
    except Exception as e:
        return pd.DataFrame()


def run_incremental_breadth(existing_df: pd.DataFrame, db) -> pd.DataFrame:
    """
    Incremental update: append new day(s) by fetching fresh prices from API.
    Only fetches last 100 days of prices (enough for EMA50 calculation).

    This works on stateless Railway deployments without SQLite cache.
    """
    last_date_str = existing_df['date'].iloc[-1]
    last_date = pd.to_datetime(last_date_str)
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    # Check if we need to add new dates
    new_dates = pd.date_range(last_date + timedelta(days=1), today, freq='D')
    if len(new_dates) == 0:
        print("  No new dates to process", flush=True)
        return existing_df

    print(f"  Adding {len(new_dates)} new day(s): {new_dates[0].strftime('%Y-%m-%d')} to {new_dates[-1].strftime('%Y-%m-%d')}", flush=True)

    # Get top 250 tokens (current market cap ranking)
    tokens = get_top_250_tokens()
    print(f"  Fetching {INCREMENTAL_LOOKBACK_DAYS}-day prices for {len(tokens)} tokens...", flush=True)

    # Fetch recent prices for each token
    token_data = {}
    btc_prices = None

    for i, token in enumerate(tokens):
        coin_id = token["id"]
        if (i + 1) % 50 == 0:
            print(f"    Fetched {i + 1}/{len(tokens)} tokens", flush=True)

        df = fetch_recent_prices(coin_id, db, INCREMENTAL_LOOKBACK_DAYS)
        if not df.empty and len(df) >= 50:
            df['ema50'] = calculate_ema50(df['price'])
            token_data[coin_id] = df.set_index('date')

            # Capture BTC prices for overlay
            if coin_id == "bitcoin":
                btc_prices = df.copy()

        time.sleep(0.05)  # Small buffer for rate limiting

    print(f"  Loaded price data for {len(token_data)} tokens with 50+ days", flush=True)

    # Build BTC price lookup
    btc_lookup = {}
    if btc_prices is not None:
        for _, row in btc_prices.iterrows():
            btc_lookup[row['date'].strftime('%Y-%m-%d')] = row['price']

    # Calculate breadth for new dates
    new_rows = []
    for date in new_dates:
        tokens_tracked = 0
        tokens_above_ema = 0

        for coin_id, df in token_data.items():
            df_to_date = df[df.index <= date]
            if len(df_to_date) < 50:
                continue  # Need 50 days for valid EMA

            current_price = df_to_date['price'].iloc[-1]
            current_ema = df_to_date['ema50'].iloc[-1]

            tokens_tracked += 1
            if current_price > current_ema:
                tokens_above_ema += 1

        breadth50 = tokens_above_ema / tokens_tracked if tokens_tracked > 0 else 0
        date_str = date.strftime('%Y-%m-%d')

        new_rows.append({
            'date': date_str,
            'breadth50': breadth50,
            'btc_price': btc_lookup.get(date_str),
            'tokens_tracked': tokens_tracked,
            'tokens_above_ema': tokens_above_ema
        })

    new_df = pd.DataFrame(new_rows)
    result = pd.concat([existing_df, new_df], ignore_index=True)
    result['btc_price'] = result['btc_price'].ffill()
    return result


def update_github_file(filename: str, content: str):
    """Push CSV to GitHub."""
    github_token = os.environ.get("GITHUB_TOKEN")
    if not github_token:
        print("WARNING: No GITHUB_TOKEN found. Cannot push to GitHub.", flush=True)
        return False

    repo = "nasserwahbeh/alphanatt-terminal"
    url = f"https://api.github.com/repos/{repo}/contents/{filename}"

    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json"
    }

    # Get current file SHA if exists
    response = requests.get(url, headers=headers)
    sha = response.json().get("sha") if response.status_code == 200 else None

    import base64
    encoded_content = base64.b64encode(content.encode()).decode()

    data = {
        "message": f"Update {filename} - {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "content": encoded_content,
    }
    if sha:
        data["sha"] = sha

    response = requests.put(url, headers=headers, json=data)
    if response.status_code in [200, 201]:
        print(f"Successfully pushed {filename} to GitHub", flush=True)
        return True
    else:
        print(f"Failed to push to GitHub: {response.status_code}", flush=True)
        print(response.text, flush=True)
        return False


def run_full_rebuild(db) -> pd.DataFrame:
    """Run full breadth calculation fetching all token prices."""
    # Step 1: Get current top 250 tokens
    tokens = get_top_250_tokens()

    # Step 2: Fetch/update historical prices for each token
    print("\nFetching historical prices for each token...", flush=True)
    token_prices = {}

    for i, token in enumerate(tokens):
        coin_id = token["id"]
        print(f"  [{i+1}/{len(tokens)}] {coin_id}...", end=" ", flush=True)

        try:
            df = fetch_coin_history(coin_id, db)
            if not df.empty:
                token_prices[coin_id] = df
                print(f"{len(df)} days", flush=True)
            else:
                print("no data", flush=True)
        except Exception as e:
            print(f"error: {e}", flush=True)

        # Rate limiting handled by coingecko_client, but add small buffer
        time.sleep(0.05)

    print(f"\nLoaded price data for {len(token_prices)} tokens", flush=True)

    # Step 3: Fetch BTC prices for overlay
    print("\nFetching BTC prices for overlay...", flush=True)
    btc_df = fetch_coin_history("bitcoin", db)
    print(f"  BTC data: {len(btc_df)} days", flush=True)

    # Step 4: Calculate Breadth50 time series
    return calculate_breadth50_series(token_prices, btc_df)


def main():
    print("=" * 70, flush=True)
    print("CRYPTO BREADTH50 - DAILY UPDATE", flush=True)
    print("=" * 70, flush=True)
    print(f"Started at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)

    db = get_db()
    results_df = None

    # Try to fetch existing CSV from GitHub if not present locally
    # This enables incremental updates on stateless Railway deployments
    fetch_csv_from_github()

    # Try incremental update first (fast path - only fetches 100 days of prices)
    if os.path.exists(CSV_FILENAME):
        try:
            existing = pd.read_csv(CSV_FILENAME)
            last_date = pd.to_datetime(existing['date'].iloc[-1]).date()
            today = datetime.now(timezone.utc).date()
            days_behind = (today - last_date).days

            if days_behind <= 14:
                print(f"\nTrying incremental update ({days_behind} day(s) behind)...", flush=True)
                results_df = run_incremental_breadth(existing, db)
                if results_df is not None:
                    print("✅ Incremental update successful!", flush=True)
            else:
                print(f"\nData is {days_behind} days behind (>14), running full rebuild...", flush=True)
        except Exception as e:
            print(f"\nIncremental update failed: {e}", flush=True)
            print("Falling back to full rebuild...", flush=True)

    # Fall back to full rebuild if incremental didn't work
    if results_df is None:
        print("\nRunning full rebuild (this may take several minutes)...", flush=True)
        results_df = run_full_rebuild(db)

    # Save to CSV
    csv_content = results_df.to_csv(index=False)

    # Save locally
    with open(CSV_FILENAME, 'w') as f:
        f.write(csv_content)
    print(f"\n✅ Saved locally: {CSV_FILENAME}", flush=True)

    # Push to GitHub
    update_github_file(CSV_FILENAME, csv_content)
    update_github_file(f"backend/{CSV_FILENAME}", csv_content)

    # Summary
    latest = results_df.iloc[-1]
    print("\n" + "=" * 50, flush=True)
    print("SUMMARY", flush=True)
    print("=" * 50, flush=True)
    print(f"Date range: {results_df['date'].iloc[0]} to {results_df['date'].iloc[-1]}", flush=True)
    print(f"Total rows: {len(results_df)}", flush=True)
    print(f"Current Breadth50: {latest['breadth50']:.1%}", flush=True)
    print(f"Tokens tracked: {int(latest['tokens_tracked'])}", flush=True)
    print(f"Tokens above EMA50: {int(latest['tokens_above_ema'])}", flush=True)
    if pd.notna(latest['btc_price']):
        print(f"BTC Price: ${latest['btc_price']:,.0f}", flush=True)
    print(f"\nCompleted at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", flush=True)


if __name__ == "__main__":
    main()
