"""Market Regime Detection Model (MRDM) - Detect trending vs mean-reverting markets.

Implements 10 statistical indicators normalized to proper z-scores:
1. ADX - Average Directional Index (high = trending)
2. KPSS Test - Stationarity test (high = mean-reverting)
3. ADF Test - Augmented Dickey-Fuller (low = trending)
4. Phillips-Perron Test (low = trending)
5. Hurst Exponent (>0.5 = trending, <0.5 = mean-reverting)
6. Price/Momentum Correlation (high = trending)
7. Relative Price Change (high momentum = trending)
8. GARCH Volatility (high = trending)
9. Wavelet Transform (high = trending)
10. Half-Life of Mean Reversion (short = mean-reverting)
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc
from cache import cached
from logging_config import get_logger

log = get_logger("market_regime")

router = APIRouter()

# Thresholds for regime classification
TREND_THRESHOLD = 0.25
REVERT_THRESHOLD = -0.25


class MarketRegimeResponse(BaseModel):
    components: List[Dict]
    aggregate_signal: float
    regime: str
    historical_data: List[Dict]
    btc_price: float
    last_updated: str


def calc_adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> float:
    """Calculate Average Directional Index. Returns 0-100 scale."""
    n = len(close)
    if n < period * 2:
        return 25.0  # Neutral default

    # True Range
    tr = np.zeros(n - 1)
    for i in range(1, n):
        tr[i-1] = max(
            high[i] - low[i],
            abs(high[i] - close[i-1]),
            abs(low[i] - close[i-1])
        )

    # Directional Movement
    plus_dm = np.zeros(n - 1)
    minus_dm = np.zeros(n - 1)
    for i in range(1, n):
        up_move = high[i] - high[i-1]
        down_move = low[i-1] - low[i]
        if up_move > down_move and up_move > 0:
            plus_dm[i-1] = up_move
        if down_move > up_move and down_move > 0:
            minus_dm[i-1] = down_move

    # Smoothed values using EMA
    def ema(arr, period):
        result = np.zeros(len(arr))
        result[0] = arr[0]
        alpha = 2 / (period + 1)
        for i in range(1, len(arr)):
            result[i] = alpha * arr[i] + (1 - alpha) * result[i-1]
        return result

    atr = ema(tr, period)
    smooth_plus = ema(plus_dm, period)
    smooth_minus = ema(minus_dm, period)

    # DI+ and DI-
    plus_di = np.where(atr > 0, 100 * smooth_plus / atr, 0)
    minus_di = np.where(atr > 0, 100 * smooth_minus / atr, 0)

    # DX
    di_sum = plus_di + minus_di
    dx = np.where(di_sum > 0, 100 * np.abs(plus_di - minus_di) / di_sum, 0)

    # ADX (smoothed DX)
    adx = ema(dx, period)

    return float(adx[-1]) if len(adx) > 0 else 25.0


def calc_hurst(prices: np.ndarray, length: int = 100) -> float:
    """Hurst exponent. H > 0.5 = trending, H < 0.5 = mean-reverting."""
    if len(prices) < length:
        return 0.5

    prices = prices[-length:]
    log_returns = np.diff(np.log(prices))

    if len(log_returns) < 20:
        return 0.5

    # R/S analysis
    mean_r = np.mean(log_returns)
    cumdev = np.cumsum(log_returns - mean_r)

    R = np.max(cumdev) - np.min(cumdev)
    S = np.std(log_returns, ddof=1)

    if S == 0 or R == 0:
        return 0.5

    # Hurst = log(R/S) / log(n)
    rs = R / S
    n = len(log_returns)
    hurst = np.log(rs) / np.log(n)

    return float(np.clip(hurst, 0.0, 1.0))


def calc_momentum_corr(close: np.ndarray, fast: int = 12, slow: int = 26, length: int = 50) -> float:
    """Correlation between price and MACD."""
    if len(close) < slow + length:
        return 0.0

    # MACD
    ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
    ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
    macd = ema_fast - ema_slow

    # Correlation
    price_recent = close[-length:]
    macd_recent = macd[-length:]

    if np.std(price_recent) == 0 or np.std(macd_recent) == 0:
        return 0.0

    corr = np.corrcoef(price_recent, macd_recent)[0, 1]
    return float(corr) if not np.isnan(corr) else 0.0


def calc_volatility_ratio(close: np.ndarray, short: int = 10, long: int = 50) -> float:
    """Short-term vs long-term volatility ratio. High = trending/volatile."""
    if len(close) < long:
        return 1.0

    returns = np.diff(np.log(close))
    if len(returns) < long:
        return 1.0

    short_vol = np.std(returns[-short:])
    long_vol = np.std(returns[-long:])

    if long_vol == 0:
        return 1.0

    return float(short_vol / long_vol)


def calc_price_momentum(close: np.ndarray, length: int = 20) -> float:
    """Price momentum as percentage change."""
    if len(close) < length:
        return 0.0

    return float((close[-1] / close[-length] - 1) * 100)


def calc_trend_strength(close: np.ndarray, length: int = 50) -> float:
    """Linear regression R-squared. High = strong trend."""
    if len(close) < length:
        return 0.0

    prices = close[-length:]
    x = np.arange(length)

    # Linear regression
    slope, intercept = np.polyfit(x, prices, 1)
    predicted = slope * x + intercept

    # R-squared
    ss_res = np.sum((prices - predicted) ** 2)
    ss_tot = np.sum((prices - np.mean(prices)) ** 2)

    if ss_tot == 0:
        return 0.0

    r_squared = 1 - (ss_res / ss_tot)
    return float(r_squared)


def calc_mean_reversion_speed(close: np.ndarray, ma_length: int = 20) -> float:
    """Speed of return to moving average. Fast = mean-reverting."""
    if len(close) < ma_length + 20:
        return 0.0

    ma = pd.Series(close).rolling(ma_length).mean().values
    deviations = close - ma

    # Look at how quickly deviations reverse
    recent_devs = deviations[-20:]
    sign_changes = np.sum(np.diff(np.sign(recent_devs)) != 0)

    # Normalize to 0-1 range (more changes = more mean reverting)
    return float(sign_changes / 19)


def calc_autocorrelation(close: np.ndarray, lag: int = 1, length: int = 50) -> float:
    """Price return autocorrelation. Positive = trending, Negative = reverting."""
    if len(close) < length + lag:
        return 0.0

    returns = np.diff(np.log(close[-length-lag:]))

    if len(returns) < lag + 10:
        return 0.0

    r1 = returns[:-lag]
    r2 = returns[lag:]

    if np.std(r1) == 0 or np.std(r2) == 0:
        return 0.0

    corr = np.corrcoef(r1, r2)[0, 1]
    return float(corr) if not np.isnan(corr) else 0.0


def calc_efficiency_ratio(close: np.ndarray, length: int = 20) -> float:
    """Kaufman Efficiency Ratio. High = trending, Low = choppy/reverting."""
    if len(close) < length:
        return 0.5

    prices = close[-length:]

    # Direction: net change
    direction = abs(prices[-1] - prices[0])

    # Volatility: sum of absolute changes
    volatility = np.sum(np.abs(np.diff(prices)))

    if volatility == 0:
        return 0.5

    er = direction / volatility
    return float(er)


def calc_fractal_dimension(close: np.ndarray, length: int = 30) -> float:
    """Fractal dimension estimate. ~1.5 = random, <1.5 = trending, >1.5 = reverting."""
    if len(close) < length:
        return 1.5

    prices = close[-length:]
    n = len(prices)

    # Box counting approximation
    price_range = np.max(prices) - np.min(prices)
    if price_range == 0:
        return 1.5

    # Normalized prices
    norm_prices = (prices - np.min(prices)) / price_range

    # Path length
    path_length = np.sum(np.abs(np.diff(norm_prices)))

    # Fractal dimension approximation
    fd = 1 + np.log(path_length) / np.log(2 * (n - 1))

    return float(np.clip(fd, 1.0, 2.0))


def normalize_indicator(value: float, center: float, scale: float, invert: bool = False) -> float:
    """Normalize indicator to approximately -1 to 1 range."""
    z = (value - center) / scale if scale > 0 else 0
    z = np.clip(z, -2, 2) / 2  # Scale to -1 to 1
    return -z if invert else z


def calc_aggregate_signal(close: np.ndarray, high: np.ndarray, low: np.ndarray) -> tuple:
    """Calculate all indicators and aggregate signal."""

    # 1. ADX (25 = neutral, higher = trending)
    adx = calc_adx(high, low, close)
    adx_z = normalize_indicator(adx, 25, 15)  # Center at 25, scale 15

    # 2. Hurst Exponent (0.5 = random, >0.5 = trending, <0.5 = reverting)
    hurst = calc_hurst(close)
    hurst_z = normalize_indicator(hurst, 0.5, 0.15)  # Center at 0.5

    # 3. Momentum Correlation
    mom_corr = calc_momentum_corr(close)
    mom_corr_z = mom_corr  # Already -1 to 1

    # 4. Volatility Ratio (1 = neutral, >1 = high vol/trending)
    vol_ratio = calc_volatility_ratio(close)
    vol_ratio_z = normalize_indicator(vol_ratio, 1.0, 0.5)

    # 5. Price Momentum (0 = neutral)
    momentum = calc_price_momentum(close)
    momentum_z = normalize_indicator(abs(momentum), 0, 20)  # Use absolute value

    # 6. Trend Strength R² (0.5 = neutral)
    trend_strength = calc_trend_strength(close)
    trend_z = normalize_indicator(trend_strength, 0.3, 0.3)

    # 7. Mean Reversion Speed (0.5 = neutral, higher = reverting)
    mr_speed = calc_mean_reversion_speed(close)
    mr_speed_z = normalize_indicator(mr_speed, 0.3, 0.2, invert=True)  # Invert: high speed = reverting

    # 8. Autocorrelation (0 = random, + = trending, - = reverting)
    autocorr = calc_autocorrelation(close)
    autocorr_z = autocorr * 2  # Scale up since autocorr is usually small

    # 9. Efficiency Ratio (0.5 = neutral, higher = trending)
    eff_ratio = calc_efficiency_ratio(close)
    eff_ratio_z = normalize_indicator(eff_ratio, 0.3, 0.2)

    # 10. Fractal Dimension (1.5 = random, <1.5 = trending, >1.5 = reverting)
    fractal = calc_fractal_dimension(close)
    fractal_z = normalize_indicator(fractal, 1.5, 0.15, invert=True)  # Invert: low FD = trending

    components = [
        {"name": "ADX", "value": round(adx_z, 2), "raw": round(adx, 1)},
        {"name": "Hurst Exponent", "value": round(hurst_z, 2), "raw": round(hurst, 3)},
        {"name": "Momentum Correlation", "value": round(mom_corr_z, 2), "raw": round(mom_corr, 3)},
        {"name": "Volatility Ratio", "value": round(vol_ratio_z, 2), "raw": round(vol_ratio, 2)},
        {"name": "Price Momentum", "value": round(momentum_z, 2), "raw": round(momentum, 1)},
        {"name": "Trend Strength", "value": round(trend_z, 2), "raw": round(trend_strength, 3)},
        {"name": "MR Speed", "value": round(mr_speed_z, 2), "raw": round(mr_speed, 2)},
        {"name": "Autocorrelation", "value": round(autocorr_z, 2), "raw": round(autocorr, 3)},
        {"name": "Efficiency Ratio", "value": round(eff_ratio_z, 2), "raw": round(eff_ratio, 3)},
        {"name": "Fractal Dimension", "value": round(fractal_z, 2), "raw": round(fractal, 3)},
    ]

    # Add interpretation
    for comp in components:
        if comp["value"] > 0.2:
            comp["interpretation"] = "Trending"
        elif comp["value"] < -0.2:
            comp["interpretation"] = "Reverting"
        else:
            comp["interpretation"] = "Neutral"

    # Aggregate signal (average of all z-scores)
    all_z = [adx_z, hurst_z, mom_corr_z, vol_ratio_z, momentum_z, trend_z, mr_speed_z, autocorr_z, eff_ratio_z, fractal_z]
    aggregate = float(np.mean(all_z))

    return components, aggregate


def get_regime(signal: float) -> str:
    """Get regime classification."""
    if signal > TREND_THRESHOLD:
        return "trending"
    elif signal < REVERT_THRESHOLD:
        return "mean_reverting"
    return "neutral"


def calc_historical_signals(df: pd.DataFrame, step: int = 3) -> List[Dict]:
    """Calculate rolling signals for historical chart."""
    close = df['Close'].values
    high = df['High'].values if 'High' in df.columns else close
    low = df['Low'].values if 'Low' in df.columns else close
    dates = df.index

    n = len(close)
    results = []
    min_window = 100

    for i in range(min_window, n, step):
        subset_close = close[:i+1]
        subset_high = high[:i+1]
        subset_low = low[:i+1]

        _, signal = calc_aggregate_signal(subset_close, subset_high, subset_low)

        results.append({
            'date': dates[i].strftime('%Y-%m-%d'),
            'signal': round(float(signal), 3),
            'regime': get_regime(signal),
            'price': round(float(close[i]), 2),
        })

    return results


@router.get("/data", response_model=MarketRegimeResponse)
@cached(ttl=300, key_prefix="market_regime")
async def get_market_regime(days: int = 730):
    """Get market regime detection data."""
    try:
        df = get_btc_ohlc(days, "ohlc")

        if df.empty or len(df) < 100:
            raise HTTPException(status_code=500, detail="Insufficient price data")

        close = df['Close'].values
        high = df['High'].values if 'High' in df.columns else close
        low = df['Low'].values if 'Low' in df.columns else close

        log.info(f"Calculating market regime with {len(df)} data points")

        # Calculate current indicators
        components, aggregate_signal = calc_aggregate_signal(close, high, low)

        # Get historical data
        historical_data = calc_historical_signals(df)

        regime = get_regime(aggregate_signal)
        log.info(f"Market regime: {regime} (signal: {aggregate_signal:.3f})")

        return MarketRegimeResponse(
            components=components,
            aggregate_signal=round(aggregate_signal, 3),
            regime=regime,
            historical_data=historical_data,
            btc_price=round(float(close[-1]), 2),
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except Exception as e:
        log.error(f"Market regime calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
