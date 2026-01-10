"""Market Regime Detection Model (MRDM) - Detect trending vs mean-reverting markets.

Implements 10 statistical indicators with rolling z-score normalization:
1. ADX - Average Directional Index (high = trending)
2. Hurst Exponent (>0.5 = trending, <0.5 = mean-reverting)
3. Variance Ratio Test (VR > 1 = trending, VR < 1 = mean-reverting)
4. Half-Life of Mean Reversion (short = mean-reverting, long = trending)
5. Price/Momentum Correlation (high = trending)
6. Efficiency Ratio (high = trending, low = choppy/reverting)
7. Fractal Dimension (<1.5 = trending, >1.5 = reverting)
8. Autocorrelation (positive = trending, negative = reverting)
9. Trend Strength R² (high = trending)
10. Price Momentum (high absolute = trending)
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc, ensure_btc_current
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
        return 25.0

    tr = np.zeros(n - 1)
    for i in range(1, n):
        tr[i-1] = max(
            high[i] - low[i],
            abs(high[i] - close[i-1]),
            abs(low[i] - close[i-1])
        )

    plus_dm = np.zeros(n - 1)
    minus_dm = np.zeros(n - 1)
    for i in range(1, n):
        up_move = high[i] - high[i-1]
        down_move = low[i-1] - low[i]
        if up_move > down_move and up_move > 0:
            plus_dm[i-1] = up_move
        if down_move > up_move and down_move > 0:
            minus_dm[i-1] = down_move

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

    plus_di = np.where(atr > 0, 100 * smooth_plus / atr, 0)
    minus_di = np.where(atr > 0, 100 * smooth_minus / atr, 0)

    di_sum = plus_di + minus_di
    dx = np.where(di_sum > 0, 100 * np.abs(plus_di - minus_di) / di_sum, 0)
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

    mean_r = np.mean(log_returns)
    cumdev = np.cumsum(log_returns - mean_r)

    R = np.max(cumdev) - np.min(cumdev)
    S = np.std(log_returns, ddof=1)

    if S == 0 or R == 0:
        return 0.5

    rs = R / S
    n = len(log_returns)
    hurst = np.log(rs) / np.log(n)

    return float(np.clip(hurst, 0.0, 1.0))


def calc_variance_ratio(close: np.ndarray, period: int = 10) -> float:
    """Variance ratio test. VR < 1 = mean-reverting, VR > 1 = trending."""
    if len(close) < period * 3:
        return 1.0

    returns = np.diff(np.log(close))
    if len(returns) < period * 2:
        return 1.0

    # Variance of 1-period returns
    var_1 = np.var(returns[-100:]) if len(returns) > 100 else np.var(returns)

    # Calculate k-period returns
    k_returns = []
    for i in range(0, len(returns) - period + 1, period):
        k_ret = np.sum(returns[i:i+period])
        k_returns.append(k_ret)

    if len(k_returns) < 5 or var_1 == 0:
        return 1.0

    var_k = np.var(k_returns)

    # VR = var(k-period) / (k * var(1-period))
    vr = var_k / (period * var_1)
    return float(np.clip(vr, 0.2, 3.0))


def calc_half_life(close: np.ndarray, lookback: int = 100) -> float:
    """Half-life of mean reversion using OLS regression (OU process)."""
    if len(close) < lookback:
        lookback = len(close)
    if lookback < 30:
        return 50.0

    prices = close[-lookback:]
    lag = prices[:-1]
    delta = np.diff(prices)

    # Regress delta on lag: delta_t = alpha + beta * price_{t-1}
    X = np.column_stack([np.ones(len(lag)), lag])
    try:
        beta = np.linalg.lstsq(X, delta, rcond=None)[0][1]
    except Exception:
        return 50.0

    if beta >= 0:
        return 200.0  # No mean reversion (trending)

    half_life = -np.log(2) / beta

    return float(np.clip(half_life, 1, 200))


def calc_momentum_corr(close: np.ndarray, fast: int = 12, slow: int = 26, length: int = 50) -> float:
    """Correlation between price and MACD."""
    if len(close) < slow + length:
        return 0.0

    ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
    ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
    macd = ema_fast - ema_slow

    price_recent = close[-length:]
    macd_recent = macd[-length:]

    if np.std(price_recent) == 0 or np.std(macd_recent) == 0:
        return 0.0

    corr = np.corrcoef(price_recent, macd_recent)[0, 1]
    return float(corr) if not np.isnan(corr) else 0.0


def calc_efficiency_ratio(close: np.ndarray, length: int = 20) -> float:
    """Kaufman Efficiency Ratio. High = trending, Low = choppy/reverting."""
    if len(close) < length:
        return 0.5

    prices = close[-length:]
    direction = abs(prices[-1] - prices[0])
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

    price_range = np.max(prices) - np.min(prices)
    if price_range == 0:
        return 1.5

    norm_prices = (prices - np.min(prices)) / price_range
    path_length = np.sum(np.abs(np.diff(norm_prices)))

    fd = 1 + np.log(path_length) / np.log(2 * (n - 1))

    return float(np.clip(fd, 1.0, 2.0))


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


def calc_trend_strength(close: np.ndarray, length: int = 50) -> float:
    """Linear regression R-squared. High = strong trend."""
    if len(close) < length:
        return 0.0

    prices = close[-length:]
    x = np.arange(length)

    slope, intercept = np.polyfit(x, prices, 1)
    predicted = slope * x + intercept

    ss_res = np.sum((prices - predicted) ** 2)
    ss_tot = np.sum((prices - np.mean(prices)) ** 2)

    if ss_tot == 0:
        return 0.0

    r_squared = 1 - (ss_res / ss_tot)
    return float(r_squared)


def calc_price_momentum(close: np.ndarray, length: int = 20) -> float:
    """Price momentum as percentage change."""
    if len(close) < length:
        return 0.0

    return float((close[-1] / close[-length] - 1) * 100)


def rolling_normalize(hist_values: np.ndarray, current: float, lookback: int = 252) -> float:
    """Normalize using rolling mean/std from historical values."""
    if len(hist_values) < 10:
        return 0.0

    if len(hist_values) < lookback:
        lookback = len(hist_values)

    hist = hist_values[-lookback:]
    mean = np.mean(hist)
    std = np.std(hist)

    if std == 0:
        return 0.0

    z = (current - mean) / std
    return float(np.clip(z, -2, 2) / 2)  # Scale to -1 to 1


def calc_all_raw_indicators(close: np.ndarray, high: np.ndarray, low: np.ndarray) -> Dict[str, float]:
    """Calculate all raw indicator values (before normalization)."""
    return {
        'adx': calc_adx(high, low, close),
        'hurst': calc_hurst(close),
        'vr': calc_variance_ratio(close),
        'half_life': calc_half_life(close),
        'mom_corr': calc_momentum_corr(close),
        'eff_ratio': calc_efficiency_ratio(close),
        'fractal': calc_fractal_dimension(close),
        'autocorr': calc_autocorrelation(close),
        'trend_str': calc_trend_strength(close),
        'momentum': abs(calc_price_momentum(close)),  # Use absolute value
    }


def get_historical_indicators(df: pd.DataFrame, step: int = 3) -> tuple:
    """Pre-compute all indicators at each time point for rolling normalization."""
    close = df['Close'].values
    high = df['High'].values if 'High' in df.columns else close
    low = df['Low'].values if 'Low' in df.columns else close
    dates = df.index

    n = len(close)
    min_window = 100

    # Storage for historical indicator values
    hist_indicators = {
        'adx': [], 'hurst': [], 'vr': [], 'half_life': [],
        'mom_corr': [], 'eff_ratio': [], 'fractal': [], 'autocorr': [],
        'trend_str': [], 'momentum': []
    }
    hist_dates = []
    hist_prices = []

    # First pass: calculate raw indicators at each time point
    for i in range(min_window, n, step):
        subset_close = close[:i+1]
        subset_high = high[:i+1]
        subset_low = low[:i+1]

        raw = calc_all_raw_indicators(subset_close, subset_high, subset_low)

        for key in hist_indicators:
            hist_indicators[key].append(raw[key])

        hist_dates.append(dates[i])
        hist_prices.append(close[i])

    # Convert to numpy arrays
    for key in hist_indicators:
        hist_indicators[key] = np.array(hist_indicators[key])

    return hist_indicators, hist_dates, hist_prices


def normalize_with_direction(value: float, hist: np.ndarray, invert: bool = False) -> float:
    """Normalize indicator value using historical distribution with optional inversion."""
    z = rolling_normalize(hist, value)
    return -z if invert else z


def calc_historical_signals(df: pd.DataFrame, step: int = 3) -> List[Dict]:
    """Calculate rolling signals for historical chart using proper normalization."""

    # Get all historical raw indicators
    hist_indicators, hist_dates, hist_prices = get_historical_indicators(df, step)

    n = len(hist_dates)
    results = []

    # Second pass: normalize and aggregate using rolling window
    for i in range(n):
        # Use indicators up to this point for normalization context
        lookback = min(i + 1, 252)

        # Get normalized z-scores for each indicator
        # ADX: high = trending (positive)
        adx_z = rolling_normalize(hist_indicators['adx'][:i+1], hist_indicators['adx'][i], lookback)

        # Hurst: > 0.5 = trending, < 0.5 = reverting
        # Raw hurst centered at 0.5, so normalize and check direction
        hurst_val = hist_indicators['hurst'][i]
        hurst_z = rolling_normalize(hist_indicators['hurst'][:i+1], hurst_val, lookback)

        # Variance Ratio: VR > 1 = trending, VR < 1 = reverting
        vr_val = hist_indicators['vr'][i]
        vr_z = rolling_normalize(hist_indicators['vr'][:i+1], vr_val, lookback)

        # Half-Life: short = reverting (negative), long = trending (positive)
        hl_val = hist_indicators['half_life'][i]
        hl_z = rolling_normalize(hist_indicators['half_life'][:i+1], hl_val, lookback)

        # Momentum Correlation: high = trending
        mom_corr_z = rolling_normalize(hist_indicators['mom_corr'][:i+1], hist_indicators['mom_corr'][i], lookback)

        # Efficiency Ratio: high = trending
        eff_z = rolling_normalize(hist_indicators['eff_ratio'][:i+1], hist_indicators['eff_ratio'][i], lookback)

        # Fractal Dimension: < 1.5 = trending (invert: low FD = positive signal)
        fractal_z = -rolling_normalize(hist_indicators['fractal'][:i+1], hist_indicators['fractal'][i], lookback)

        # Autocorrelation: positive = trending (already in right direction)
        autocorr_z = rolling_normalize(hist_indicators['autocorr'][:i+1], hist_indicators['autocorr'][i], lookback)

        # Trend Strength: high = trending
        trend_z = rolling_normalize(hist_indicators['trend_str'][:i+1], hist_indicators['trend_str'][i], lookback)

        # Price Momentum: high absolute = trending
        momentum_z = rolling_normalize(hist_indicators['momentum'][:i+1], hist_indicators['momentum'][i], lookback)

        # Aggregate signal
        all_z = [adx_z, hurst_z, vr_z, hl_z, mom_corr_z, eff_z, fractal_z, autocorr_z, trend_z, momentum_z]
        signal = float(np.mean(all_z))

        # Determine regime
        if signal > TREND_THRESHOLD:
            regime = "trending"
        elif signal < REVERT_THRESHOLD:
            regime = "mean_reverting"
        else:
            regime = "neutral"

        results.append({
            'date': hist_dates[i].strftime('%Y-%m-%d'),
            'signal': round(signal, 3),
            'regime': regime,
            'price': round(float(hist_prices[i]), 2),
        })

    return results


def calc_aggregate_signal_with_history(close: np.ndarray, high: np.ndarray, low: np.ndarray,
                                        hist_indicators: Dict[str, np.ndarray]) -> tuple:
    """Calculate current indicators and normalize using full historical context."""

    # Calculate current raw values
    raw = calc_all_raw_indicators(close, high, low)

    # Normalize each using historical distribution
    adx_z = rolling_normalize(hist_indicators['adx'], raw['adx'])
    hurst_z = rolling_normalize(hist_indicators['hurst'], raw['hurst'])
    vr_z = rolling_normalize(hist_indicators['vr'], raw['vr'])
    hl_z = rolling_normalize(hist_indicators['half_life'], raw['half_life'])
    mom_corr_z = rolling_normalize(hist_indicators['mom_corr'], raw['mom_corr'])
    eff_z = rolling_normalize(hist_indicators['eff_ratio'], raw['eff_ratio'])
    fractal_z = -rolling_normalize(hist_indicators['fractal'], raw['fractal'])  # Inverted
    autocorr_z = rolling_normalize(hist_indicators['autocorr'], raw['autocorr'])
    trend_z = rolling_normalize(hist_indicators['trend_str'], raw['trend_str'])
    momentum_z = rolling_normalize(hist_indicators['momentum'], raw['momentum'])

    components = [
        {"name": "ADX", "value": round(adx_z, 2), "raw": round(raw['adx'], 1)},
        {"name": "Hurst Exponent", "value": round(hurst_z, 2), "raw": round(raw['hurst'], 3)},
        {"name": "Variance Ratio", "value": round(vr_z, 2), "raw": round(raw['vr'], 3)},
        {"name": "Half-Life", "value": round(hl_z, 2), "raw": round(raw['half_life'], 1)},
        {"name": "Momentum Corr", "value": round(mom_corr_z, 2), "raw": round(raw['mom_corr'], 3)},
        {"name": "Efficiency Ratio", "value": round(eff_z, 2), "raw": round(raw['eff_ratio'], 3)},
        {"name": "Fractal Dimension", "value": round(fractal_z, 2), "raw": round(raw['fractal'], 3)},
        {"name": "Autocorrelation", "value": round(autocorr_z, 2), "raw": round(raw['autocorr'], 3)},
        {"name": "Trend Strength", "value": round(trend_z, 2), "raw": round(raw['trend_str'], 3)},
        {"name": "Price Momentum", "value": round(momentum_z, 2), "raw": round(abs(calc_price_momentum(close)), 1)},
    ]

    # Add interpretation
    for comp in components:
        if comp["value"] > 0.2:
            comp["interpretation"] = "Trending"
        elif comp["value"] < -0.2:
            comp["interpretation"] = "Reverting"
        else:
            comp["interpretation"] = "Neutral"

    # Aggregate signal
    all_z = [adx_z, hurst_z, vr_z, hl_z, mom_corr_z, eff_z, fractal_z, autocorr_z, trend_z, momentum_z]
    aggregate = float(np.mean(all_z))

    return components, aggregate


def get_regime(signal: float) -> str:
    """Get regime classification."""
    if signal > TREND_THRESHOLD:
        return "trending"
    elif signal < REVERT_THRESHOLD:
        return "mean_reverting"
    return "neutral"


@router.get("/data", response_model=MarketRegimeResponse)
@cached(ttl=300, key_prefix="market_regime")
async def get_market_regime(days: int = 730):
    """Get market regime detection data with on-demand BTC data updates."""
    try:
        # Ensure BTC data is current before calculating
        ensure_btc_current()

        df = get_btc_ohlc(days, "ohlc")

        if df.empty or len(df) < 100:
            raise HTTPException(status_code=500, detail="Insufficient price data")

        close = df['Close'].values
        high = df['High'].values if 'High' in df.columns else close
        low = df['Low'].values if 'Low' in df.columns else close

        log.info(f"Calculating market regime with {len(df)} data points")

        # Get historical data with rolling normalization
        historical_data = calc_historical_signals(df)

        # Build historical indicator arrays for current signal normalization
        hist_indicators, _, _ = get_historical_indicators(df, step=3)

        # Calculate current indicators with historical context
        components, aggregate_signal = calc_aggregate_signal_with_history(
            close, high, low, hist_indicators
        )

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
