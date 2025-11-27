"""
Bitcoin DCA Tool - AlphaNatt DCA Engine
=======================================
Accurate implementation of Equanim's 5-system valuation:
1. UniversalValuation.Flikweert - VWMA-based z-score
2. VALOREM.zscore - Multi-metric average (7 z-scores)
3. Hesselhoff.valuation - 14 different z-scores averaged
4. Staggy.valuation - Similar to VALOREM (7 z-scores)
5. UAVS2.UAVS - Weekly RSI-based complex system (9 z-scores)

Final = average of all 5 systems
"""

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from dataclasses import dataclass
from typing import Tuple, Dict, List
from datetime import datetime, timedelta
import warnings
import time

warnings.filterwarnings("ignore")


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def zscore(series: pd.Series, length: int) -> pd.Series:
    """Standard z-score calculation."""
    mean = series.rolling(length).mean()
    std = series.rolling(length).std()
    return (series - mean) / std

def ema(series: pd.Series, length: int) -> pd.Series:
    """Exponential moving average."""
    return series.ewm(span=length, adjust=False).mean()

def sma(series: pd.Series, length: int) -> pd.Series:
    """Simple moving average."""
    return series.rolling(length).mean()

def rma(series: pd.Series, length: int) -> pd.Series:
    """Running moving average (Wilder's smoothing)."""
    return series.ewm(alpha=1/length, adjust=False).mean()

def tema(series: pd.Series, length: int) -> pd.Series:
    """Triple exponential moving average."""
    ema1 = ema(series, length)
    ema2 = ema(ema1, length)
    ema3 = ema(ema2, length)
    return 3 * (ema1 - ema2) + ema3

def vwma(close: pd.Series, volume: pd.Series, length: int) -> pd.Series:
    """Volume weighted moving average."""
    return (close * volume).rolling(length).sum() / volume.rolling(length).sum()

def rsi(close: pd.Series, length: int = 14) -> pd.Series:
    """Relative Strength Index."""
    delta = close.diff()
    gain = delta.where(delta > 0, 0)
    loss = (-delta).where(delta < 0, 0)
    avg_gain = rma(gain, length)
    avg_loss = rma(loss, length)
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def roc(close: pd.Series, length: int) -> pd.Series:
    """Rate of Change."""
    return ((close - close.shift(length)) / close.shift(length)) * 100

def stdev(series: pd.Series, length: int) -> pd.Series:
    """Standard deviation."""
    return series.rolling(length).std()

def atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int) -> pd.Series:
    """Average True Range."""
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return rma(tr, length)

def highest(series: pd.Series, length: int) -> pd.Series:
    """Highest value over length."""
    return series.rolling(length).max()

def lowest(series: pd.Series, length: int) -> pd.Series:
    """Lowest value over length."""
    return series.rolling(length).min()

def percentile_nearest_rank(series: pd.Series, length: int, percentile: float) -> pd.Series:
    """Percentile using nearest rank method."""
    return series.rolling(length).quantile(percentile / 100)


# =============================================================================
# RISK RATIOS (Sharpe, Sortino, Omega)
# =============================================================================

