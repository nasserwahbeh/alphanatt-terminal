"""
Bitcoin On-Chain & Technical Metrics Dashboard
Premium-quality indicators similar to Glassnode/CryptoQuant

This module calculates or approximates various on-chain metrics:
- Some use free APIs (Fear & Greed, basic blockchain data)
- Some are approximated from price action (MVRV proxy, Realized Price proxy)
- Some are pure technical (Pi Cycle, Rainbow, Golden Ratio)
"""

import numpy as np
import pandas as pd
import yfinance as yf
import requests
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple


# ============================================================================
# DATA FETCHING
# ============================================================================

def get_btc_price_data(years: int = 5) -> pd.DataFrame:
    """Fetch BTC historical price data."""
    end = datetime.now()
    start = end - timedelta(days=years * 365)
    
    df = yf.download("BTC-USD", start=start, end=end, interval="1d", progress=False)
    
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    df = df.ffill().bfill()
    return df


def get_fear_greed_index() -> Dict[str, Any]:
    """Fetch Fear & Greed Index from alternative.me API."""
    try:
        # Current value
        response = requests.get(
            "https://api.alternative.me/fng/?limit=1",
            timeout=10
        )
        data = response.json()
        current = data['data'][0]
        
        # Historical (last 365 days)
        response_hist = requests.get(
            "https://api.alternative.me/fng/?limit=365",
            timeout=10
        )
        hist_data = response_hist.json()['data']
        
        # Convert to DataFrame
        df = pd.DataFrame(hist_data)
        df['value'] = pd.to_numeric(df['value'])
        df['timestamp'] = pd.to_datetime(df['timestamp'].astype(int), unit='s')
        df = df.set_index('timestamp').sort_index()
        
        return {
            'current_value': int(current['value']),
            'classification': current['value_classification'],
            'history': df,
        }
    except Exception as e:
        return {
            'current_value': None,
            'classification': 'Unknown',
            'history': pd.DataFrame(),
            'error': str(e)
        }


# ============================================================================
# TECHNICAL INDICATORS
# ============================================================================

