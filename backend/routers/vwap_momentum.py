"""
Combined VWAP Momentum (MVRV Z-Score) Router
=============================================
Aggregates VWAP MVRV Z-Scores across top cryptocurrencies by market cap
to create a comprehensive market valuation indicator.

Based on ChatInspect's Combined VWAP MVRV Z-Score indicator.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
import time

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from services.coingecko_service import get_btc_price_history, get_coingecko_client

router = APIRouter()

# ============================================
# Response Cache (5-minute TTL)
# ============================================
_response_cache: Dict[str, dict] = {}
_cache_ttl = 300  # 5 minutes


# ============================================
# Response Models
# ============================================

class ZScoreDataPoint(BaseModel):
    date: str
    z_score: float
    price: Optional[float] = None


class VWAPMomentumResponse(BaseModel):
    data: List[ZScoreDataPoint]
    current_z_score: float
    current_zone: str
    zone_color: str
    assets_analyzed: int
    vwap_period: int
    last_updated: str


# ============================================
# Z-Score Zone Classification
# ============================================

def get_zone_info(z_score: float) -> tuple[str, str]:
    """Get zone name and color based on Z-Score value."""
    if z_score < -2:
        return "Extreme Oversold", "#22c55e"  # Green
    elif z_score < -1:
        return "Oversold", "#84cc16"  # Yellow-green
    elif z_score < 1:
        return "Neutral", "#eab308"  # Yellow
    elif z_score < 2:
        return "Overbought", "#f97316"  # Orange
    else:
        return "Extreme Overbought", "#ef4444"  # Red


# ============================================
# VWAP Z-Score Calculation
# ============================================

def calculate_vwap(prices: pd.Series, volumes: pd.Series, period: int = 155) -> pd.Series:
    """
    Calculate Volume-Weighted Average Price over a rolling period.
    
    VWAP = Σ(Price × Volume) / Σ(Volume)
    """
    price_volume = prices * volumes
    vwap = price_volume.rolling(window=period).sum() / volumes.rolling(window=period).sum()
    return vwap


def calculate_vwap_zscore(prices: pd.Series, volumes: pd.Series, period: int = 155) -> pd.Series:
    """
    Calculate VWAP MVRV Z-Score for a single asset.
    
    Z = (Price - VWAP) / StdDev(Price - VWAP)
    
    Uses expanding window for mean and std calculation to match ChatInspect methodology.
    """
    vwap = calculate_vwap(prices, volumes, period)
    
    # Price deviation from VWAP
    deviation = prices - vwap
    
    # Expanding window statistics (cumulative mean and std)
    expanding_mean = deviation.expanding().mean()
    expanding_std = deviation.expanding().std()
    
    # Z-Score calculation
    z_score = (deviation - expanding_mean) / expanding_std
    
    return z_score


def calculate_weighted_zscore(
    coin_zscores: Dict[str, pd.Series],
    coin_market_caps: Dict[str, float]
) -> pd.Series:
    """
    Calculate market-cap weighted average of individual Z-Scores.
    """
    if not coin_zscores:
        return pd.Series()
    
    # Align all Z-Scores to common dates
    df = pd.DataFrame(coin_zscores)
    
    # Get market cap weights
    total_mcap = sum(coin_market_caps.values())
    weights = {coin: mcap / total_mcap for coin, mcap in coin_market_caps.items()}
    
    # Calculate weighted average
    weighted_sum = pd.Series(0.0, index=df.index)
    for coin in df.columns:
        if coin in weights:
            weighted_sum += df[coin].fillna(0) * weights[coin]
    
    return weighted_sum


# ============================================
# API Endpoints
# ============================================

@router.get("/data", response_model=VWAPMomentumResponse)
async def get_vwap_momentum_data(
    n_coins: int = 50,
    vwap_period: int = 155,
    days: int = 365
):
    """
    Get Combined VWAP MVRV Z-Score data.
    
    Args:
        n_coins: Number of top coins to analyze (default 50)
        vwap_period: VWAP calculation period in days (default 155)
        days: Number of days of data to return (default 365)
    """
    try:
        # Check cache first
        cache_key = f"{n_coins}_{vwap_period}_{days}"
        if cache_key in _response_cache:
            cached = _response_cache[cache_key]
            if time.time() - cached["timestamp"] < _cache_ttl:
                print(f"Returning cached VWAP momentum data (age: {int(time.time() - cached['timestamp'])}s)")
                return cached["response"]
            else:
                del _response_cache[cache_key]  # Expired
        
        client = get_coingecko_client()
        
        # Get top coins by market cap
        print(f"Fetching top {n_coins} coins...")
        top_coins = client.get_top_coins(n_coins)
        
        # Filter out stablecoins
        stablecoins = {"usdt", "usdc", "busd", "dai", "tusd", "usdp", "usdd", "frax", "fdusd", "pyusd", "usde"}
        filtered_coins = [c for c in top_coins if c["symbol"].lower() not in stablecoins]
        
        print(f"Analyzing {len(filtered_coins)} coins (excluding stablecoins)...")
        
        # Date range for historical data
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # Need extra days for VWAP calculation warmup
        start_date = (datetime.now(timezone.utc) - timedelta(days=days + vwap_period + 50)).strftime("%Y-%m-%d")
        
        # Collect Z-Scores and market caps
        coin_zscores = {}
        coin_market_caps = {}
        
        for coin in filtered_coins:
            try:
                # Fetch historical data (uses SQLite cache)
                df = client.get_historical_prices(coin["id"], start_date, end_date)
                
                if df.empty or len(df) < vwap_period:
                    print(f"  Skipping {coin['symbol']}: insufficient data")
                    continue
                
                prices = df["price"]
                volumes = df["volume"]
                
                # Calculate Z-Score
                z_score = calculate_vwap_zscore(prices, volumes, vwap_period)
                
                if z_score.notna().sum() > 0:
                    coin_zscores[coin["symbol"]] = z_score
                    coin_market_caps[coin["symbol"]] = coin["market_cap"]
                    print(f"  ✓ {coin['symbol']}: {len(z_score.dropna())} data points")
                    
            except Exception as e:
                print(f"  Error processing {coin['symbol']}: {e}")
                continue
        
        if not coin_zscores:
            raise HTTPException(status_code=500, detail="No valid coin data available")
        
        # Calculate weighted Z-Score
        print(f"Calculating weighted Z-Score from {len(coin_zscores)} assets...")
        weighted_zscore = calculate_weighted_zscore(coin_zscores, coin_market_caps)
        
        # Get BTC price for overlay (from cached data)
        try:
            btc_prices = get_btc_price_history(days + vwap_period + 50)
        except Exception as e:
            print(f"Warning: Could not fetch BTC prices: {e}")
            btc_prices = pd.DataFrame()
        
        # Align dates and prepare output
        output_data = []
        
        # Get last N days of data
        valid_zscores = weighted_zscore.dropna().tail(days)
        
        if valid_zscores.empty:
            raise HTTPException(status_code=500, detail="No valid Z-Score data after processing")
        
        for idx in range(len(valid_zscores)):
            try:
                date = valid_zscores.index[idx]
                z_val = valid_zscores.iloc[idx]
                
                # Convert timestamp to date string
                if hasattr(date, "strftime"):
                    date_str = date.strftime("%Y-%m-%d")
                elif hasattr(date, "timestamp"):
                    date_str = datetime.fromtimestamp(date.timestamp()).strftime("%Y-%m-%d")
                else:
                    date_str = str(date)[:10]
                
                # Get BTC price for this date
                btc_price = None
                if not btc_prices.empty:
                    try:
                        # Try direct date lookup
                        if date in btc_prices.index:
                            row = btc_prices.loc[date]
                            btc_price = float(row["Close"]) if "Close" in row else float(row.iloc[0])
                        else:
                            # Try string matching
                            for idx2 in btc_prices.index:
                                idx_str = str(idx2)[:10]
                                if idx_str == date_str:
                                    row = btc_prices.loc[idx2]
                                    btc_price = float(row["Close"]) if "Close" in btc_prices.columns else float(row.iloc[0])
                                    break
                    except Exception as e:
                        print(f"Warning: Could not get BTC price for {date_str}: {e}")
                
                output_data.append(ZScoreDataPoint(
                    date=date_str,
                    z_score=round(float(z_val), 4),
                    price=round(btc_price, 2) if btc_price else None
                ))
            except Exception as e:
                print(f"Warning: Error processing data point {idx}: {e}")
                continue
        
        if not output_data:
            raise HTTPException(status_code=500, detail="No output data generated")
        
        # Current values
        current_z = float(valid_zscores.iloc[-1]) if len(valid_zscores) > 0 else 0
        current_zone, zone_color = get_zone_info(current_z)
        
        response = VWAPMomentumResponse(
            data=output_data,
            current_z_score=round(current_z, 4),
            current_zone=current_zone,
            zone_color=zone_color,
            assets_analyzed=len(coin_zscores),
            vwap_period=vwap_period,
            last_updated=datetime.utcnow().isoformat()
        )
        
        # Cache the response
        _response_cache[cache_key] = {
            "response": response,
            "timestamp": time.time()
        }
        print(f"Cached VWAP momentum data with key: {cache_key}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in VWAP momentum calculation: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/current")
async def get_current_zscore():
    """Get just the current Z-Score value and zone."""
    data = await get_vwap_momentum_data(n_coins=50, days=30)
    return {
        "z_score": data.current_z_score,
        "zone": data.current_zone,
        "color": data.zone_color,
        "assets_analyzed": data.assets_analyzed
    }
