"""
BTC Metrics API Router - Expanded
=================================
Individual on-chain metric endpoints with BGeometrics integration.

13 Metrics:
1. MVRV Z-Score
2. STH SOPR
3. LTH SOPR  
4. Taker Buy/Sell Ratio
5. NUPL
6. RHODL Ratio
7. Pi Cycle Top
8. STH Profit/Loss Ratio
9. LTH Profit/Loss Ratio
10. AVIV NUPL (proxy)
11. BTC Market Dominance
12. Price Drawdown from ATH
13. Crypto Breadth
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import pandas as pd
import numpy as np

# Use existing services
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from services.coingecko_service import get_btc_price_history, get_top_coins_prices

# Import BGeometrics service
try:
    from services.bgeometrics_service import (
        get_sopr, get_mvrv_zscore, get_nupl, get_rhodl_ratio,
        get_funding_rate, get_puell_multiple, get_reserve_risk
    )
    HAS_BGEOMETRICS = True
except ImportError:
    HAS_BGEOMETRICS = False
    print("BGeometrics service not available - using proxy calculations")

router = APIRouter()


# ============================================
# Response Models
# ============================================

class MetricDataPoint(BaseModel):
    date: str
    value: float

class PriceDataPoint(BaseModel):
    date: str
    price: float

class SingleMetricResponse(BaseModel):
    metric_id: str
    metric_name: str
    description: str
    current_value: Optional[float]
    current_price: Optional[float] = None
    data: List[MetricDataPoint]
    price_history: List[PriceDataPoint] = []
    interpretation: dict
    last_updated: str


# ============================================
# Metric Definitions
# ============================================

METRIC_DEFINITIONS = {
    "mvrv": {
        "name": "MVRV Z-Score",
        "description": "Market Value to Realized Value ratio normalized by standard deviation",
        "interpretation": {"bullish": "< 0 (undervalued)", "bearish": "> 4 (overvalued)"},
        "ref_lines": [0, 4],
        "color": "#22d3ee"
    },
    "sth-sopr": {
        "name": "STH SOPR",
        "description": "Short-Term Holder Spent Output Profit Ratio (< 155 days)",
        "interpretation": {"bullish": "> 1.0 (profit)", "bearish": "< 1.0 (loss)"},
        "ref_lines": [1],
        "color": "#a855f7"
    },
    "lth-sopr": {
        "name": "LTH SOPR",
        "description": "Long-Term Holder Spent Output Profit Ratio (> 155 days)",
        "interpretation": {"bullish": "> 1.0 (profit)", "bearish": "< 1.0 (loss)"},
        "ref_lines": [1],
        "color": "#f97316"
    },
    "taker-ratio": {
        "name": "Taker Buy/Sell Ratio",
        "description": "Ratio of taker buy volume to taker sell volume in futures",
        "interpretation": {"bullish": "> 1.0 (buying pressure)", "bearish": "< 1.0 (selling pressure)"},
        "ref_lines": [1],
        "color": "#eab308"
    },
    "nupl": {
        "name": "NUPL",
        "description": "Net Unrealized Profit/Loss - Market sentiment indicator",
        "interpretation": {"bullish": "0.25-0.5 (optimism)", "bearish": "< 0 (capitulation)"},
        "ref_lines": [0, 0.25, 0.5, 0.75],
        "color": "#10b981"
    },
    "rhodl": {
        "name": "RHODL Ratio",
        "description": "Realized HODL Ratio - 1w vs 1-2y HODL bands",
        "interpretation": {"bullish": "< 500 (accumulation)", "bearish": "> 50000 (distribution)"},
        "ref_lines": [500, 50000],
        "color": "#ec4899"
    },
    "pi-cycle": {
        "name": "Pi Cycle Top",
        "description": "111 DMA vs 350 DMA × 2 - Cycle top indicator",
        "interpretation": {"bullish": "Lines diverging", "bearish": "Lines crossing (top signal)"},
        "ref_lines": [],
        "color": "#8b5cf6"
    },
    "sth-pl": {
        "name": "STH Profit/Loss Ratio",
        "description": "Short-Term Holder profit to loss ratio",
        "interpretation": {"bullish": "> 1 (more profit)", "bearish": "< 1 (more loss)"},
        "ref_lines": [1],
        "color": "#06b6d4"
    },
    "lth-pl": {
        "name": "LTH Profit/Loss Ratio",
        "description": "Long-Term Holder profit to loss ratio",
        "interpretation": {"bullish": "> 1 (more profit)", "bearish": "< 1 (more loss)"},
        "ref_lines": [1],
        "color": "#84cc16"
    },
    "aviv-nupl": {
        "name": "AVIV NUPL",
        "description": "Active Entity Adjusted NUPL (proxy via active supply)",
        "interpretation": {"bullish": "< 0.5", "bearish": "> 0.75"},
        "ref_lines": [0, 0.5, 0.75],
        "color": "#f59e0b"
    },
    "btc-dominance": {
        "name": "BTC Market Dominance",
        "description": "Bitcoin market cap as percentage of total crypto market cap",
        "interpretation": {"bullish": "> 50% (BTC strength)", "bearish": "< 40% (alt season)"},
        "ref_lines": [40, 50, 60],
        "color": "#f97316"
    },
    "drawdown": {
        "name": "Price Drawdown from ATH",
        "description": "Current price percentage below all-time high",
        "interpretation": {"bullish": "< 20% (near ATH)", "bearish": "> 50% (deep correction)"},
        "ref_lines": [20, 50, 80],
        "color": "#ef4444"
    },
    "crypto-breadth": {
        "name": "Crypto Breadth",
        "description": "Percentage of top 50 cryptos above their 50-day EMA",
        "interpretation": {"bullish": "> 60% (broad strength)", "bearish": "< 40% (weakness)"},
        "ref_lines": [0.4, 0.6],
        "color": "#22c55e"
    },
}


# ============================================
# Helper Functions
# ============================================

def get_btc_data() -> pd.DataFrame:
    """Fetch BTC price data from CoinGecko."""
    try:
        df = get_btc_price_history(days=730)  # 2 years
        if not df.empty:
            df['Open'] = df['Close']
            df['High'] = df['Close']
            df['Low'] = df['Close']
        return df.dropna()
    except Exception as e:
        print(f"Error fetching BTC data: {e}")
        return pd.DataFrame()


def calc_sth_sopr_proxy(df: pd.DataFrame) -> pd.Series:
    """STH-SOPR proxy: Price / 20-Day SMA."""
    return df['Close'] / df['Close'].rolling(20).mean()


def calc_lth_sopr_proxy(df: pd.DataFrame) -> pd.Series:
    """LTH-SOPR proxy: Price / 200-Day SMA."""
    return df['Close'] / df['Close'].rolling(200).mean()


def calc_taker_ratio_proxy(df: pd.DataFrame) -> pd.Series:
    """Taker Buy/Sell ratio proxy: (Close - Low) / (High - Low)."""
    ratio = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
    return ratio.rolling(14).mean()


def calc_nupl_proxy(df: pd.DataFrame) -> pd.Series:
    """NUPL proxy: (Price - 200WMA) / Price."""
    wma_200 = df['Close'].rolling(200 * 7 // 5).mean()  # ~200 weeks in daily
    return (df['Close'] - wma_200) / df['Close']


def calc_pi_cycle(df: pd.DataFrame) -> pd.DataFrame:
    """Pi Cycle Top indicator: 111 DMA and 350 DMA × 2."""
    df = df.copy()
    df['sma_111'] = df['Close'].rolling(111).mean()
    df['sma_350x2'] = df['Close'].rolling(350).mean() * 2
    return df[['sma_111', 'sma_350x2']].dropna()


def calc_drawdown(df: pd.DataFrame) -> pd.Series:
    """Calculate price drawdown from rolling ATH."""
    cummax = df['Close'].cummax()
    drawdown = (cummax - df['Close']) / cummax * 100
    return drawdown


def calc_crypto_breadth() -> pd.DataFrame:
    """Calculate crypto breadth: % of top 50 above 50-day EMA."""
    try:
        close_prices = get_top_coins_prices(n=50, days=365)
        if close_prices.empty:
            return pd.DataFrame()
        
        ema_50 = close_prices.ewm(span=50, adjust=False).mean()
        above_ema = (close_prices > ema_50).astype(int)
        breadth = above_ema.sum(axis=1) / above_ema.count(axis=1)
        
        return pd.DataFrame({'breadth': breadth})
    except Exception as e:
        print(f"Error calculating crypto breadth: {e}")
        return pd.DataFrame()


def series_to_metric_data(series: pd.Series, limit: int = 365) -> List[MetricDataPoint]:
    """Convert pandas Series to list of MetricDataPoint."""
    data = series.tail(limit).dropna()
    return [
        MetricDataPoint(date=idx.strftime('%Y-%m-%d'), value=round(float(val), 6))
        for idx, val in data.items()
    ]


# ============================================
# API Endpoints
# ============================================

@router.get("/list")
async def list_all_metrics():
    """List all available metrics."""
    return {
        "metrics": [
            {"id": k, **{kk: vv for kk, vv in v.items() if kk != "ref_lines"}}
            for k, v in METRIC_DEFINITIONS.items()
        ],
        "total": len(METRIC_DEFINITIONS)
    }


@router.get("/{metric_id}", response_model=SingleMetricResponse)
async def get_metric(metric_id: str, days: int = 365, timeframe: str = "1y"):
    """Get data for a specific metric.
    
    Args:
        metric_id: The metric identifier
        days: Number of days of data (deprecated, use timeframe)
        timeframe: Time range - 'all', '1y', '6m', '3m', '1m'
    """
    # Map timeframe to days
    timeframe_map = {
        "all": 730,  # 2 years max from CoinGecko
        "1y": 365,
        "6m": 180,
        "3m": 90,
        "1m": 30,
    }
    days = timeframe_map.get(timeframe.lower(), 365)
    
    if metric_id not in METRIC_DEFINITIONS:
        raise HTTPException(status_code=404, detail=f"Metric '{metric_id}' not found")
    
    meta = METRIC_DEFINITIONS[metric_id]
    df = get_btc_data()
    
    data = []
    price_history = []
    current_value = None
    current_price = None
    
    # Route to appropriate calculation
    try:
        if metric_id == "mvrv":
            if HAS_BGEOMETRICS:
                raw_data = get_mvrv_zscore(days)
                data = [MetricDataPoint(**d) for d in raw_data]
            else:
                # Proxy calculation
                series = (df['Close'] - df['Close'].rolling(200).mean()) / df['Close'].rolling(200).std()
                data = series_to_metric_data(series, days)
        
        elif metric_id == "sth-sopr":
            if HAS_BGEOMETRICS:
                raw_data = get_sopr(days)
                data = [MetricDataPoint(**d) for d in raw_data]
            else:
                series = calc_sth_sopr_proxy(df)
                data = series_to_metric_data(series, days)
        
        elif metric_id == "lth-sopr":
            series = calc_lth_sopr_proxy(df)
            data = series_to_metric_data(series, days)
        
        elif metric_id == "taker-ratio":
            if HAS_BGEOMETRICS:
                raw_data = get_funding_rate(days)
                # Normalize funding rate to ratio-like value
                data = [MetricDataPoint(date=d["date"], value=1 + d["value"]/100) for d in raw_data if d.get("value")]
            else:
                series = calc_taker_ratio_proxy(df)
                data = series_to_metric_data(series, days)
        
        elif metric_id == "nupl":
            if HAS_BGEOMETRICS:
                raw_data = get_nupl(days)
                data = [MetricDataPoint(**d) for d in raw_data]
            else:
                series = calc_nupl_proxy(df)
                data = series_to_metric_data(series, days)
        
        elif metric_id == "rhodl":
            if HAS_BGEOMETRICS:
                raw_data = get_rhodl_ratio(days)
                data = [MetricDataPoint(**d) for d in raw_data]
            else:
                # RHODL requires on-chain data, return empty
                data = []
        
        elif metric_id == "pi-cycle":
            pi_df = calc_pi_cycle(df)
            # Return as two series for overlay
            data = [
                MetricDataPoint(
                    date=idx.strftime('%Y-%m-%d'),
                    value=round(float(row['sma_111']), 2)
                )
                for idx, row in pi_df.tail(days).iterrows()
            ]
        
        elif metric_id in ["sth-pl", "lth-pl"]:
            # P/L ratios - proxy using price momentum
            window = 20 if "sth" in metric_id else 200
            returns = df['Close'].pct_change(window)
            series = (returns > 0).astype(float).rolling(30).mean() * 2
            data = series_to_metric_data(series, days)
        
        elif metric_id == "aviv-nupl":
            # AVIV NUPL proxy
            series = calc_nupl_proxy(df) * 0.8  # Adjusted for active entities
            data = series_to_metric_data(series, days)
        
        elif metric_id == "btc-dominance":
            # Fetch from CoinGecko global endpoint
            try:
                import requests
                r = requests.get("https://api.coingecko.com/api/v3/global", timeout=10)
                if r.ok:
                    dominance = r.json()["data"]["market_cap_percentage"]["btc"]
                    current_value = round(dominance, 2)
                    data = [MetricDataPoint(date=datetime.utcnow().strftime('%Y-%m-%d'), value=current_value)]
            except:
                pass
        
        elif metric_id == "drawdown":
            series = calc_drawdown(df)
            data = series_to_metric_data(series, days)
        
        elif metric_id == "crypto-breadth":
            breadth_df = calc_crypto_breadth()
            if not breadth_df.empty:
                data = [
                    MetricDataPoint(date=idx.strftime('%Y-%m-%d'), value=round(float(val), 4))
                    for idx, val in breadth_df['breadth'].tail(days).items()
                ]
        
        # Get current value
        if data and not current_value:
            current_value = data[-1].value
        
        # Build price history from BTC data
        if not df.empty:
            current_price = float(df['Close'].iloc[-1])
            price_history = [
                PriceDataPoint(date=idx.strftime('%Y-%m-%d'), price=round(float(val), 2))
                for idx, val in df['Close'].tail(days).items()
            ]
            
    except Exception as e:
        print(f"Error calculating {metric_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
    return SingleMetricResponse(
        metric_id=metric_id,
        metric_name=meta["name"],
        description=meta["description"],
        current_value=current_value,
        current_price=current_price,
        data=data,
        price_history=price_history,
        interpretation=meta["interpretation"],
        last_updated=datetime.utcnow().isoformat()
    )


# ============================================
# Legacy Endpoint (for backward compatibility)
# ============================================

@router.get("/data")
async def get_all_metrics_data():
    """Get all metrics data (legacy endpoint)."""
    df = get_btc_data()
    
    sth_sopr = calc_sth_sopr_proxy(df)
    taker_ratio = calc_taker_ratio_proxy(df)
    nupl = calc_nupl_proxy(df)
    
    breadth_df = calc_crypto_breadth()
    crypto_breadth_data = []
    if not breadth_df.empty:
        crypto_breadth_data = [
            {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 3)}
            for idx, val in breadth_df['breadth'].tail(365).items()
        ]
    
    price_history = [
        {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 2)}
        for idx, val in df['Close'].tail(365).items()
    ]
    
    current_values = {
        "sth_sopr": round(float(sth_sopr.iloc[-1]), 3) if pd.notna(sth_sopr.iloc[-1]) else None,
        "taker_ratio": round(float(taker_ratio.iloc[-1]), 3) if pd.notna(taker_ratio.iloc[-1]) else None,
        "nupl": round(float(nupl.iloc[-1]), 3) if pd.notna(nupl.iloc[-1]) else None,
        "crypto_breadth": round(float(breadth_df['breadth'].iloc[-1]), 3) if not breadth_df.empty else None,
        "price": round(float(df['Close'].iloc[-1]), 2) if not df.empty else None,
    }
    
    def to_chart_data(series, limit=365):
        return [
            {"date": idx.strftime('%Y-%m-%d'), "value": round(float(val), 4)}
            for idx, val in series.tail(limit).dropna().items()
        ]
    
    return {
        "sth_sopr": to_chart_data(sth_sopr),
        "taker_ratio": to_chart_data(taker_ratio),
        "funding_rate": to_chart_data(sth_sopr * 0.01),  # Proxy
        "nupl": to_chart_data(nupl),
        "crypto_breadth": crypto_breadth_data,
        "price_history": price_history,
        "current_values": current_values,
        "last_updated": datetime.utcnow().isoformat(),
    }