def calculate_pi_cycle_top(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Pi Cycle Top Indicator
    Uses 111-day MA and 350-day MA x 2
    Historically signals tops when 111DMA crosses above 350DMA x 2
    """
    close = df['Close']
    
    ma_111 = close.rolling(111).mean()
    ma_350_x2 = close.rolling(350).mean() * 2
    
    current_price = close.iloc[-1]
    current_111 = ma_111.iloc[-1]
    current_350_x2 = ma_350_x2.iloc[-1]
    
    # Distance to cross
    if current_111 < current_350_x2:
        pct_to_cross = ((current_350_x2 - current_111) / current_111) * 100
        status = "Below"
    else:
        pct_to_cross = ((current_111 - current_350_x2) / current_350_x2) * 100
        status = "Above (Warning)"
    
    return {
        'ma_111': ma_111,
        'ma_350_x2': ma_350_x2,
        'current_111': current_111,
        'current_350_x2': current_350_x2,
        'pct_to_cross': pct_to_cross,
        'status': status,
        'signal': 'SELL' if status == "Above (Warning)" else 'NEUTRAL',
    }


def calculate_200wma_multiple(df: pd.DataFrame) -> Dict[str, Any]:
    """
    200 Week Moving Average Multiple
    Price / 200WMA - historically bottoms around 0.5-0.8x, tops around 5-6x
    """
    close = df['Close']
    
    # 200 weeks = 1400 days
    ma_200w = close.rolling(1400).mean()
    
    current_price = close.iloc[-1]
    current_200w = ma_200w.iloc[-1]
    
    multiple = current_price / current_200w if current_200w > 0 else 0
    
    # Determine zone
    if multiple < 1:
        zone = "Undervalued"
        color = "green"
    elif multiple < 2:
        zone = "Fair Value"
        color = "yellow"
    elif multiple < 3.5:
        zone = "Elevated"
        color = "orange"
    else:
        zone = "Overheated"
        color = "red"
    
    return {
        'ma_200w': ma_200w,
        'current_200w': current_200w,
        'multiple': multiple,
        'zone': zone,
        'color': color,
    }


def calculate_golden_ratio_multiplier(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Golden Ratio Multiplier
    350DMA multiplied by golden ratio (1.618) and Fibonacci levels
    """
    close = df['Close']
    
    ma_350 = close.rolling(350).mean()
    
    current_price = close.iloc[-1]
    current_350 = ma_350.iloc[-1]
    
    # Golden ratio levels
    levels = {
        'x1': current_350,
        'x1.6': current_350 * 1.618,
        'x2': current_350 * 2,
        'x3': current_350 * 3,
        'x5': current_350 * 5,
    }
    
    # Find current position
    if current_price < levels['x1']:
        zone = "Below 350DMA"
    elif current_price < levels['x1.6']:
        zone = "1x - 1.6x"
    elif current_price < levels['x2']:
        zone = "1.6x - 2x"
    elif current_price < levels['x3']:
        zone = "2x - 3x"
    else:
        zone = "Above 3x (Danger)"
    
    return {
        'ma_350': ma_350,
        'levels': levels,
        'current_level': current_price / current_350 if current_350 > 0 else 0,
        'zone': zone,
    }


def calculate_rainbow_bands(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Bitcoin Rainbow Chart
    Logarithmic regression with color bands
    """
    close = df['Close'].dropna()
    
    # Calculate log regression
    days_since_genesis = np.arange(len(close))
    log_price = np.log10(close.values + 1)
    
    # Fit logarithmic curve: y = a * ln(x) + b
    # Use days from a reference point
    x = days_since_genesis + 1
    log_x = np.log(x)
    
    # Linear regression on log(price) vs log(days)
    coeffs = np.polyfit(log_x, log_price, 1)
    regression = coeffs[0] * log_x + coeffs[1]
    
    # Convert back from log
    fair_value = 10 ** regression
    
    # Rainbow bands (multipliers of fair value)
    bands = {
        'fire_sale': fair_value * 0.4,
        'buy': fair_value * 0.6,
        'accumulate': fair_value * 0.8,
        'fair': fair_value,
        'hold': fair_value * 1.5,
        'bubble': fair_value * 2.5,
        'fomo': fair_value * 4,
        'sell': fair_value * 6,
    }
    
    current_price = close.iloc[-1]
    current_fair = fair_value[-1]
    
    # Determine current band
    ratio = current_price / current_fair
    if ratio < 0.5:
        current_band = "Fire Sale"
        color = "#0000ff"
    elif ratio < 0.7:
        current_band = "Buy"
        color = "#00ff00"
    elif ratio < 0.9:
        current_band = "Accumulate"
        color = "#80ff00"
    elif ratio < 1.2:
        current_band = "Fair Value"
        color = "#ffff00"
    elif ratio < 2:
        current_band = "Hold"
        color = "#ffa500"
    elif ratio < 3:
        current_band = "Bubble"
        color = "#ff6600"
    else:
        current_band = "Sell"
        color = "#ff0000"
    
    return {
        'bands': bands,
        'fair_value': fair_value,
        'current_band': current_band,
        'color': color,
        'ratio': ratio,
    }


# ============================================================================
# ON-CHAIN PROXY METRICS (Approximated from price action)
# ============================================================================

def calculate_mvrv_proxy(df: pd.DataFrame) -> Dict[str, Any]:
    """
    MVRV Z-Score Proxy
    Uses relationship between current price and historical cost basis approximation
    Real MVRV requires on-chain data; this is an approximation using realized price proxy
    """
    close = df['Close']
    
    # Realized price proxy: Volume-weighted average price over long period
    # This approximates the average acquisition cost
    if 'Volume' in df.columns:
        volume = df['Volume']
        vwap_365 = (close * volume).rolling(365).sum() / volume.rolling(365).sum()
    else:
        # Fallback: use 200-day SMA as realized price proxy
        vwap_365 = close.rolling(200).mean()
    
    # MVRV = Market Price / Realized Price
    mvrv = close / vwap_365
    
    # Z-Score calculation
    mvrv_mean = mvrv.rolling(365).mean()
    mvrv_std = mvrv.rolling(365).std()
    z_score = (mvrv - mvrv_mean) / mvrv_std
    
    current_mvrv = mvrv.iloc[-1]
    current_z = z_score.iloc[-1]
    
    # Historical thresholds
    if current_z > 7:
        zone = "Extreme Top"
        signal = "SELL"
    elif current_z > 4:
        zone = "Overvalued"
        signal = "REDUCE"
    elif current_z > 0:
        zone = "Fair/Elevated"
        signal = "HOLD"
    elif current_z > -0.5:
        zone = "Undervalued"
        signal = "ACCUMULATE"
    else:
        zone = "Deep Value"
        signal = "BUY"
    
    return {
        'mvrv': mvrv,
        'z_score': z_score,
        'realized_price_proxy': vwap_365,
        'current_mvrv': current_mvrv,
        'current_z': current_z,
        'zone': zone,
        'signal': signal,
    }


def calculate_nupl_proxy(df: pd.DataFrame) -> Dict[str, Any]:
    """
    NUPL (Net Unrealized Profit/Loss) Proxy
    NUPL = (Market Cap - Realized Cap) / Market Cap
    Approximated using price vs long-term moving averages
    """
    close = df['Close']
    
    # Realized price proxy (200DMA as cost basis approximation)
    realized_proxy = close.rolling(200).mean()
    
    # NUPL approximation: (Price - Realized) / Price
    nupl = (close - realized_proxy) / close
    
    current_nupl = nupl.iloc[-1]
    
    # NUPL zones (based on Glassnode methodology)
    if current_nupl < 0:
        zone = "Capitulation"
        color = "#ff0000"
    elif current_nupl < 0.25:
        zone = "Hope/Fear"
        color = "#ff8800"
    elif current_nupl < 0.5:
        zone = "Optimism"
        color = "#ffff00"
    elif current_nupl < 0.75:
        zone = "Belief"
        color = "#88ff00"
    else:
        zone = "Euphoria"
        color = "#00ff00"
    
    return {
        'nupl': nupl,
        'current_nupl': current_nupl,
        'zone': zone,
        'color': color,
    }


def calculate_puell_multiple_proxy(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Puell Multiple Proxy
    Daily issuance USD value / 365-day MA of daily issuance
    Uses price as proxy for miner revenue
    """
    close = df['Close']
    
    # Approximate daily issuance value using price
    # Real Puell uses actual block rewards; this uses daily price change magnitude
    daily_value = close  # Simplified: price as revenue proxy
    
    ma_365 = daily_value.rolling(365).mean()
    puell = daily_value / ma_365
    
    current_puell = puell.iloc[-1]
    
    # Historical thresholds
    if current_puell < 0.5:
        zone = "Undervalued"
        signal = "BUY"
    elif current_puell < 1:
        zone = "Fair"
        signal = "HOLD"
    elif current_puell < 2:
        zone = "Elevated"
        signal = "CAUTION"
    else:
        zone = "Overheated"
        signal = "SELL"
    
    return {
        'puell': puell,
        'current_puell': current_puell,
        'zone': zone,
        'signal': signal,
    }


def calculate_stock_to_flow(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Stock-to-Flow Model
    S2F = Stock / Flow (annual production)
    """
    close = df['Close']
    
    # Bitcoin halving schedule
    # Approximate current S2F based on halving dates
    halvings = [
        (datetime(2012, 11, 28), 50),
        (datetime(2016, 7, 9), 25),
        (datetime(2020, 5, 11), 12.5),
        (datetime(2024, 4, 20), 6.25),
    ]
    
    current_date = datetime.now()
    
    # Find current block reward
    block_reward = 6.25  # Post-2024 halving
    for date, reward in halvings:
        if current_date >= date:
            block_reward = reward
    
    # Blocks per year ≈ 52,560 (10 min blocks)
    annual_production = block_reward * 6 * 24 * 365
    
    # Current supply ≈ 19.8M
    current_supply = 19_800_000
    
    s2f = current_supply / annual_production
    
    # S2F model price (simplified)
    # Based on PlanB model: Price = 0.4 * S2F^3
    model_price = 0.4 * (s2f ** 3)
    
    current_price = close.iloc[-1]
    deviation = (current_price - model_price) / model_price * 100
    
    return {
        's2f': s2f,
        'model_price': model_price,
        'current_price': current_price,
        'deviation': deviation,
        'block_reward': block_reward,
    }


def calculate_reserve_risk(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Reserve Risk Proxy
    Confidence / Price (approximated)
    Low Reserve Risk = high confidence, low price = good buy opportunity
    """
    close = df['Close']
    
    # Confidence proxy: inverse of recent volatility * time held
    volatility = close.pct_change().rolling(30).std()
    
    # Longer holding = higher confidence (use MA as proxy)
    holding_proxy = close.rolling(200).mean() / close.rolling(50).mean()
    
    # Reserve Risk proxy
    reserve_risk = (close / close.rolling(200).mean()) * volatility
    
    # Normalize
    rr_normalized = (reserve_risk - reserve_risk.rolling(365).min()) / \
                   (reserve_risk.rolling(365).max() - reserve_risk.rolling(365).min())
    
    current_rr = rr_normalized.iloc[-1]
    
    if current_rr < 0.2:
        zone = "Low Risk (Buy Zone)"
        color = "green"
    elif current_rr < 0.5:
        zone = "Moderate"
        color = "yellow"
    elif current_rr < 0.8:
        zone = "Elevated"
        color = "orange"
    else:
        zone = "High Risk (Sell Zone)"
        color = "red"
    
    return {
        'reserve_risk': rr_normalized,
        'current_rr': current_rr,
        'zone': zone,
        'color': color,
    }


def calculate_sopr_proxy(df: pd.DataFrame) -> Dict[str, Any]:
    """
    SOPR (Spent Output Profit Ratio) Proxy
    Uses short-term price relative to recent acquisition prices
    """
    close = df['Close']
    
    # SOPR proxy: current price / 7-day MA (short-term cost basis)
    short_term_cost = close.rolling(7).mean()
    sopr = close / short_term_cost
    
    # Smoothed version
    sopr_smooth = sopr.rolling(7).mean()
    
    current_sopr = sopr_smooth.iloc[-1]
    
    if current_sopr > 1.05:
        zone = "Profit Taking"
        signal = "Sellers in profit"
    elif current_sopr > 1:
        zone = "Slight Profit"
        signal = "Neutral"
    elif current_sopr > 0.97:
        zone = "Break Even"
        signal = "Accumulation"
    else:
        zone = "Capitulation"
        signal = "Buy Signal"
    
    return {
        'sopr': sopr_smooth,
        'current_sopr': current_sopr,
        'zone': zone,
        'signal': signal,
    }


def calculate_rhodl_proxy(df: pd.DataFrame) -> Dict[str, Any]:
    """
    RHODL Ratio Proxy
    Realized HODL Ratio - compares 1-week to 1-2 year holders
    """
    close = df['Close']
    
    # Proxy using short vs long term momentum
    short_term = close.rolling(7).mean()
    long_term = close.rolling(365).mean()
    
    rhodl = short_term / long_term
    
    # Normalize
    rhodl_norm = (rhodl - rhodl.rolling(200).min()) / \
                 (rhodl.rolling(200).max() - rhodl.rolling(200).min())
    
    current_rhodl = rhodl_norm.iloc[-1]
    
    if current_rhodl > 0.9:
        zone = "Top Signal"
        color = "red"
    elif current_rhodl > 0.7:
        zone = "Elevated"
        color = "orange"
    elif current_rhodl > 0.3:
        zone = "Neutral"
        color = "yellow"
    else:
        zone = "Accumulation"
        color = "green"
    
    return {
        'rhodl': rhodl_norm,
        'current_rhodl': current_rhodl,
        'zone': zone,
        'color': color,
    }


# ============================================================================
# VOLATILITY & MOMENTUM
# ============================================================================

def calculate_volatility_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    """Various volatility metrics."""
    close = df['Close']
    returns = close.pct_change()
    
    # 30-day realized volatility (annualized)
    vol_30d = returns.rolling(30).std() * np.sqrt(365) * 100
    
    # Volatility percentile
    vol_percentile = vol_30d.rank(pct=True).iloc[-1] * 100
    
    # Bollinger Band Width
    ma_20 = close.rolling(20).mean()
    std_20 = close.rolling(20).std()
    bb_width = (4 * std_20 / ma_20) * 100
    
    return {
        'vol_30d': vol_30d,
        'current_vol': vol_30d.iloc[-1],
        'vol_percentile': vol_percentile,
        'bb_width': bb_width,
        'current_bb_width': bb_width.iloc[-1],
    }


def calculate_momentum_oscillator(df: pd.DataFrame) -> Dict[str, Any]:
    """Custom momentum oscillator combining multiple factors."""
    close = df['Close']
    
    # RSI
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    # Price vs MAs
    ma_50 = close.rolling(50).mean()
    ma_200 = close.rolling(200).mean()
    ma_score = ((close / ma_50 - 1) + (close / ma_200 - 1)) / 2 * 100
    
    # Combined momentum
    momentum = (rsi - 50) / 50 * 50 + ma_score
    
    # Normalize to 0-100
    momentum_norm = 50 + momentum.clip(-50, 50)
    
    current_momentum = momentum_norm.iloc[-1]
    current_rsi = rsi.iloc[-1]
    
    if current_momentum > 70:
        zone = "Overbought"
    elif current_momentum > 55:
        zone = "Bullish"
    elif current_momentum > 45:
        zone = "Neutral"
    elif current_momentum > 30:
        zone = "Bearish"
    else:
        zone = "Oversold"
    
    return {
        'momentum': momentum_norm,
        'rsi': rsi,
        'current_momentum': current_momentum,
        'current_rsi': current_rsi,
        'zone': zone,
    }


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def get_all_metrics() -> Dict[str, Any]:
    """Calculate all metrics and return as dictionary."""
    
    # Fetch data
    df = get_btc_price_data(years=5)
    fear_greed = get_fear_greed_index()
    
    # Calculate all metrics
    metrics = {
        'price_data': df,
        'fear_greed': fear_greed,
        'pi_cycle': calculate_pi_cycle_top(df),
        'ma_200w': calculate_200wma_multiple(df),
        'golden_ratio': calculate_golden_ratio_multiplier(df),
        'rainbow': calculate_rainbow_bands(df),
        'mvrv': calculate_mvrv_proxy(df),
        'nupl': calculate_nupl_proxy(df),
        'puell': calculate_puell_multiple_proxy(df),
        'stock_to_flow': calculate_stock_to_flow(df),
        'reserve_risk': calculate_reserve_risk(df),
        'sopr': calculate_sopr_proxy(df),
        'rhodl': calculate_rhodl_proxy(df),
        'volatility': calculate_volatility_metrics(df),
        'momentum': calculate_momentum_oscillator(df),
    }
    
    return metrics


if __name__ == "__main__":
    metrics = get_all_metrics()
    print("Metrics loaded successfully!")
    print(f"Current Price: ${metrics['price_data']['Close'].iloc[-1]:,.2f}")
    print(f"Fear & Greed: {metrics['fear_greed']['current_value']} ({metrics['fear_greed']['classification']})")
    print(f"MVRV Z-Score: {metrics['mvrv']['current_z']:.2f} ({metrics['mvrv']['zone']})")