def calc_risk_ratios(close: pd.Series, length: int) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Sharpe, Sortino, and Omega ratios.
    Returns (sharpe, sortino, omega)
    """
    returns = close.pct_change()
    
    sharpe_list = []
    sortino_list = []
    omega_list = []
    
    for i in range(len(close)):
        if i < length:
            sharpe_list.append(np.nan)
            sortino_list.append(np.nan)
            omega_list.append(np.nan)
            continue
        
        window_returns = returns.iloc[i-length+1:i+1].dropna()
        
        if len(window_returns) < 10:
            sharpe_list.append(np.nan)
            sortino_list.append(np.nan)
            omega_list.append(np.nan)
            continue
        
        pos_returns = window_returns[window_returns > 0]
        neg_returns = window_returns[window_returns < 0]
        
        avg_ret = window_returns.mean()
        all_std = window_returns.std()
        neg_std = neg_returns.std() if len(neg_returns) > 1 else np.nan
        
        # Sharpe
        sharpe = (avg_ret / all_std * np.sqrt(length)) if all_std > 0 else 0
        
        # Sortino
        sortino = (avg_ret / neg_std * np.sqrt(length)) if (neg_std and neg_std > 0) else 0
        
        # Omega
        pos_sum = pos_returns.sum() if len(pos_returns) > 0 else 0
        neg_sum = abs(neg_returns.sum()) if len(neg_returns) > 0 else 0.0001
        omega = pos_sum / neg_sum if neg_sum != 0 else 0
        
        sharpe_list.append(round(sharpe, 2))
        sortino_list.append(round(sortino, 2))
        omega_list.append(round(omega, 2))
    
    return (pd.Series(sharpe_list, index=close.index),
            pd.Series(sortino_list, index=close.index),
            pd.Series(omega_list, index=close.index))


# =============================================================================
# SYSTEM 1: UniversalValuation.Flikweert
# =============================================================================

def universal_valuation_flikweert(close: pd.Series, volume: pd.Series) -> pd.Series:
    """
    UniversalValuation.Flikweert() * -1
    
    VWMA-based z-score with volume-weighted standard deviation.
    
    NOTE: Flikweert internally inverts (*-1), then Equanim inverts again (*-1),
    so net effect is NO inversion. Higher price = higher (more overvalued) value.
    """
    length = 50
    lensmooth = 20
    
    # Price MA: EMA of VWMA
    price_vwma = vwma(close, volume, length)
    price_ma = ema(price_vwma, lensmooth)
    
    # Volume-weighted standard deviation
    deviation_sq = volume * (close - price_ma) ** 2
    functi1 = sma(deviation_sq, length)
    functi2 = sma(volume, length)
    functi3 = functi1 / functi2
    stdev_vw = np.sqrt(functi3)
    
    # Z-score (NOT inverted - double inversion in Pine cancels out)
    value = (close - price_ma) / stdev_vw
    
    return value.fillna(0)


# =============================================================================
# SYSTEM 2: VALOREM.zscore
# =============================================================================

def valorem_zscore(close: pd.Series) -> pd.Series:
    """
    VALOREM.zscore()
    
    Average of 7 z-scores:
    - Price (len 150)
    - RSI (RSI 70, len 150)
    - ROC (ROC 30, len 130)
    - BB% (BB 120, len 150)
    - Sharpe, Sortino, Omega (RAPR 180, z-score 140)
    """
    # Risk ratios
    sharpe, sortino, omega = calc_risk_ratios(close, 180)
    
    # RSI
    rsi_val = rsi(close, 70)
    
    # Bollinger Band %
    basis = sma(close, 120)
    dev = 2 * stdev(close, 120)
    upperbb = basis + dev
    lowerbb = basis - dev
    bbr = (close - lowerbb) / (upperbb - lowerbb)
    
    # ROC
    roc_val = roc(close, 30)
    
    # Z-scores
    z_price = zscore(close, 150)
    z_rsi = zscore(rsi_val, 150)
    z_roc = zscore(roc_val, 130)
    z_bbr = zscore(bbr, 150)
    z_sharpe = zscore(sharpe, 140)
    z_sortino = zscore(sortino, 140)
    z_omega = zscore(omega, 140)
    
    # Average
    result = (z_price + z_rsi + z_roc + z_bbr + z_sharpe + z_sortino + z_omega) / 7
    
    return result.fillna(0)


# =============================================================================
# SYSTEM 3: Hesselhoff.valuation
# =============================================================================

def hesselhoff_valuation(df: pd.DataFrame) -> pd.Series:
    """
    Hesselhoff.valuation()
    
    Average of 14 z-scores covering various technical indicators.
    """
    close = df['Close']
    high = df['High']
    low = df['Low']
    volume = df['Volume']
    open_price = df['Open']
    
    # 1. TEMA Z-Score (TEMA 30, z-score 120)
    tema_val = tema(close, 30)
    z1_tema = zscore(tema_val, 120)
    
    # 2. Median Percentile (len 15, z-score 120)
    median_val = percentile_nearest_rank(close, 15, 50)
    z2_median = zscore(median_val, 120)
    
    # 3. Relative Volatility Index (stdev 80, smooth 100, z-score 400)
    sample_stdev = stdev(close, 80)
    change = close.diff()
    up_vol = sample_stdev.where(change >= 0, 0)
    down_vol = sample_stdev.where(change < 0, 0)
    up_sum = ema(up_vol, 100)
    down_sum = ema(down_vol, 100)
    rvi = 100 * up_sum / (up_sum + down_sum)
    # Refined version: average of high and low RVI
    up_vol_h = sample_stdev.where(high.diff() >= 0, 0)
    down_vol_h = sample_stdev.where(high.diff() < 0, 0)
    up_sum_h = ema(up_vol_h, 100)
    down_sum_h = ema(down_vol_h, 100)
    rvi_h = 100 * up_sum_h / (up_sum_h + down_sum_h)
    up_vol_l = sample_stdev.where(low.diff() >= 0, 0)
    down_vol_l = sample_stdev.where(low.diff() < 0, 0)
    up_sum_l = ema(up_vol_l, 100)
    down_sum_l = ema(down_vol_l, 100)
    rvi_l = 100 * up_sum_l / (up_sum_l + down_sum_l)
    rvi_refined = (rvi_h + rvi_l) / 2
    z3_rvi = zscore(rvi_refined, 400)
    
    # 4. Hampel Filter Distance (len 60, scaling 18, z-score 250)
    length_h = 60
    median_h = percentile_nearest_rank(close, length_h, 50)
    mad = percentile_nearest_rank(abs(close - median_h), length_h, 50)
    hf = close.where(abs(close - median_h) <= 18 * mad, median_h)
    alpha = 2 / (length_h + 1)
    ema_hf = hf.ewm(alpha=alpha, adjust=False).mean()
    diff_hampel = close - ema_hf
    z4_hampel = zscore(diff_hampel, 250)
    
    # 5. Disparity Index (len 100, z-score 300)
    tema_src = tema(close, 30)
    sma_tema = sma(tema_src, 100)
    di = 100 * (tema_src - sma_tema) / sma_tema
    z5_disparity = zscore(di, 300)
    
    # 6. Price Z-Score (len 130)
    z6_price = zscore(close, 130)
    
    # 7. Repulse (len 15, z-score 500)
    length3 = 15
    low_min = lowest(low, length3)
    high_max = highest(high, length3)
    open_shift = open_price.shift(length3 - 1)
    bull_power = 100 * (3 * close - 2 * low_min - open_shift) / close
    bear_power = 100 * (open_shift + 2 * high_max - 3 * close) / close
    repulse = ema(bull_power, 5 * length3) - ema(bear_power, 5 * length3)
    z7_repulse = zscore(repulse, 500)
    
    # 8. Intra Day Momentum (len 40, z-score 300)
    length4 = 40
    gain = (close - open_price).where(close > open_price, 0)
    loss = (open_price - close).where(close <= open_price, 0)
    gain_sum = gain.rolling(length4).sum()
    loss_sum = loss.rolling(length4).sum()
    imi = 100 * gain_sum / (gain_sum + loss_sum)
    z8_intramom = zscore(imi, 300)
    
    # 9. PGO ATR (len 130, z-score 150)
    length5 = 130
    atr_val = atr(high, low, close, length5)
    pgo = (close - sma(close, length5)) / atr_val
    z9_pgo = zscore(pgo, 150)
    
    # 10. Chande Momentum (len 25, z-score 400)
    length6 = 25
    mom = close.diff()
    up_sum_cmo = mom.where(mom > 0, 0).rolling(length6).sum()
    down_sum_cmo = (-mom).where(mom < 0, 0).rolling(length6).sum()
    cmo = 100 * (up_sum_cmo - down_sum_cmo) / (up_sum_cmo + down_sum_cmo)
    z10_cmo = zscore(cmo, 400)
    
    # 11-13. Sharpe, Sortino, Omega (len 120, z-score 500)
    sharpe, sortino, omega = calc_risk_ratios(close, 120)
    z11_sharpe = zscore(sharpe, 500)
    z12_sortino = zscore(sortino, 500)
    z13_omega = zscore(omega, 500)
    
    # 14. ZVWAP (len 150)
    length_vwap = 150
    mean_vwap = (volume * close).rolling(length_vwap).sum() / volume.rolling(length_vwap).sum()
    vwap_sd = np.sqrt(sma((close - mean_vwap) ** 2, length_vwap))
    z14_vwap = (close - mean_vwap) / vwap_sd
    
    # Average all 14
    result = (z1_tema + z2_median + z3_rvi + z4_hampel + z5_disparity + 
              z6_price + z7_repulse + z8_intramom + z9_pgo + z10_cmo +
              z11_sharpe + z12_sortino + z13_omega + z14_vwap) / 14
    
    return result.fillna(0)


# =============================================================================
# SYSTEM 4: Staggy.valuation
# =============================================================================

def staggy_valuation(close: pd.Series) -> pd.Series:
    """
    Staggy.valuation()
    
    Same as VALOREM - average of 7 z-scores.
    """
    return valorem_zscore(close)


# =============================================================================
# SYSTEM 5: UAVS2.UAVS
# =============================================================================

def uavs2_uavs(df: pd.DataFrame) -> pd.Series:
    """
    UAVS2.UAVS(rsi)
    
    Complex system with 9 z-scores based on weekly RSI and multiple indicators.
    """
    close = df['Close']
    high = df['High']
    low = df['Low']
    
    # Weekly RSI simulation (using 7-day close average, RSI 14, EMA 14)
    weekly_close = close.rolling(7).mean()
    rsi_weekly = rsi(weekly_close, 14)
    rsi_htf = ema(rsi_weekly, 14)
    
    # 1-3. RAPR with robustness levels
    len_base = 200
    robust = 10
    med = 5
    
    all_sharpe = []
    all_sortino = []
    all_omega = []
    
    for offset in [-3, -2, -1, 0, 1, 2, 3]:
        length = len_base + (robust * offset)
        if length < 20:
            length = 20
        s, so, o = calc_risk_ratios(close, length)
        all_sharpe.append(s.rolling(med).median())
        all_sortino.append(so.rolling(med).median())
        all_omega.append(o.rolling(med).median())
    
    sharpe_avg = sum(all_sharpe) / 7
    sortino_avg = sum(all_sortino) / 7
    omega_avg = sum(all_omega) / 7
    
    # Z-scores for RAPR
    lb_cap = 70
    z1_sharpe = zscore(sharpe_avg, min(500, lb_cap))
    z2_sortino = zscore(sortino_avg, min(500, lb_cap))
    z3_omega = zscore(omega_avg, min(500, lb_cap))
    
    # 4. Weekly RSI z-score
    z4_rsi = zscore(rsi_htf, 70)
    
    # 5. Chande Momentum (len 250)
    length_cmo = 250
    mom = close.diff()
    up_sum = mom.where(mom > 0, 0).rolling(length_cmo).sum()
    down_sum = (-mom).where(mom < 0, 0).rolling(length_cmo).sum()
    cmo = 100 * (up_sum - down_sum) / (up_sum + down_sum)
    z5_cmo = zscore(cmo, 70)
    
    # 6. TSI (long 150, short 14)
    pc = close.diff()
    double_smooth_pc = ema(ema(pc, 150), 14)
    double_smooth_abs_pc = ema(ema(abs(pc), 150), 14)
    tsi_val = 100 * (double_smooth_pc / double_smooth_abs_pc)
    z6_tsi = zscore(tsi_val, 70)
    
    # 7. Double Smoothed RSI (a16, y32, z160)
    a_len, y_len, z_len = 16, 32, 160
    hc = highest(close, a_len)
    lc = lowest(close, a_len)
    top = ema(ema(close - lc, y_len), z_len)
    bot = ema(ema(hc - close, y_len), z_len)
    rs_ds = top / bot.replace(0, np.nan)
    rsi_ds = 100 - 100 / (1 + rs_ds)
    rsi_ds = rsi_ds.where(bot != 0, 100)
    rsi_ds = rsi_ds.where(top != 0, rsi_ds)
    rsi_ema_ds = ema(rsi_ds, z_len)
    z7_ds_rsi = zscore(rsi_ema_ds, 70)
    
    # 8. RSI & SMA Delta (len 110, sig 30)
    lenq = 110
    sig = 30
    rsi_q = rsi(close, lenq)
    sr_q = rsi_q - sma(rsi_q, sig)
    z8_rsi_delta = zscore(sr_q, 70)
    
    # 9. Volatility-Based Mean Reversion Bands
    length_v = 20
    multiplier = 5
    atr_val = atr(high, low, close, length_v)
    mean_v = sma(close, length_v)
    upper_band = mean_v + (atr_val * multiplier)
    lower_band = mean_v - (atr_val * multiplier)
    mean_vb = (upper_band + lower_band) / 2
    stdev_vb = (mean_vb - lower_band) / 2.5
    z9_vb = (close - mean_vb) / stdev_vb
    
    # Average of 9 z-scores
    result = (z1_sharpe + z2_sortino + z3_omega + z4_rsi + z5_cmo +
              z6_tsi + z7_ds_rsi + z8_rsi_delta + z9_vb) / 9
    
    return result.fillna(0)


# =============================================================================
# COMBINED EQUANIM VALUATION
# =============================================================================

class EquanimValuation:
    """
    Final Equanim valuation: average of 5 systems.
    AVG = math.avg(Flikweert, VALOREM, Hesselhoff, Staggy, UAVS2)
    """
    
    def calculate(self, df: pd.DataFrame) -> Tuple[pd.Series, Dict[str, pd.Series]]:
        """Calculate composite valuation and individual systems."""
        close = df['Close']
        volume = df['Volume']
        
        # Calculate all 5 systems
        sys1 = universal_valuation_flikweert(close, volume)
        sys2 = valorem_zscore(close)
        sys3 = hesselhoff_valuation(df)
        sys4 = staggy_valuation(close)
        sys5 = uavs2_uavs(df)
        
        systems = {
            'Flikweert': sys1,
            'VALOREM': sys2,
            'Hesselhoff': sys3,
            'Staggy': sys4,
            'UAVS2': sys5,
        }
        
        # Final average (like Pine: math.avg())
        composite = (sys1 + sys2 + sys3 + sys4 + sys5) / 5
        
        return composite.fillna(0), systems
    
    @staticmethod
    def get_label(zscore_val: float) -> Tuple[str, str]:
        """Get valuation label and color based on Z-score (Equanim thresholds)."""
        if zscore_val <= -2:
            return "Strongly Undervalued", "#00ff88"
        elif zscore_val <= -1.5:
            return "Moderately Undervalued", "#22d3ee"
        elif zscore_val <= -0.5:
            return "Slightly Undervalued", "#60a5fa"
        elif zscore_val < 0.5:
            return "Fair Value", "#94a3b8"
        elif zscore_val < 1.5:
            return "Slightly Overvalued", "#fbbf24"
        elif zscore_val < 2.0:
            return "Moderately Overvalued", "#f97316"
        else:
            return "Strongly Overvalued", "#ef4444"


# =============================================================================
# DCA SIGNAL
# =============================================================================

@dataclass
class DCASignal:
    signal_type: str  # 'BUY', 'SELL', 'NONE'
    signal_status: str  # 'START', 'CONTINUE', 'NONE'
    zscore: float
    label: str
    color: str
    dca_days: int
    daily_pct: float
    days_elapsed: int
    pct_allocated: float
    remaining_days: int
    late_start_days: int
    late_start_pct: float
    confidence: float
    similar_count: int
    expected_return: float


# =============================================================================
# ML DCA OPTIMIZER
# =============================================================================

class DCAOptimizer:
    """KNN-based DCA period optimization."""
    
    def __init__(self, n_neighbors: int = 10):
        self.n_neighbors = n_neighbors
        self.knn = None
        self.scaler = StandardScaler()
        self.history = None
    
    def fit(self, df: pd.DataFrame, zscore_series: pd.Series):
        """Train on historical data."""
        close = df['Close']
        features = []
        outcomes = []
        
        for i in range(300, len(df) - 100):
            z = zscore_series.iloc[i]
            if z > -1.0:  # Only train on undervalued periods
                continue
            
            feat = [
                z,
                zscore_series.iloc[i] - zscore_series.iloc[i-5],
                zscore_series.iloc[i] - zscore_series.iloc[i-20],
                close.pct_change(20).iloc[i],
                close.pct_change().rolling(20).std().iloc[i] * np.sqrt(365),
            ]
            
            if any(np.isnan(feat)):
                continue
            
            best_period = 30
            best_return = -999
            
            for period in [14, 21, 30, 45, 60]:
                if i + period + 60 >= len(df):
                    continue
                dca_prices = close.iloc[i:i+period]
                avg_price = dca_prices.mean()
                exit_price = close.iloc[i + period + 60]
                ret = (exit_price - avg_price) / avg_price
                if ret > best_return:
                    best_return = ret
                    best_period = period
            
            features.append(feat)
            outcomes.append({'period': best_period, 'return': best_return})
        
        if len(features) < self.n_neighbors:
            return self
        
        self.history = pd.DataFrame(outcomes)
        self.history['features'] = features
        
        X = np.array(features)
        self.scaler.fit(X)
        X_scaled = self.scaler.transform(X)
        
        self.knn = NearestNeighbors(n_neighbors=self.n_neighbors)
        self.knn.fit(X_scaled)
        
        return self
    
    def predict(self, features: List[float]) -> Tuple[int, float, int, float]:
        """Predict optimal DCA period."""
        if self.knn is None or any(np.isnan(features)):
            return 30, 0.5, 0, 0.0
        
        X = np.array([features])
        X_scaled = self.scaler.transform(X)
        distances, indices = self.knn.kneighbors(X_scaled)
        weights = 1 / (distances[0] + 1e-6)
        weights /= weights.sum()
        similar = self.history.iloc[indices[0]]
        weighted_period = sum(similar['period'].values * weights)
        avg_return = sum(similar['return'].values * weights)
        period_std = similar['period'].std()
        confidence = max(0.3, min(0.9, 1 - period_std / 30))
        return int(round(weighted_period)), confidence, len(similar), avg_return


# =============================================================================
# ADAPTIVE DCA MANAGER (with persistent state and historical initialization)
# =============================================================================

import json
import os

class AdaptiveDCAManager:
    """
    Adaptive DCA Manager that:
    1. Persists state between sessions (JSON file)
    2. On fresh start, looks back through history to find when signal started
    3. Recalculates optimal period daily based on current conditions
    4. Tracks cumulative allocation accurately
    5. Ends when: 100% allocated OR z-score exits threshold zone
    
    State file stores:
    - signal_type: 'BUY' | 'SELL' | None
    - start_date: ISO date string
    - cumulative_pct: float (0-100)
    - last_update_date: ISO date string
    - history: list of daily allocations
    """
    
    STATE_FILE = os.path.expanduser('~/.alphanatt_dca_state.json')
    BUY_THRESHOLD = -1.5
    SELL_THRESHOLD = 1.5
    
    def __init__(self):
        self.state = self._load_state()
    
    def _load_state(self) -> dict:
        """Load persisted state from JSON file."""
        default_state = {
            'signal_type': None,
            'start_date': None,
            'cumulative_pct': 0.0,
            'last_update_date': None,
            'history': [],
        }
        
        try:
            if os.path.exists(self.STATE_FILE):
                with open(self.STATE_FILE, 'r') as f:
                    state = json.load(f)
                    for key in default_state:
                        if key not in state:
                            state[key] = default_state[key]
                    return state
        except (json.JSONDecodeError, IOError):
            pass
        
        return default_state
    
    def _save_state(self):
        """Persist state to JSON file."""
        try:
            with open(self.STATE_FILE, 'w') as f:
                json.dump(self.state, f, indent=2)
        except IOError as e:
            print(f"Warning: Could not save DCA state: {e}")
    
    def _reset_state(self):
        """Reset to initial state."""
        self.state = {
            'signal_type': None,
            'start_date': None,
            'cumulative_pct': 0.0,
            'last_update_date': None,
            'history': [],
        }
        self._save_state()
    
    def _find_signal_start(self, zscore_series: pd.Series, current_signal_type: str) -> Tuple[int, str]:
        """
        Look back through z-score history to find when the current signal started.
        Returns (days_in_signal, start_date_str).
        
        Uses CONFIRMED data: index -2 is the latest confirmed close.
        """
        days_in_signal = 0
        start_idx = -2  # Start from confirmed close
        
        # Walk backwards to find first day of current signal
        for i in range(2, min(len(zscore_series), 500)):
            idx = -i
            z = zscore_series.iloc[idx]
            
            if current_signal_type == 'BUY' and z <= self.BUY_THRESHOLD:
                days_in_signal += 1
                start_idx = idx
            elif current_signal_type == 'SELL' and z >= self.SELL_THRESHOLD:
                days_in_signal += 1
                start_idx = idx
            else:
                break  # Signal started the day after this
        
        # Get the start date
        start_date = zscore_series.index[start_idx].strftime('%Y-%m-%d')
        
        return days_in_signal, start_date
    
    def _initialize_from_history(self, zscore_series: pd.Series, current_signal_type: str,
                                  optimal_period: int, current_date: str) -> None:
        """
        Initialize state from historical data when starting fresh.
        Calculates retroactive allocation based on days elapsed.
        """
        days_in_signal, start_date = self._find_signal_start(zscore_series, current_signal_type)
        
        if days_in_signal == 0:
            days_in_signal = 1  # At minimum, today is day 1
            start_date = current_date
        
        # Estimate cumulative allocation based on days elapsed
        # Use current optimal_period as estimate for historical rate
        estimated_daily_rate = 100.0 / max(1, optimal_period)
        cumulative_pct = min(100.0, days_in_signal * estimated_daily_rate)
        
        # Build estimated history
        history = []
        for day in range(days_in_signal):
            history.append({
                'date': f'historical_day_{day+1}',  # Placeholder
                'pct': estimated_daily_rate,
                'z_score': None,  # Unknown for historical
                'cumulative': min(100.0, (day + 1) * estimated_daily_rate)
            })
        
        self.state = {
            'signal_type': current_signal_type,
            'start_date': start_date,
            'cumulative_pct': cumulative_pct,
            'last_update_date': current_date,  # Mark as updated to prevent double-counting
            'history': history,
        }
        self._save_state()
    
    def analyze_signal(self, zscore_series: pd.Series, optimal_remaining_period: int, 
                       confidence: float, similar_count: int, 
                       expected_return: float) -> 'DCASignal':
        """
        Analyze current conditions and return adaptive DCA signal.
        
        Args:
            zscore_series: Full z-score series (uses iloc[-2] for confirmed close)
            optimal_remaining_period: ML-predicted optimal period FROM HERE
            confidence: ML confidence
            similar_count: Number of similar historical periods found
            expected_return: Expected return from similar periods
        
        Returns:
            DCASignal with adaptive allocation info
        """
        # Use CONFIRMED data (yesterday's close)
        current_z = zscore_series.iloc[-2]
        current_date = zscore_series.index[-2].strftime('%Y-%m-%d')
        
        label, color = EquanimValuation.get_label(current_z)
        
        # Determine current signal type based on z-score
        if current_z <= self.BUY_THRESHOLD:
            current_signal_type = 'BUY'
        elif current_z >= self.SELL_THRESHOLD:
            current_signal_type = 'SELL'
        else:
            current_signal_type = None
        
        # CASE 1: Z-score exited threshold zone -> END DCA
        if current_signal_type is None:
            was_active = self.state['signal_type'] is not None
            final_allocation = self.state['cumulative_pct']
            self._reset_state()
            
            return DCASignal(
                signal_type='NONE',
                signal_status='COMPLETE' if was_active else 'NONE',
                zscore=current_z,
                label=label,
                color=color,
                dca_days=0,
                daily_pct=0,
                days_elapsed=0,
                pct_allocated=final_allocation if was_active else 0,
                remaining_days=0,
                late_start_days=optimal_remaining_period,
                late_start_pct=100/optimal_remaining_period if optimal_remaining_period > 0 else 0,
                confidence=confidence,
                similar_count=similar_count,
                expected_return=expected_return
            )
        
        # CASE 2: Signal type changed (BUY -> SELL or vice versa) -> RESET & REINIT
        if self.state['signal_type'] is not None and self.state['signal_type'] != current_signal_type:
            self._reset_state()
        
        # CASE 3: Fresh state OR stale state - need to initialize from history
        # Check if state seems stale/incorrect by comparing to actual history
        needs_init = False
        if self.state['signal_type'] is None:
            needs_init = True
        elif self.state['signal_type'] == current_signal_type:
            # Validate: check if historical days match what we have in state
            actual_days, actual_start = self._find_signal_start(zscore_series, current_signal_type)
            state_days = len(self.state['history'])
            # If we're off by more than 2 days, reinitialize
            if abs(actual_days - state_days) > 2:
                print(f"State stale: history shows {actual_days} days, state has {state_days}. Reinitializing.")
                needs_init = True
        
        if needs_init:
            self._initialize_from_history(zscore_series, current_signal_type, 
                                          optimal_remaining_period, current_date)
        
        # CASE 4: Already at 100% -> COMPLETE (waiting for signal to end)
        if self.state['cumulative_pct'] >= 100:
            return DCASignal(
                signal_type=current_signal_type,
                signal_status='COMPLETE',
                zscore=current_z,
                label=label,
                color=color,
                dca_days=len(self.state['history']),
                daily_pct=0,
                days_elapsed=len(self.state['history']),
                pct_allocated=100,
                remaining_days=0,
                late_start_days=0,
                late_start_pct=0,
                confidence=confidence,
                similar_count=similar_count,
                expected_return=expected_return
            )
        
        # Calculate ADAPTIVE daily rate based on remaining allocation and optimal period
        remaining_pct = 100 - self.state['cumulative_pct']
        effective_period = max(1, optimal_remaining_period)
        adaptive_daily_pct = remaining_pct / effective_period
        
        # Update allocation if this is a new day
        if self.state['last_update_date'] != current_date:
            self.state['history'].append({
                'date': current_date,
                'pct': adaptive_daily_pct,
                'z_score': current_z,
                'cumulative': min(100, self.state['cumulative_pct'] + adaptive_daily_pct)
            })
            self.state['cumulative_pct'] = min(100, self.state['cumulative_pct'] + adaptive_daily_pct)
            self.state['last_update_date'] = current_date
            self._save_state()
        
        # Calculate days elapsed
        days_elapsed = len(self.state['history'])
        
        # Determine status
        if days_elapsed == 1 and self.state['cumulative_pct'] <= adaptive_daily_pct * 1.5:
            status = 'START'
        elif self.state['cumulative_pct'] >= 100:
            status = 'COMPLETE'
        else:
            status = 'CONTINUE'
        
        # Remaining days (based on current adaptive rate)
        remaining_days = int(np.ceil(remaining_pct / adaptive_daily_pct)) if adaptive_daily_pct > 0 else 0
        
        return DCASignal(
            signal_type=current_signal_type,
            signal_status=status,
            zscore=current_z,
            label=label,
            color=color,
            dca_days=days_elapsed + remaining_days,
            daily_pct=adaptive_daily_pct,
            days_elapsed=days_elapsed,
            pct_allocated=self.state['cumulative_pct'],
            remaining_days=remaining_days,
            late_start_days=effective_period,
            late_start_pct=adaptive_daily_pct,
            confidence=confidence,
            similar_count=similar_count,
            expected_return=expected_return
        )
    
    def get_state_summary(self) -> dict:
        """Get current state for debugging/display."""
        return {
            'active': self.state['signal_type'] is not None,
            'signal_type': self.state['signal_type'],
            'start_date': self.state['start_date'],
            'cumulative_pct': self.state['cumulative_pct'],
            'days_in': len(self.state['history']),
            'history': self.state['history'][-5:] if self.state['history'] else []
        }
    
    def manual_reset(self):
        """Manually reset the DCA state (for user override)."""
        self._reset_state()


# =============================================================================
# MAIN DCA TOOL
# =============================================================================

class BitcoinDCATool:
    """AlphaNatt DCA Engine with accurate Equanim valuation and adaptive DCA."""
    
    def __init__(self):
        self.valuation = EquanimValuation()
        self.optimizer = DCAOptimizer()
        self.manager = AdaptiveDCAManager()
        self.df = None
        self.zscore = None
        self.systems = None
    
    def fit(self, df: pd.DataFrame):
        self.df = df.copy()
        self.zscore, self.systems = self.valuation.calculate(df)
        self.optimizer.fit(df, self.zscore)
        return self
    
    def get_signal(self) -> DCASignal:
        """
        Get current DCA signal using CONFIRMED data.
        Uses zscore[-2] (yesterday's confirmed close) for decision making.
        ML optimizer predicts optimal period FROM CURRENT CONDITIONS.
        """
        # Use confirmed z-score for features
        z_confirmed = self.zscore.iloc[-2]
        close = self.df['Close']
        
        features = [
            z_confirmed,
            self.zscore.iloc[-2] - self.zscore.iloc[-7],   # 5-day momentum (confirmed)
            self.zscore.iloc[-2] - self.zscore.iloc[-22],  # 20-day momentum (confirmed)
            close.iloc[-2] / close.iloc[-22] - 1,          # Price momentum (confirmed)
            close.pct_change().iloc[-22:-2].std() * np.sqrt(365),  # Volatility (confirmed)
        ]
        
        # Get optimal period FROM HERE (not total period)
        optimal_period, conf, count, expected_ret = self.optimizer.predict(features)
        
        # Pass full zscore series so manager can look back through history
        return self.manager.analyze_signal(
            zscore_series=self.zscore,
            optimal_remaining_period=optimal_period,
            confidence=conf,
            similar_count=count,
            expected_return=expected_ret
        )
    
    def get_confirmed_date(self) -> str:
        """Get the date of the confirmed close being used."""
        return self.df.index[-2].strftime('%Y-%m-%d')
    
    def get_dca_state(self) -> dict:
        """Get current DCA state for debugging."""
        return self.manager.get_state_summary()
    
    def reset_dca(self):
        """Manually reset DCA state."""
        self.manager.manual_reset()


# =============================================================================
# DATA FETCHING
# =============================================================================

def get_exchange():
    """Get working exchange via CCXT."""
    import ccxt
    for exchange_id in ['binance', 'binanceus', 'kraken', 'bybit']:
        try:
            exchange = getattr(ccxt, exchange_id)({
                'enableRateLimit': True, 'timeout': 30000,
            })
            exchange.load_markets()
            return exchange, exchange_id
        except:
            continue
    raise Exception("No working exchange")


def fetch_bitcoin_data(days: int = 1500) -> pd.DataFrame:
    """Fetch Bitcoin OHLCV data."""
    import ccxt
    exchange, exchange_id = get_exchange()
    symbols = {'binance': 'BTC/USDT', 'binanceus': 'BTC/USDT',
               'kraken': 'BTC/USD', 'bybit': 'BTC/USDT'}
    symbol = symbols.get(exchange_id, 'BTC/USDT')
    since = exchange.parse8601((datetime.utcnow() - timedelta(days=days)).isoformat() + 'Z')
    all_candles = []
    while True:
        candles = exchange.fetch_ohlcv(symbol, '1d', since=since, limit=1000)
        if not candles:
            break
        all_candles.extend(candles)
        since = candles[-1][0] + 1
        if len(candles) < 1000:
            break
        time.sleep(0.5)
    df = pd.DataFrame(all_candles, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df.index = df.index.tz_localize(None)
    return df


if __name__ == "__main__":
    print("Fetching data...")
    df = fetch_bitcoin_data(1500)
    print(f"Got {len(df)} days")
    
    print("Calculating Equanim valuation (5 systems)...")
    tool = BitcoinDCATool()
    tool.fit(df)
    
    signal = tool.get_signal()
    print(f"\nValuation: {signal.zscore:.2f} ({signal.label})")
    print(f"Signal: {signal.signal_type}")
    
    print("\nIndividual systems:")
    for name, series in tool.systems.items():
        print(f"  {name}: {series.iloc[-1]:.2f}")