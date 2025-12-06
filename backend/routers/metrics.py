"""
BTC Metrics API Router
======================
On-chain proxy indicators.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from datetime import datetime
import pandas as pd
import numpy as np
import yfinance as yf

router = APIRouter()


class MetricsResponse(BaseModel):
    """BTC metrics response."""
    sth_sopr: List[dict]
    taker_ratio: List[dict]
    funding_rate: List[dict]
    liquidation_risk: List[dict]
    miner_outflows: List[dict]
    nupl: List[dict]
    crypto_breadth: List[dict]
    price_history: List[dict]
    current_values: dict
    last_updated: str


def get_market_data() -> pd.DataFrame:
    """Fetch BTC market data."""
    try:
        df = yf.download("BTC-USD", period="3y", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data: {str(e)}")


def calc_sth_sopr_proxy(df: pd.DataFrame) -> pd.Series:
    """STH-SOPR proxy: Price / 20-Day SMA."""
    return df['Close'] / df['Close'].rolling(20).mean()


def calc_taker_ratio_proxy(df: pd.DataFrame) -> pd.Series:
    """Taker Buy/Sell ratio proxy: (Close - Low) / (High - Low)."""
    ratio = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
    return ratio.rolling(14).mean()


def calc_funding_rate_proxy(df: pd.DataFrame) -> pd.Series:
    """Funding rate proxy: (Price - EMA10) / EMA10."""
    ema10 = df['Close'].ewm(span=10).mean()
    return (df['Close'] - ema10) / ema10 * 100


def calc_liquidation_risk_proxy(df: pd.DataFrame) -> pd.Series:
    """Liquidation risk proxy: Volatility * Volume."""
    volatility = df['Close'].pct_change().rolling(14).std()
    volume_norm = df['Volume'] / df['Volume'].rolling(30).mean()
    return (volatility * volume_norm).rolling(7).mean()


def calc_miner_outflows_proxy(df: pd.DataFrame) -> pd.Series:
    """Miner outflows proxy: Downside volume."""
    down_volume = df['Volume'].where(df['Close'] < df['Open'], 0)
    return down_volume.rolling(14).mean()


def calc_nupl_proxy(df: pd.DataFrame) -> pd.Series:
    """NUPL proxy: (Price - 200WMA) / 200WMA."""
    wma_200 = df['Close'].rolling(200 * 7 // 5).mean()  # Approx 200 weeks
    return (df['Close'] - wma_200) / wma_200


def calc_crypto_breadth() -> pd.DataFrame:
    """Calculate crypto breadth: % of top 50 coins above their 50-day EMA.
    
    Dynamically fetches top 50 coins by market cap from CoinGecko.
    Returns DataFrame with date and breadth ratio (0-1).
    """
    import requests
    
    try:
        # Fetch top 50 coins by market cap from CoinGecko
        coingecko_url = "https://api.coingecko.com/api/v3/coins/markets"
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": 50,
            "page": 1,
            "sparkline": False
        }
        
        response = requests.get(coingecko_url, params=params, timeout=10)
        response.raise_for_status()
        coins_data = response.json()
        
        # Convert CoinGecko symbols to yfinance tickers
        # CoinGecko uses lowercase symbols, yfinance uses SYMBOL-USD format
        top_coins = []
        for coin in coins_data:
            symbol = coin.get("symbol", "").upper()
            if symbol and symbol not in ["USDT", "USDC", "BUSD", "DAI", "TUSD", "USDP", "USDD", "FRAX", "FDUSD"]:
                # Skip stablecoins - they won't show meaningful trend data
                top_coins.append(f"{symbol}-USD")
        
        if not top_coins:
            print("No valid coins found from CoinGecko")
            return pd.DataFrame()
        
        print(f"Fetching data for {len(top_coins)} top coins: {top_coins[:10]}...")
        
        # Download data for all coins at once (more efficient)
        data = yf.download(top_coins, period="2y", interval="1d", progress=False, group_by="ticker")
        
        if data.empty:
            return pd.DataFrame()
        
        # For each day, calculate how many coins are above their 50-day EMA
        # Get the close prices for all tickers
        close_prices = pd.DataFrame()
        for ticker in top_coins:
            try:
                if ticker in data.columns.get_level_values(0):
                    close_prices[ticker] = data[ticker]['Close']
            except:
                continue
        
        if close_prices.empty:
            return pd.DataFrame()
        
        # Calculate 50-day EMA for each coin
        ema_50 = close_prices.ewm(span=50, adjust=False).mean()
        
        # Count how many coins are above their EMA each day
        above_ema = (close_prices > ema_50).astype(int)
        
        # Calculate breadth ratio (0-1)
        breadth = above_ema.sum(axis=1) / above_ema.count(axis=1)
        breadth = breadth.dropna()
        
        # Create DataFrame with date index
        result = pd.DataFrame({'breadth': breadth})
        return result
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching from CoinGecko: {e}")
        # Fallback to a smaller hardcoded list if API fails
        fallback_coins = [
            "BTC-USD", "ETH-USD", "BNB-USD", "XRP-USD", "ADA-USD", "DOGE-USD", "SOL-USD",
            "TRX-USD", "DOT-USD", "MATIC-USD", "LTC-USD", "AVAX-USD", "LINK-USD",
            "ATOM-USD", "UNI-USD", "ETC-USD", "XLM-USD", "BCH-USD", "NEAR-USD", "ICP-USD"
        ]
        try:
            data = yf.download(fallback_coins, period="2y", interval="1d", progress=False, group_by="ticker")
            if data.empty:
                return pd.DataFrame()
            close_prices = pd.DataFrame()
            for ticker in fallback_coins:
                try:
                    if ticker in data.columns.get_level_values(0):
                        close_prices[ticker] = data[ticker]['Close']
                except:
                    continue
            if close_prices.empty:
                return pd.DataFrame()
            ema_50 = close_prices.ewm(span=50, adjust=False).mean()
            above_ema = (close_prices > ema_50).astype(int)
            breadth = above_ema.sum(axis=1) / above_ema.count(axis=1)
            return pd.DataFrame({'breadth': breadth.dropna()})
        except Exception as e2:
            print(f"Fallback also failed: {e2}")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error calculating crypto breadth: {e}")
        return pd.DataFrame()


def series_to_chart_data(series: pd.Series, limit: int = 365) -> List[dict]:
    """Convert series to chart-friendly format."""
    data = series.tail(limit).dropna()
    return [
        {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 4)}
        for idx, val in data.items()
    ]


@router.get("/data", response_model=MetricsResponse)
async def get_metrics_data():
    """Get all BTC metrics data."""
    
    df = get_market_data()
    
    # Calculate all indicators
    sth_sopr = calc_sth_sopr_proxy(df)
    taker_ratio = calc_taker_ratio_proxy(df)
    funding_rate = calc_funding_rate_proxy(df)
    liquidation_risk = calc_liquidation_risk_proxy(df)
    miner_outflows = calc_miner_outflows_proxy(df)
    nupl = calc_nupl_proxy(df)
    
    # Calculate crypto breadth
    breadth_df = calc_crypto_breadth()
    crypto_breadth_data = []
    if not breadth_df.empty:
        breadth_series = breadth_df['breadth'].tail(365)
        crypto_breadth_data = [
            {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 3)}
            for idx, val in breadth_series.items()
        ]
    
    # BTC price history for overlay
    price_history = [
        {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 2)}
        for idx, val in df['Close'].tail(365).items()
    ]
    
    # Current values
    current_values = {
        "sth_sopr": round(float(sth_sopr.iloc[-1]), 3) if pd.notna(sth_sopr.iloc[-1]) else None,
        "taker_ratio": round(float(taker_ratio.iloc[-1]), 3) if pd.notna(taker_ratio.iloc[-1]) else None,
        "funding_rate": round(float(funding_rate.iloc[-1]), 3) if pd.notna(funding_rate.iloc[-1]) else None,
        "nupl": round(float(nupl.iloc[-1]), 3) if pd.notna(nupl.iloc[-1]) else None,
        "crypto_breadth": round(float(breadth_df['breadth'].iloc[-1]), 3) if not breadth_df.empty and pd.notna(breadth_df['breadth'].iloc[-1]) else None,
        "price": round(float(df['Close'].iloc[-1]), 2),
    }
    
    return MetricsResponse(
        sth_sopr=series_to_chart_data(sth_sopr, 365),
        taker_ratio=series_to_chart_data(taker_ratio, 365),
        funding_rate=series_to_chart_data(funding_rate, 180),
        liquidation_risk=series_to_chart_data(liquidation_risk, 180),
        miner_outflows=series_to_chart_data(miner_outflows, 365),
        nupl=series_to_chart_data(nupl, 365),
        crypto_breadth=crypto_breadth_data,
        price_history=price_history,
        current_values=current_values,
        last_updated=datetime.utcnow().isoformat(),
    )


@router.get("/indicator/{indicator}")
async def get_single_indicator(indicator: str):
    """Get data for a single indicator."""
    
    valid_indicators = ["sth_sopr", "taker_ratio", "funding_rate", "liquidation_risk", "miner_outflows", "nupl"]
    if indicator not in valid_indicators:
        raise HTTPException(status_code=400, detail=f"Invalid indicator. Use: {valid_indicators}")
    
    df = get_market_data()
    
    calc_funcs = {
        "sth_sopr": calc_sth_sopr_proxy,
        "taker_ratio": calc_taker_ratio_proxy,
        "funding_rate": calc_funding_rate_proxy,
        "liquidation_risk": calc_liquidation_risk_proxy,
        "miner_outflows": calc_miner_outflows_proxy,
        "nupl": calc_nupl_proxy,
    }
    
    series = calc_funcs[indicator](df)
    
    return {
        "indicator": indicator,
        "current_value": round(float(series.iloc[-1]), 4) if pd.notna(series.iloc[-1]) else None,
        "data": series_to_chart_data(series, 365),
    }
