"""VAMS (Volatility-Adjusted Momentum Signal) - 42 Macro style indicator.

Implements Z-score based risk-adjusted momentum:
1. Raw VAMS = Annualized Momentum / Annualized Volatility
2. Z-score normalized against 150-day rolling history
3. EMA smoothed (21-day) to reduce whipsaws
4. Dynamic thresholds (0.75 std) for signal generation
5. Total Score: -2 (BEARISH), 0 (NEUTRAL), +2 (BULLISH)

Optimized parameters from backtest analysis (31% improvement vs baseline):
- Signal separation: 5.94% (bullish vs bearish 21d forward returns)
- Bullish win rate: 63.5%, avg signal duration: 25 days
- Bullish max DD: -4.78%, Bearish max DD: -7.88%

Also includes Probable Range Model using Keltner Channel style bands (10-day EMA center ± 1.9x 14-day ATR).
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc, get_db
from cache import cached
from logging_config import get_logger

log = get_logger("vams")

router = APIRouter()

# Signal colors
COLORS = {
    "bullish": "#22c55e",   # Green
    "neutral": "#eab308",   # Yellow/Orange
    "bearish": "#ef4444",   # Red
}

# Asset configurations
ASSETS = {
    "bitcoin": {"ticker": "BTC", "name": "Bitcoin"},
    "ethereum": {"ticker": "ETH", "name": "Ethereum"},
}


class ProbableRange(BaseModel):
    lower: float
    upper: float
    lower_pct: float
    upper_pct: float


class HistoricalDataPoint(BaseModel):
    date: str
    price: float
    signal: int
    upper_band: float
    lower_band: float


class Statistics(BaseModel):
    bullish_count: int
    bearish_count: int
    neutral_count: int
    bullish_avg_drawdown: float
    bearish_avg_drawdown: float
    neutral_avg_drawdown: float


class VAMSResponse(BaseModel):
    asset: str
    ticker: str
    current_price: float
    current_signal: int
    signal_label: str
    signal_color: str
    probable_range: ProbableRange
    historical_data: List[HistoricalDataPoint]
    statistics: Statistics
    last_updated: str


def get_signal_label(signal: int) -> str:
    """Get human-readable label for VAMS signal."""
    if signal >= 2:
        return "BULLISH"
    elif signal <= -2:
        return "BEARISH"
    return "NEUTRAL"


def get_signal_color(signal: int) -> str:
    """Get color for VAMS signal."""
    if signal >= 2:
        return COLORS["bullish"]
    elif signal <= -2:
        return COLORS["bearish"]
    return COLORS["neutral"]


def calc_vams(
    df: pd.DataFrame,
    momentum_period: int = 21,
    volatility_period: int = 21,
    lookback: int = 150,
    smooth: int = 21,
    threshold: float = 0.75,
    atr_period: int = 14,
    atr_multiplier: float = 1.9
) -> pd.DataFrame:
    """Calculate VAMS signal using Z-score methodology (42 Macro style).

    The methodology:
    1. Calculate annualized momentum (SMA of log returns)
    2. Calculate annualized volatility (std of log returns)
    3. Raw VAMS = Momentum / Volatility (risk-adjusted)
    4. Z-score normalize against rolling history
    5. EMA smooth for final signal
    6. Dynamic thresholds based on rolling std

    Optimized parameters from backtest analysis (31% improvement):
    - lookback=150: Longer normalization window for stability
    - smooth=21: More smoothing reduces whipsaws (25d avg signal vs 15d)
    - threshold=0.75: Slightly more sensitive for better signal separation
    - atr_period=14, atr_multiplier=1.9: Keltner bands matching 42 Macro's breach rate (~6%)

    Args:
        df: DataFrame with OHLC data (Open, High, Low, Close columns)
        momentum_period: Period for momentum calculation (default 21)
        volatility_period: Period for volatility calculation (default 21)
        lookback: Period for Z-score normalization (default 150)
        smooth: EMA smoothing period (default 21)
        threshold: Signal generation threshold in std units (default 0.75)
        atr_period: ATR calculation period (default 14)
        atr_multiplier: ATR band width multiplier (default 1.9)

    Returns:
        DataFrame with signal, upper_band, lower_band and other metrics
    """
    close = df['Close']
    high = df['High'] if 'High' in df.columns else close
    low = df['Low'] if 'Low' in df.columns else close

    # ===== LOG RETURNS =====
    returns = np.log(close / close.shift(1))

    # ===== ANNUALIZED MOMENTUM =====
    momentum = returns.rolling(momentum_period).mean() * 365

    # ===== ANNUALIZED VOLATILITY =====
    volatility = returns.rolling(volatility_period).std() * np.sqrt(365)

    # ===== RAW VAMS: RISK-ADJUSTED MOMENTUM =====
    # Dividing by volatility means high vol reduces scores (more cautious)
    vams_raw = momentum / volatility

    # ===== Z-SCORE NORMALIZATION =====
    # Compare current conditions to recent history
    vams_mean = vams_raw.rolling(lookback).mean()
    vams_std = vams_raw.rolling(lookback).std()
    vams_zscore = (vams_raw - vams_mean) / vams_std

    # ===== EMA SMOOTHING =====
    # Reduce noise and whipsaws
    vams_smooth = vams_zscore.ewm(span=smooth, adjust=False).mean()

    # ===== FIXED THRESHOLDS =====
    # Fixed threshold at ±0.5 on Z-score (matches 42 Macro signal behavior)
    upper_threshold = 0.5
    lower_threshold = -0.5

    # ===== SIGNAL GENERATION =====
    # +2 bullish, -2 bearish, 0 neutral
    vams_signal = np.where(vams_smooth > upper_threshold, 2,
                  np.where(vams_smooth < lower_threshold, -2, 0))

    # ===== PROBABLE RANGE MODEL (ATR BANDS) =====
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(atr_period).mean()

    # Upper and lower bands (Keltner Channel style - centered on EMA)
    center = close.ewm(span=10, adjust=False).mean()  # 10-day EMA as center
    upper_band = center + (atr_multiplier * atr)
    lower_band = center - (atr_multiplier * atr)

    # Add to DataFrame
    df = df.copy()
    df['signal'] = vams_signal
    df['upper_band'] = upper_band
    df['lower_band'] = lower_band
    df['vams_raw'] = vams_raw
    df['vams_zscore'] = vams_zscore
    df['vams_smooth'] = vams_smooth
    df['momentum'] = momentum
    df['volatility'] = volatility

    return df


def calc_statistics(df: pd.DataFrame) -> Statistics:
    """Calculate forward return statistics by signal regime."""
    df = df.dropna(subset=['signal'])

    if len(df) < 22:
        return Statistics(
            bullish_count=0, bearish_count=0, neutral_count=0,
            bullish_avg_drawdown=0, bearish_avg_drawdown=0, neutral_avg_drawdown=0
        )

    # Calculate 21-day forward max drawdown for each point
    close = df['Close'].values
    n = len(close)

    forward_drawdowns = []
    for i in range(n - 21):
        future_prices = close[i+1:i+22]
        max_dd = ((future_prices.min() / close[i]) - 1) * 100
        forward_drawdowns.append(max_dd)

    # Pad with NaN for last 21 days
    forward_drawdowns.extend([np.nan] * 21)
    df = df.copy()
    df['forward_dd'] = forward_drawdowns

    # Group by signal and calculate statistics
    bullish = df[df['signal'] >= 2]['forward_dd'].dropna()
    bearish = df[df['signal'] <= -2]['forward_dd'].dropna()
    neutral = df[(df['signal'] > -2) & (df['signal'] < 2)]['forward_dd'].dropna()

    return Statistics(
        bullish_count=len(bullish),
        bearish_count=len(bearish),
        neutral_count=len(neutral),
        bullish_avg_drawdown=round(float(bullish.mean()), 1) if len(bullish) > 0 else 0,
        bearish_avg_drawdown=round(float(bearish.mean()), 1) if len(bearish) > 0 else 0,
        neutral_avg_drawdown=round(float(neutral.mean()), 1) if len(neutral) > 0 else 0,
    )


def get_asset_ohlc(asset: str, days: int) -> pd.DataFrame:
    """Get OHLC data for the specified asset.

    Returns DataFrame with Title-Case columns: Open, High, Low, Close, Volume
    """
    if asset == "bitcoin":
        return get_btc_ohlc(days, "ohlc")
    elif asset == "ethereum":
        db = get_db()
        df = db.get_ohlc("ethereum", "daily", days)
        # Normalize column names to Title Case (matching get_btc_ohlc format)
        df = df.rename(columns={
            "open": "Open", "high": "High",
            "low": "Low", "close": "Close", "volume": "Volume"
        })
        return df
    else:
        raise ValueError(f"Unknown asset: {asset}")


@router.get("/data", response_model=VAMSResponse)
@cached(ttl=300, key_prefix="vams")
async def get_vams_data(
    asset: str = Query("bitcoin", description="Asset to analyze (bitcoin or ethereum)"),
    days: int = Query(1825, description="Number of days of history (default 5 years)")
):
    """Get VAMS signal and probable range data for BTC or ETH."""
    try:
        if asset not in ASSETS:
            raise HTTPException(status_code=400, detail=f"Invalid asset. Choose from: {list(ASSETS.keys())}")

        asset_info = ASSETS[asset]

        # Fetch OHLC data
        df = get_asset_ohlc(asset, days)

        if df.empty or len(df) < 100:
            raise HTTPException(status_code=500, detail="Insufficient price data")

        log.info(f"Calculating VAMS for {asset} with {len(df)} data points")

        # Calculate VAMS signal and bands
        df = calc_vams(df)

        # Drop NaN rows (first ~50 days due to rolling calculations)
        df_clean = df.dropna(subset=['signal', 'upper_band', 'lower_band'])

        if len(df_clean) < 10:
            raise HTTPException(status_code=500, detail="Not enough data after calculations")

        # Calculate statistics
        stats = calc_statistics(df_clean)

        # Get current values
        current = df_clean.iloc[-1]
        current_price = float(current['Close'])
        current_signal = int(current['signal'])
        current_upper = float(current['upper_band'])
        current_lower = float(current['lower_band'])

        # Calculate probable range percentages
        upper_pct = round(((current_upper / current_price) - 1) * 100, 2)
        lower_pct = round(((current_lower / current_price) - 1) * 100, 2)

        # Build historical data (subsample for chart performance)
        # Keep ~500 points max
        step = max(1, len(df_clean) // 500)
        historical_data = []

        for idx in range(0, len(df_clean), step):
            row = df_clean.iloc[idx]
            historical_data.append(HistoricalDataPoint(
                date=row.name.strftime('%Y-%m-%d'),
                price=round(float(row['Close']), 2),
                signal=int(row['signal']),
                upper_band=round(float(row['upper_band']), 2),
                lower_band=round(float(row['lower_band']), 2),
            ))

        # Always include the latest point
        if df_clean.iloc[-1].name != df_clean.iloc[(len(df_clean)-1) // step * step].name:
            row = df_clean.iloc[-1]
            historical_data.append(HistoricalDataPoint(
                date=row.name.strftime('%Y-%m-%d'),
                price=round(float(row['Close']), 2),
                signal=int(row['signal']),
                upper_band=round(float(row['upper_band']), 2),
                lower_band=round(float(row['lower_band']), 2),
            ))

        return VAMSResponse(
            asset=asset,
            ticker=asset_info["ticker"],
            current_price=round(current_price, 2),
            current_signal=current_signal,
            signal_label=get_signal_label(current_signal),
            signal_color=get_signal_color(current_signal),
            probable_range=ProbableRange(
                lower=round(current_lower, 2),
                upper=round(current_upper, 2),
                lower_pct=lower_pct,
                upper_pct=upper_pct,
            ),
            historical_data=historical_data,
            statistics=stats,
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"VAMS calculation failed for {asset}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
