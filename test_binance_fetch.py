
import ccxt
import pandas as pd
from datetime import datetime, timedelta, timezone
import time

def fetch_ohlcv_binance_debug(symbol: str, timeframe: str, since_hours: int):
    print(f"Testing fetch for {symbol} on timeframe {timeframe} for last {since_hours} hours")
    
    try:
        exchange = ccxt.binance({'enableRateLimit': True})
        # exchange.options['defaultType'] = 'future' # Maybe they want futures data?
    except Exception as e:
        print(f"Failed to initialize exchange: {e}")
        return

    since_dt = datetime.now(timezone.utc) - timedelta(hours=since_hours + 24)
    since_ms = int(since_dt.timestamp() * 1000)
    
    print(f"Since DT: {since_dt}, MS: {since_ms}")
    
    all_candles = []
    limit = 1000
    
    while True:
        try:
            print(f"Fetching from {since_ms}...")
            candles = exchange.fetch_ohlcv(symbol, timeframe, since=since_ms, limit=limit)
            
            if not candles:
                print("No candles returned.")
                break
            
            print(f"Fetched {len(candles)} candles. First: {candles[0][0]}, Last: {candles[-1][0]}")
            
            all_candles.extend(candles)
            
            last_ts = candles[-1][0]
            since_ms = last_ts + 1
            
            if len(candles) < limit:
                print("Reached end of data.")
                break
            
            time.sleep(exchange.rateLimit / 1000)
            
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            break
            
    print(f"Total candles: {len(all_candles)}")

if __name__ == "__main__":
    fetch_ohlcv_binance_debug("BTC/USDT", "1h", 720)
