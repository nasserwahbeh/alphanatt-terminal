"""
Implied Volatility Heatmap API Router
Glassnode-style IV visualization using Deribit options data
Shows current IV surface + historical DVOL for visual context

Data Sources:
- Deribit: Options IV data, DVOL index, BTC price history
- CoinGecko Pro: Fallback for BTC OHLC (180 days max on Basic plan)
- ccxt (Binance): Secondary fallback for BTC OHLC
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import httpx
import asyncio
import ccxt
import time

# Import CoinGecko service for price data fallback
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
try:
    from backend.services.coingecko_service import get_ohlc_data
    HAS_COINGECKO = True
except ImportError:
    HAS_COINGECKO = False

router = APIRouter()

# Deribit API endpoints
DERIBIT_API = "https://www.deribit.com/api/v2"

# Maturity configurations: (days_ahead_min, days_ahead_max, label)
# Note: Deribit typically offers options up to ~9 months out
MATURITIES = {
    "1m": (7, 45, "1 Month"),
    "3m": (60, 120, "3 Months"),
    "6m": (150, 210, "6 Months"),
}


class IVHeatmapResponse(BaseModel):
    heatmap: List[List[float]]
    moneyness_levels: List[float]
    timestamps: List[str]
    price_data: List[Dict[str, Any]]
    current_price: float
    current_atm_iv: Optional[float]
    maturity: str
    maturity_label: str
    last_updated: str


async def fetch_deribit_data(endpoint: str, params: dict) -> dict:
    """Fetch data from Deribit public API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        url = f"{DERIBIT_API}{endpoint}"
        response = await client.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if "result" in data:
            return data["result"]
        return data


async def get_btc_index_price() -> float:
    """Get current BTC index price from Deribit."""
    data = await fetch_deribit_data("/public/get_index_price", {"index_name": "btc_usd"})
    return data["index_price"]


async def get_options_instruments(currency: str = "BTC") -> List[dict]:
    """Get all available BTC options instruments."""
    data = await fetch_deribit_data("/public/get_instruments", {
        "currency": currency,
        "kind": "option",
        "expired": "false"
    })
    return data


async def get_book_summary_by_currency(currency: str = "BTC") -> List[dict]:
    """Get order book summary for all options (includes IV data)."""
    data = await fetch_deribit_data("/public/get_book_summary_by_currency", {
        "currency": currency,
        "kind": "option"
    })
    return data


async def get_volatility_index_data(currency: str = "BTC", days: int = 365) -> List[dict]:
    """Get historical DVOL (30-day implied volatility index) data."""
    end_ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    start_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)
    
    data = await fetch_deribit_data("/public/get_volatility_index_data", {
        "currency": currency,
        "start_timestamp": start_ts,
        "end_timestamp": end_ts,
        "resolution": "1D"  # Daily resolution
    })
    return data


def parse_instrument_name(name: str) -> dict:
    """Parse Deribit option instrument name.
    Format: BTC-27DEC24-100000-C
    Returns: {expiry_date, strike, option_type}
    """
    parts = name.split("-")
    if len(parts) != 4:
        return None
    
    try:
        expiry_str = parts[1]
        strike = float(parts[2])
        option_type = parts[3]  # C or P
        
        # Parse expiry date (format: 27DEC24)
        day = int(expiry_str[:2])
        month_str = expiry_str[2:5]
        year = int("20" + expiry_str[5:7])
        
        months = {
            "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
            "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12
        }
        month = months.get(month_str, 1)
        
        expiry_date = datetime(year, month, day, tzinfo=timezone.utc)
        
        return {
            "expiry_date": expiry_date,
            "strike": strike,
            "option_type": option_type
        }
    except Exception:
        return None


