"""Market Regime Detection Model (MRDM) - Detect trending vs mean-reverting markets.

Implements 10 statistical indicators:
1. ADX - Average Directional Index
2. KPSS Test - Stationarity test
3. ADF Test - Augmented Dickey-Fuller
4. Phillips-Perron Test
5. Hurst Exponent
6. Price/Momentum Correlation
7. Relative Price Change
8. GARCH Volatility
9. Wavelet Transform
10. Half-Life of Mean Reversion
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from coingecko_client import get_btc_ohlc
from cache import cached
from logging_config import get_logger

log = get_logger("market_regime")

router = APIRouter()

# Configuration
TREND_THRESHOLD = 0.19
REVERT_THRESHOLD = -0.19


class MarketRegimeResponse(BaseModel):
    components: List[Dict]
    aggregate_signal: float
    regime: str
    historical_data: List[Dict]
    btc_price: float
    last_updated: str


def calc_adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> float:
    """Calculate Average Directional Index."""
    n = len(close)
    if n < period + 1:
        return 0.0

    # True Range
    tr = np.maximum(high[1:] - low[1:],
                    np.maximum(np.abs(high[1:] - close[:-1]),
                              np.abs(low[1:] - close[:-1])))

    # Directional Movement
    up_move = high[1:] - high[:-1]
    down_move = low[:-1] - low[1:]

    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)

    # Smoothed averages (Wilder's smoothing)
    def wilder_smooth(arr, period):
        result = np.zeros(len(arr))
        result[period-1] = np.sum(arr[:period])
        for i in range(period, len(arr)):
            result[i] = result[i-1] - result[i-1]/period + arr[i]
        return result

    atr = wilder_smooth(tr, period)
    plus_di = wilder_smooth(plus_dm, period)
    minus_di = wilder_smooth(minus_dm, period)

    # Avoid division by zero
    atr = np.where(atr == 0, 1e-10, atr)

    plus_di = 100 * plus_di / atr
    minus_di = 100 * minus_di / atr

    # DX and ADX
    di_sum = plus_di + minus_di
    di_sum = np.where(di_sum == 0, 1e-10, di_sum)
    dx = 100 * np.abs(plus_di - minus_di) / di_sum

    # Final ADX (smoothed DX)
    adx = wilder_smooth(dx[period:], period)

    if len(adx) == 0 or adx[-1] == 0:
        return 0.0

    return float(adx[-1])


def calc_kpss(prices: np.ndarray, length: int = 100) -> float:
    """KPSS stationarity test. High value = mean-reverting."""
    if len(prices) < length:
        return 0.0

    prices = prices[-length:]
    n = len(prices)

    # Linear regression
    x = np.arange(n)
    slope = np.cov(x, prices)[0, 1] / np.var(x) if np.var(x) > 0 else 0
    intercept = np.mean(prices) - slope * np.mean(x)
    residuals = prices - (slope * x + intercept)

    # Partial sums
    partial_sums = np.cumsum(residuals)

    # Long-run variance estimation (Newey-West style)
    lag = int(np.floor(4 * (n / 100) ** 0.25))
    gamma0 = np.sum(residuals ** 2) / n

    gamma_sum = 0
    for i in range(1, lag + 1):
        weight = 1 - i / (lag + 1)
        gamma_i = np.sum(residuals[i:] * residuals[:-i]) / n
        gamma_sum += 2 * weight * gamma_i

    long_run_var = gamma0 + gamma_sum
    if long_run_var <= 0:
        long_run_var = gamma0

    # KPSS statistic
    kpss_stat = np.sum(partial_sums ** 2) / (n ** 2 * long_run_var)

    return float(kpss_stat)


def calc_adf(prices: np.ndarray, lookback: int = 100) -> float:
    """Augmented Dickey-Fuller test. Low value = trending."""
    if len(prices) < lookback + 1:
        return 0.0

    prices = prices[-lookback:]
    y = np.diff(prices)
    y_lag = prices[:-1]

    n = len(y)
    if n < 10:
        return 0.0

    # Simple regression: y_t = gamma * y_{t-1} + epsilon
    x = y_lag - np.mean(y_lag)
    gamma = np.sum(x * y) / np.sum(x ** 2) if np.sum(x ** 2) > 0 else 0

    residuals = y - gamma * (y_lag - np.mean(y_lag))
    se_gamma = np.sqrt(np.sum(residuals ** 2) / (n - 1) / np.sum(x ** 2)) if np.sum(x ** 2) > 0 else 1

    # t-statistic
    t_stat = gamma / se_gamma if se_gamma > 0 else 0

    return float(t_stat)


def calc_pp(prices: np.ndarray, length: int = 100) -> float:
    """Phillips-Perron test for trend detection."""
    if len(prices) < length + 1:
        return 0.0

    prices = prices[-length:]
    log_returns = np.diff(np.log(prices))

    if len(log_returns) < 10:
        return 0.0

    y = log_returns[1:]
    y_lag = log_returns[:-1]

    n = len(y)

    # Regression
    mean_y = np.mean(y)
    mean_y_lag = np.mean(y_lag)

    cov = np.sum((y - mean_y) * (y_lag - mean_y_lag))
    var = np.sum((y_lag - mean_y_lag) ** 2)

    if var == 0:
        return 0.0

    beta = cov / var
    residuals = y - beta * y_lag
    sigma2 = np.sum(residuals ** 2) / n

    # PP statistic
    pp_stat = (beta - 1) / np.sqrt(sigma2 / var) if sigma2 > 0 and var > 0 else 0

    return float(pp_stat)


def calc_hurst(prices: np.ndarray, length: int = 100) -> float:
    """Hurst exponent. H > 0.5 = trending, H < 0.5 = mean-reverting."""
    if len(prices) < length:
        return 0.5

    prices = prices[-length:]
    n = len(prices)

    # Log returns
    returns = np.diff(np.log(prices))

    if len(returns) < 20:
        return 0.5

    # R/S analysis
    mean_r = np.mean(returns)
    cumdev = np.cumsum(returns - mean_r)

    R = np.max(cumdev) - np.min(cumdev)
    S = np.std(returns, ddof=1)

    if S == 0 or R == 0:
        return 0.5

    # Hurst = log(R/S) / log(n)
    rs = R / S
    hurst = np.log(rs) / np.log(n)

    # Clamp to reasonable range
    hurst = max(0.0, min(1.0, hurst))

    return float(hurst)


def calc_price_momentum_correlation(close: np.ndarray, fast: int = 12, slow: int = 26, corr_length: int = 50) -> float:
    """Correlation between price and MACD."""
    if len(close) < slow + corr_length:
        return 0.0

    # MACD
    ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
    ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
    macd = ema_fast - ema_slow

    # Correlation over recent period
    price_recent = close[-corr_length:]
    macd_recent = macd[-corr_length:]

    corr = np.corrcoef(price_recent, macd_recent)[0, 1]

    if np.isnan(corr):
        return 0.0

    return float(corr)


def calc_relative_price_change(close: np.ndarray, length: int = 10) -> float:
    """Smoothed relative price change."""
    if len(close) < length + 1:
        return 0.0

    # Percentage changes
    pct_changes = np.diff(close) / close[:-1]

    # Simple moving average
    sma = np.mean(pct_changes[-length:])

    return float(sma)


def calc_garch(returns: np.ndarray, alpha: float = 0.1, beta: float = 0.85) -> float:
    """GARCH(1,1) volatility estimate."""
    if len(returns) < 50:
        return 0.0

    omega = (1 - alpha - beta) * np.var(returns)

    # Initialize
    sigma2 = np.var(returns)

    # Iterate
    for r in returns[-100:]:
        sigma2 = omega + alpha * r ** 2 + beta * sigma2

    return float(np.sqrt(sigma2))


def calc_wavelet(prices: np.ndarray, length: int = 32) -> float:
    """Haar wavelet transform for trend detection."""
    if len(prices) < length:
        return 0.0

    prices = prices[-length:]

    # Haar wavelet: sum of alternating weighted differences
    half = length // 2
    first_half = prices[:half]
    second_half = prices[half:]

    wavelet = np.mean(second_half) - np.mean(first_half)

    # Normalize by price level
    normalized = wavelet / np.mean(prices) if np.mean(prices) > 0 else 0

    return float(normalized)


def calc_half_life(prices: np.ndarray, lookback: int = 100) -> float:
    """Half-life of mean reversion. Shorter = faster mean reversion."""
    if len(prices) < lookback + 1:
        return 100.0

    prices = prices[-lookback:]

    # Regression of price change on lagged price
    y = np.diff(prices)
    x = prices[:-1]

    # Demean
    x_dm = x - np.mean(x)

    if np.sum(x_dm ** 2) == 0:
        return 100.0

    theta = np.sum(x_dm * y) / np.sum(x_dm ** 2)

    # Half-life = -ln(2) / theta
    if theta >= 0:
        return 100.0  # Not mean-reverting

    half_life = -np.log(2) / theta

    # Clamp to reasonable range
    half_life = max(1.0, min(500.0, half_life))

    return float(half_life)


def normalize_to_zscore(value: float, values_history: np.ndarray) -> float:
    """Normalize value to z-score based on historical distribution."""
    if len(values_history) < 2:
        return 0.0

    mean = np.mean(values_history)
    std = np.std(values_history)

    if std == 0:
        return 0.0

    zscore = (value - mean) / std

    # Clamp to -1 to 1
    return float(np.clip(zscore / 3, -1, 1))


def get_interpretation(zscore: float) -> str:
    """Get interpretation string based on z-score."""
    if zscore > 0.19:
        return "Trending"
    elif zscore < -0.19:
        return "Reverting"
    return "Neutral"


def get_regime(signal: float) -> str:
    """Get regime classification."""
    if signal > TREND_THRESHOLD:
        return "trending"
    elif signal < REVERT_THRESHOLD:
        return "mean_reverting"
    return "neutral"


def calc_all_indicators(df: pd.DataFrame) -> Dict:
    """Calculate all 10 indicators for current values."""
    close = df['Close'].values
    high = df['High'].values if 'High' in df.columns else close
    low = df['Low'].values if 'Low' in df.columns else close
    returns = np.diff(np.log(close))

    # Calculate each indicator
    adx = calc_adx(high, low, close)
    kpss = calc_kpss(close)
    adf = calc_adf(close)
    pp = calc_pp(close)
    hurst = calc_hurst(close)
    pmc = calc_price_momentum_correlation(close)
    rpc = calc_relative_price_change(close)
    garch = calc_garch(returns)
    wavelet = calc_wavelet(close)
    half_life = calc_half_life(close)

    return {
        'adx': adx,
        'kpss': kpss,
        'adf': adf,
        'pp': pp,
        'hurst': hurst,
        'pmc': pmc,
        'rpc': rpc,
        'garch': garch,
        'wavelet': wavelet,
        'half_life': half_life,
    }


def calc_rolling_signal(df: pd.DataFrame, window: int = 200) -> List[Dict]:
    """Calculate rolling aggregate signal for historical chart."""
    close = df['Close'].values
    high = df['High'].values if 'High' in df.columns else close
    low = df['Low'].values if 'Low' in df.columns else close
    dates = df.index

    n = len(close)
    results = []

    # Calculate signals at regular intervals (every 5 days for performance)
    step = 5

    for i in range(window, n, step):
        subset_close = close[:i+1]
        subset_high = high[:i+1]
        subset_low = low[:i+1]
        subset_returns = np.diff(np.log(subset_close))

        # Calculate indicators
        adx = calc_adx(subset_high[-200:], subset_low[-200:], subset_close[-200:])
        kpss = calc_kpss(subset_close[-100:])
        adf = calc_adf(subset_close[-100:])
        pp = calc_pp(subset_close[-100:])
        hurst = calc_hurst(subset_close[-100:])
        pmc = calc_price_momentum_correlation(subset_close[-100:])
        rpc = calc_relative_price_change(subset_close[-20:])
        garch = calc_garch(subset_returns[-100:])
        wavelet = calc_wavelet(subset_close[-32:])
        half_life = calc_half_life(subset_close[-100:])

        # Normalize to z-scores (simplified - compare to typical ranges)
        adx_z = normalize_to_zscore(adx, np.array([15, 20, 25, 30, 35, 40, 50]))  # ADX typically 15-50
        kpss_z = -normalize_to_zscore(kpss, np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0]))  # High KPSS = reverting
        adf_z = normalize_to_zscore(adf, np.array([-3, -2.5, -2, -1.5, -1, -0.5, 0]))  # Low ADF = trending
        pp_z = normalize_to_zscore(pp, np.array([-3, -2.5, -2, -1.5, -1, -0.5, 0]))
        hurst_z = normalize_to_zscore(hurst - 0.5, np.array([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3]))  # Center at 0.5
        pmc_z = pmc  # Already -1 to 1
        rpc_z = np.clip(rpc * 100, -1, 1)  # Scale percentage
        garch_z = normalize_to_zscore(garch, np.array([0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.1]))
        wavelet_z = np.clip(wavelet * 20, -1, 1)
        half_life_z = -normalize_to_zscore(half_life, np.array([10, 20, 30, 50, 70, 100, 150]))  # Short HL = reverting

        # Aggregate
        signals = [adx_z, kpss_z, adf_z, pp_z, hurst_z, pmc_z, rpc_z, garch_z, wavelet_z, half_life_z]
        valid_signals = [s for s in signals if not np.isnan(s)]

        if valid_signals:
            agg_signal = np.mean(valid_signals)
        else:
            agg_signal = 0.0

        results.append({
            'date': dates[i].strftime('%Y-%m-%d'),
            'signal': round(float(agg_signal), 3),
            'regime': get_regime(agg_signal),
            'price': round(float(close[i]), 2),
        })

    return results


@router.get("/data", response_model=MarketRegimeResponse)
@cached(ttl=300, key_prefix="market_regime")
async def get_market_regime(days: int = 730):
    """Get market regime detection data."""
    try:
        # Get BTC OHLC data
        df = get_btc_ohlc(days, "ohlc")

        if df.empty or len(df) < 200:
            raise HTTPException(status_code=500, detail="Insufficient price data")

        close = df['Close'].values
        high = df['High'].values if 'High' in df.columns else close
        low = df['Low'].values if 'Low' in df.columns else close
        returns = np.diff(np.log(close))

        log.info(f"Calculating market regime with {len(df)} data points")

        # Calculate all current indicators
        indicators = calc_all_indicators(df)

        # Normalize each indicator to z-score
        adx_z = normalize_to_zscore(indicators['adx'], np.array([15, 20, 25, 30, 35, 40, 50]))
        kpss_z = -normalize_to_zscore(indicators['kpss'], np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0]))
        adf_z = normalize_to_zscore(indicators['adf'], np.array([-3, -2.5, -2, -1.5, -1, -0.5, 0]))
        pp_z = normalize_to_zscore(indicators['pp'], np.array([-3, -2.5, -2, -1.5, -1, -0.5, 0]))
        hurst_z = normalize_to_zscore(indicators['hurst'] - 0.5, np.array([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3]))
        pmc_z = indicators['pmc']
        rpc_z = np.clip(indicators['rpc'] * 100, -1, 1)
        garch_z = normalize_to_zscore(indicators['garch'], np.array([0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.1]))
        wavelet_z = np.clip(indicators['wavelet'] * 20, -1, 1)
        half_life_z = -normalize_to_zscore(indicators['half_life'], np.array([10, 20, 30, 50, 70, 100, 150]))

        # Build components list
        components = [
            {"name": "ADX", "value": round(adx_z, 2), "interpretation": get_interpretation(adx_z)},
            {"name": "KPSS Test", "value": round(kpss_z, 2), "interpretation": get_interpretation(kpss_z)},
            {"name": "ADF Test", "value": round(adf_z, 2), "interpretation": get_interpretation(adf_z)},
            {"name": "PP Test", "value": round(pp_z, 2), "interpretation": get_interpretation(pp_z)},
            {"name": "Hurst Exponent", "value": round(hurst_z, 2), "interpretation": get_interpretation(hurst_z)},
            {"name": "Price/Momentum Corr", "value": round(pmc_z, 2), "interpretation": get_interpretation(pmc_z)},
            {"name": "Relative Price Change", "value": round(float(rpc_z), 2), "interpretation": get_interpretation(float(rpc_z))},
            {"name": "GARCH Volatility", "value": round(garch_z, 2), "interpretation": get_interpretation(garch_z)},
            {"name": "Wavelet Transform", "value": round(float(wavelet_z), 2), "interpretation": get_interpretation(float(wavelet_z))},
            {"name": "Half-Life of MR", "value": round(half_life_z, 2), "interpretation": get_interpretation(half_life_z)},
        ]

        # Aggregate signal
        all_zscores = [adx_z, kpss_z, adf_z, pp_z, hurst_z, pmc_z, float(rpc_z), garch_z, float(wavelet_z), half_life_z]
        aggregate_signal = float(np.mean(all_zscores))

        # Get historical data for chart
        historical_data = calc_rolling_signal(df)

        log.info(f"Market regime: {get_regime(aggregate_signal)} (signal: {aggregate_signal:.3f})")

        return MarketRegimeResponse(
            components=components,
            aggregate_signal=round(aggregate_signal, 3),
            regime=get_regime(aggregate_signal),
            historical_data=historical_data,
            btc_price=round(float(close[-1]), 2),
            last_updated=datetime.now(timezone.utc).isoformat(),
        )

    except Exception as e:
        log.error(f"Market regime calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