async def get_btc_price_history_deribit(days: int = 730) -> pd.DataFrame:
    """Fetch BTC price history from Deribit's TradingView chart API."""
    try:
        end_ts = int(datetime.now(timezone.utc).timestamp() * 1000)
        start_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)
        
        print(f"[IV Heatmap] Fetching BTC price from Deribit TradingView API...")
        data = await fetch_deribit_data("/public/get_tradingview_chart_data", {
            "instrument_name": "BTC_USDC",
            "start_timestamp": start_ts,
            "end_timestamp": end_ts,
            "resolution": "1D"
        })
        
        if not data or 'ticks' not in data:
            raise Exception("No ticks in Deribit response")
        
        ticks = data['ticks']
        opens = data.get('open', [])
        highs = data.get('high', [])
        lows = data.get('low', [])
        closes = data.get('close', [])
        
        if not ticks or not closes:
            raise Exception("Empty price data from Deribit")
        
        records = []
        for i, tick in enumerate(ticks):
            if i < len(closes):
                date_str = datetime.fromtimestamp(tick / 1000, tz=timezone.utc).strftime('%Y-%m-%d')
                records.append({
                    'timestamp': pd.Timestamp(tick, unit='ms', tz='UTC'),
                    'open': opens[i] if i < len(opens) else closes[i],
                    'high': highs[i] if i < len(highs) else closes[i],
                    'low': lows[i] if i < len(lows) else closes[i],
                    'close': closes[i],
                    'volume': 0,
                    'date': date_str
                })
        
        df = pd.DataFrame(records)
        print(f"[IV Heatmap] Got {len(df)} price points from Deribit")
        return df
        
    except Exception as e:
        print(f"[IV Heatmap] Deribit price fetch failed: {e}")
        return pd.DataFrame()


def get_btc_ohlc_history_sync(days: int = 365) -> pd.DataFrame:
    """Sync fallback: Fetch BTC OHLC data. 
    
    Priority: 1) CoinGecko Pro API (180 days max), 2) ccxt Binance
    """
    
    # Try CoinGecko Pro API first (faster, no exchange connection needed)
    if HAS_COINGECKO:
        try:
            print(f"[IV Heatmap] Fallback: Fetching BTC OHLC from CoinGecko Pro...")
            # CoinGecko Basic plan: 180 days max for OHLC
            cg_days = min(days, 180)
            df = get_ohlc_data("bitcoin", days=cg_days)
            
            if not df.empty:
                # Add date column
                df['date'] = df.index.strftime('%Y-%m-%d')
                df = df.reset_index()
                df = df.rename(columns={'index': 'timestamp'})
                print(f"[IV Heatmap] Got {len(df)} candles from CoinGecko")
                return df
        except Exception as e:
            print(f"[IV Heatmap] CoinGecko Pro failed: {e}")
    
    # Fallback: Try Binance via ccxt
    try:
        print(f"[IV Heatmap] Fallback: Fetching BTC OHLC from Binance...")
        exchange = ccxt.binance({
            'enableRateLimit': True,
            'timeout': 30000,
        })
        exchange.load_markets()
        
        since_dt = datetime.now(timezone.utc) - timedelta(days=days + 10)
        since_ms = int(since_dt.timestamp() * 1000)
        
        all_candles = []
        limit = 1000
        
        while True:
            candles = exchange.fetch_ohlcv("BTC/USDT", "1d", since=since_ms, limit=limit)
            
            if not candles:
                break
            
            all_candles.extend(candles)
            last_ts = candles[-1][0]
            since_ms = last_ts + 1
            
            if len(candles) < limit:
                break
            
            time.sleep(exchange.rateLimit / 1000)
        
        if not all_candles:
            raise Exception("No candles returned from Binance")
        
        df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
        df['date'] = df['timestamp'].dt.strftime('%Y-%m-%d')
        df = df.tail(days)
        
        print(f"[IV Heatmap] Got {len(df)} candles from Binance")
        return df
        
    except Exception as e:
        print(f"[IV Heatmap] Binance also failed: {e}")
        return pd.DataFrame()


async def build_iv_heatmap(maturity: str = "3m") -> dict:
    """Build the IV heatmap data structure."""
    
    if maturity not in MATURITIES:
        maturity = "3m"
    
    days_min, days_max, mat_label = MATURITIES[maturity]
    
    # Fetch data concurrently including BTC price from Deribit
    index_price_task = get_btc_index_price()
    instruments_task = get_options_instruments()
    book_summary_task = get_book_summary_by_currency()
    dvol_task = get_volatility_index_data(days=730)  # 2 years of DVOL
    btc_price_task = get_btc_price_history_deribit(days=730)  # Use Deribit for price too
    
    index_price, instruments, book_summary, dvol_data, btc_history = await asyncio.gather(
        index_price_task, instruments_task, book_summary_task, dvol_task, btc_price_task
    )
    
    # If Deribit price fetch failed, try sync fallbacks
    if len(btc_history) == 0:
        print("[IV Heatmap] Deribit price empty, trying sync fallbacks...")
        btc_history = get_btc_ohlc_history_sync(days=730)
    
    # Filter options by maturity
    now = datetime.now(timezone.utc)
    target_min_date = now + timedelta(days=days_min)
    target_max_date = now + timedelta(days=days_max)
    
    # Build instrument lookup with IV data
    iv_by_instrument = {}
    for item in book_summary:
        if item.get("mark_iv"):
            iv_by_instrument[item["instrument_name"]] = item["mark_iv"]
    
    # Collect IV data by moneyness for current surface
    current_iv_surface = []
    
    for inst in instruments:
        parsed = parse_instrument_name(inst["instrument_name"])
        if not parsed:
            continue
        
        expiry = parsed["expiry_date"]
        if not (target_min_date <= expiry <= target_max_date):
            continue
        
        iv = iv_by_instrument.get(inst["instrument_name"])
        if not iv or iv <= 0:
            continue
        
        strike = parsed["strike"]
        moneyness = ((strike / index_price) - 1) * 100  # As percentage
        
        # Filter to reasonable moneyness range (-60% to +60%)
        if -60 <= moneyness <= 60:
            current_iv_surface.append({
                "moneyness": moneyness,
                "iv": iv,
                "strike": strike,
                "expiry": expiry,
                "type": parsed["option_type"]
            })
    
    # Create moneyness buckets for the heatmap
    moneyness_levels = np.linspace(-50, 50, 51).tolist()  # -50% to +50% in 2% steps
    
    # Process DVOL historical data
    # DVOL API returns: {data: [[timestamp, open, high, low, close], ...], continuation: ...}
    dvol_records = []
    if isinstance(dvol_data, dict) and 'data' in dvol_data:
        for item in dvol_data['data']:
            if isinstance(item, list) and len(item) >= 5:
                dvol_records.append({
                    'timestamp': item[0],
                    'dvol_open': item[1],
                    'dvol_high': item[2],
                    'dvol_low': item[3],
                    'dvol_close': item[4]
                })
    elif isinstance(dvol_data, list):
        # Handle case where data is already a list
        for item in dvol_data:
            if isinstance(item, list) and len(item) >= 5:
                dvol_records.append({
                    'timestamp': item[0],
                    'dvol_open': item[1],
                    'dvol_high': item[2],
                    'dvol_low': item[3],
                    'dvol_close': item[4]
                })
    
    dvol_df = pd.DataFrame(dvol_records)
    if len(dvol_df) > 0:
        dvol_df['date'] = pd.to_datetime(dvol_df['timestamp'], unit='ms').dt.strftime('%Y-%m-%d')
    
    # Build heatmap using DVOL as proxy for historical ATM IV
    # And spread it across moneyness using typical volatility smile shape
    n_moneyness = len(moneyness_levels)
    
    if len(dvol_df) > 0 and 'dvol_close' in dvol_df.columns:
        n_timestamps = len(dvol_df)
        heatmap = np.zeros((n_moneyness, n_timestamps))
        timestamps = dvol_df['date'].tolist()
        
        for i, row in dvol_df.iterrows():
            atm_iv = row['dvol_close']  # DVOL is a good proxy for ATM IV
            
            # Apply volatility smile: IV increases as we move away from ATM
            # Using a simplified quadratic smile model
            for j, moneyness in enumerate(moneyness_levels):
                # Smile effect: IV = ATM_IV * (1 + k * moneyness^2)
                # k is typically higher for puts (negative moneyness) - skew effect
                smile_factor = 1 + 0.0003 * (moneyness ** 2)
                
                # Add skew: puts typically have higher IV
                if moneyness < 0:
                    smile_factor += 0.001 * abs(moneyness)
                
                heatmap[j, i] = atm_iv * smile_factor
    else:
        # Fallback: create a simple heatmap from current surface only
        n_timestamps = 365
        heatmap = np.zeros((n_moneyness, n_timestamps))
        timestamps = [(now - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(n_timestamps-1, -1, -1)]
        
        # Fill with current IV surface data (just the last column)
        for pt in current_iv_surface:
            closest_idx = np.argmin(np.abs(np.array(moneyness_levels) - pt['moneyness']))
            heatmap[closest_idx, -1] = max(heatmap[closest_idx, -1], pt['iv'])
    
    # Normalize heatmap for visualization
    if heatmap.max() > 0:
        heatmap_normalized = heatmap / heatmap.max()
    else:
        heatmap_normalized = heatmap
    
    # Get price data for overlay
    price_data = []
    if len(btc_history) > 0:
        for _, row in btc_history.iterrows():
            price_data.append({
                'date': row['date'],
                'close': float(row['close']),
                'high': float(row['high']),
                'low': float(row['low'])
            })
    
    # Calculate current ATM IV
    current_atm_iv = None
    atm_options = [p for p in current_iv_surface if abs(p['moneyness']) < 5]
    if atm_options:
        current_atm_iv = np.mean([p['iv'] for p in atm_options])
    
    return {
        "heatmap": heatmap_normalized.tolist(),
        "moneyness_levels": moneyness_levels,
        "timestamps": timestamps,
        "price_data": price_data,
        "current_price": index_price,
        "current_atm_iv": current_atm_iv,
        "maturity": maturity,
        "maturity_label": mat_label,
        "last_updated": datetime.now(timezone.utc).isoformat()
    }


@router.get("/data")
async def get_iv_heatmap_data(
    maturity: str = Query(default="3m", description="Maturity window (1m, 3m, 6m)")
):
    """Get IV heatmap data for the specified maturity."""
    try:
        data = await build_iv_heatmap(maturity)
        return data
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Deribit API error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/current-surface")
async def get_current_iv_surface(
    maturity: str = Query(default="3m", description="Maturity window (1m, 3m, 6m)")
):
    """Get just the current IV surface (no historical data)."""
    try:
        if maturity not in MATURITIES:
            maturity = "3m"
        
        days_min, days_max, mat_label = MATURITIES[maturity]
        
        index_price = await get_btc_index_price()
        instruments = await get_options_instruments()
        book_summary = await get_book_summary_by_currency()
        
        now = datetime.now(timezone.utc)
        target_min_date = now + timedelta(days=days_min)
        target_max_date = now + timedelta(days=days_max)
        
        iv_by_instrument = {}
        for item in book_summary:
            if item.get("mark_iv"):
                iv_by_instrument[item["instrument_name"]] = item["mark_iv"]
        
        surface_data = []
        for inst in instruments:
            parsed = parse_instrument_name(inst["instrument_name"])
            if not parsed:
                continue
            
            expiry = parsed["expiry_date"]
            if not (target_min_date <= expiry <= target_max_date):
                continue
            
            iv = iv_by_instrument.get(inst["instrument_name"])
            if not iv or iv <= 0:
                continue
            
            strike = parsed["strike"]
            moneyness = ((strike / index_price) - 1) * 100
            
            if -60 <= moneyness <= 60:
                surface_data.append({
                    "moneyness": round(moneyness, 2),
                    "iv": round(iv, 2),
                    "strike": strike,
                    "type": parsed["option_type"],
                    "expiry": expiry.strftime('%Y-%m-%d')
                })
        
        # Sort by moneyness
        surface_data.sort(key=lambda x: x['moneyness'])
        
        return {
            "surface": surface_data,
            "current_price": index_price,
            "maturity": maturity,
            "maturity_label": mat_label,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
