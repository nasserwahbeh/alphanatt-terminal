"""
Bitcoin DCA Tool - Multi-System Valuation
==========================================
Based on VALOREM/Equanim approach: averages 5 distinct valuation systems
Uses ML (KNN) to optimize DCA periods based on historical similarity
"""

import numpy as np
import pandas as pd
import pandas_ta as ta
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from dataclasses import dataclass
from typing import Tuple, Dict, List
from datetime import datetime, timedelta
import warnings
import time

warnings.filterwarnings("ignore")


# =============================================================================
# VALUATION SYSTEMS (inspired by VALOREM multi-system approach)
# =============================================================================

class ValuationSystem1_PriceDeviation:
    """
    System 1: Price deviation from multiple EMAs
    Similar to MVRV-style valuation
    """
    def calculate(self, close: pd.Series) -> pd.Series:
        ema_21 = ta.ema(close, length=21)
        ema_55 = ta.ema(close, length=55)
        ema_100 = ta.ema(close, length=100)
        ema_200 = ta.ema(close, length=200)
        
        # Deviation from each EMA
        dev_21 = (close - ema_21) / ema_21
        dev_55 = (close - ema_55) / ema_55
        dev_100 = (close - ema_100) / ema_100
        dev_200 = (close - ema_200) / ema_200
        
        # Weighted average (longer EMAs = more weight)
        composite = (dev_21 * 1 + dev_55 * 2 + dev_100 * 3 + dev_200 * 4) / 10
        
        # Convert to Z-score
        zscore = (composite - composite.rolling(365).mean()) / composite.rolling(365).std()
        return zscore.fillna(0)


class ValuationSystem2_MomentumOscillator:
    """
    System 2: Multi-timeframe momentum oscillator
    Combines RSI, Stoch RSI, and Williams %R
    """
    def calculate(self, high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
        # RSI
        rsi = ta.rsi(close, length=14)
        rsi_norm = (rsi - 50) / 50  # Normalize to -1 to 1
        
        # Stochastic RSI
        stoch = ta.stochrsi(close, length=14)
        if stoch is not None and 'STOCHRSIk_14_14_3_3' in stoch.columns:
            stoch_k = stoch['STOCHRSIk_14_14_3_3']
            stoch_norm = (stoch_k - 50) / 50
        else:
            stoch_norm = pd.Series(0, index=close.index)
        
        # Williams %R
        willr = ta.willr(high, low, close, length=14)
        willr_norm = (willr + 50) / 50  # Williams is -100 to 0, normalize
        
        # Combine
        composite = (rsi_norm + stoch_norm + willr_norm) / 3
        
        # Z-score
        zscore = (composite - composite.rolling(252).mean()) / composite.rolling(252).std()
        return zscore.fillna(0)


class ValuationSystem3_TrendStrength:
    """
    System 3: Trend strength and exhaustion
    Uses ADX, DI+/DI-, and price position in channel
    """
    def calculate(self, high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
        # ADX
        adx_data = ta.adx(high, low, close, length=14)
        if adx_data is not None:
            adx = adx_data['ADX_14']
            dmp = adx_data['DMP_14']
            dmn = adx_data['DMN_14']
        else:
            adx = pd.Series(25, index=close.index)
            dmp = pd.Series(25, index=close.index)
            dmn = pd.Series(25, index=close.index)
        
        # Directional strength
        di_diff = (dmp - dmn) / (dmp + dmn + 1)
        
        # Donchian channel position
        highest = high.rolling(20).max()
        lowest = low.rolling(20).min()
        channel_pos = (close - lowest) / (highest - lowest + 0.0001) * 2 - 1  # -1 to 1
        
        # Combine: trend direction × strength × channel position
        composite = di_diff * (adx / 50) * channel_pos
        
        # Z-score
        zscore = (composite - composite.rolling(252).mean()) / composite.rolling(252).std()
        return zscore.fillna(0)


class ValuationSystem4_VolatilityAdjusted:
    """
    System 4: Volatility-adjusted price deviation
    Similar to Bollinger Band %B but multi-timeframe
    """
    def calculate(self, close: pd.Series) -> pd.Series:
        results = []
        
        for length in [20, 50, 100]:
            bb = ta.bbands(close, length=length, std=2)
            if bb is not None and f'BBP_{length}_2.0' in bb.columns:
                bbp = bb[f'BBP_{length}_2.0']
                # Normalize BBP: 0.5 = fair, <0 = undervalued, >1 = overvalued
                bbp_norm = (bbp - 0.5) * 2
                results.append(bbp_norm)
        
        if results:
            composite = sum(results) / len(results)
        else:
            composite = pd.Series(0, index=close.index)
        
        # Z-score
        zscore = (composite - composite.rolling(252).mean()) / composite.rolling(252).std()
        return zscore.fillna(0)


class ValuationSystem5_WeeklyRSI:
    """
    System 5: Weekly RSI-based valuation (like UAVS2)
    Smoothed weekly RSI deviation from equilibrium
    """
    def calculate(self, close: pd.Series) -> pd.Series:
        # Simulate weekly by using 7-day aggregation
        weekly_close = close.rolling(7).mean()
        
        # Calculate RSI on weekly-simulated data
        rsi_weekly = ta.rsi(weekly_close, length=14)
        
        # Smooth with EMA
        rsi_smoothed = ta.ema(rsi_weekly, length=14)
        
        # Normalize: RSI 50 = neutral
        rsi_norm = (rsi_smoothed - 50) / 25  # Roughly -2 to +2 range
        
        # Z-score for consistency
        zscore = (rsi_norm - rsi_norm.rolling(252).mean()) / rsi_norm.rolling(252).std()
        return zscore.fillna(0)


class MultiSystemValuation:
    """
    Combines all 5 valuation systems into a single composite score.
    Similar to VALOREM's AVG = math.avg(valuation, UNI_Z, Zscore_hesselhoff, Zscore_Staggy, UAVS2)
    """
    
    def __init__(self):
        self.sys1 = ValuationSystem1_PriceDeviation()
        self.sys2 = ValuationSystem2_MomentumOscillator()
        self.sys3 = ValuationSystem3_TrendStrength()
        self.sys4 = ValuationSystem4_VolatilityAdjusted()
        self.sys5 = ValuationSystem5_WeeklyRSI()
    
    def calculate(self, df: pd.DataFrame, timeframe: str = 'medium') -> Tuple[pd.Series, Dict[str, pd.Series]]:
        """
        Calculate composite valuation.
        
        Args:
            df: OHLCV DataFrame
            timeframe: 'medium' (1yr lookback) or 'long' (2yr lookback)
        
        Returns:
            (composite_zscore, dict of individual system scores)
        """
        close = df['Close']
        high = df['High']
        low = df['Low']
        
        # Calculate each system
        systems = {
            'Price Deviation': self.sys1.calculate(close),
            'Momentum': self.sys2.calculate(high, low, close),
            'Trend Strength': self.sys3.calculate(high, low, close),
            'Volatility Adj': self.sys4.calculate(close),
            'Weekly RSI': self.sys5.calculate(close),
        }
        
        # Simple average (like VALOREM)
        composite = sum(systems.values()) / len(systems)
        
        # Apply timeframe-specific smoothing
        if timeframe == 'long':
            composite = ta.ema(composite, length=10)
        else:
            composite = ta.ema(composite, length=5)
        
        return composite.fillna(0), systems
    
    @staticmethod
    def get_label(zscore: float) -> Tuple[str, str]:
        """Get valuation label and color based on Z-score (VALOREM thresholds)."""
        if zscore <= -2:
            return "Strongly Undervalued", "#00ff88"
        elif zscore <= -1.5:
            return "Moderately Undervalued", "#22d3ee"
        elif zscore <= -0.5:
            return "Slightly Undervalued", "#60a5fa"
        elif zscore < 0:
            return "Fairly Valued", "#94a3b8"
        elif zscore < 0.5:
            return "Slightly Overvalued", "#fbbf24"
        elif zscore < 1.5:
            return "Moderately Overvalued", "#f97316"
        else:
            return "Strongly Overvalued", "#ef4444"


# =============================================================================
# DCA SIGNAL DATACLASS
# =============================================================================

@dataclass
class DCASignal:
    signal_type: str  # 'BUY', 'SELL', 'NONE'
    signal_status: str  # 'START', 'CONTINUE', 'NONE'
    zscore: float
    label: str
    color: str
    
    # DCA parameters
    dca_days: int
    daily_pct: float
    days_elapsed: int
    pct_allocated: float
    remaining_days: int
    
    # For late starters
    late_start_days: int
    late_start_pct: float
    
    # ML info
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
    
    def fit(self, df: pd.DataFrame, zscore: pd.Series):
        """Train on historical data."""
        close = df['Close']
        
        # Build feature matrix for each undervalued period
        features = []
        outcomes = []
        
        for i in range(300, len(df) - 100):
            z = zscore.iloc[i]
            if z > -0.5:  # Only train on undervalued periods
                continue
            
            # Features
            feat = [
                z,
                zscore.iloc[i] - zscore.iloc[i-5],  # 5-day momentum
                zscore.iloc[i] - zscore.iloc[i-20],  # 20-day momentum
                close.pct_change(20).iloc[i],  # Price momentum
                close.pct_change().rolling(20).std().iloc[i] * np.sqrt(365),  # Volatility
            ]
            
            # Best DCA period (based on future returns)
            best_period = 30
            best_return = -999
            
            for period in [14, 21, 30, 45, 60]:
                if i + period + 60 >= len(df):
                    continue
                
                # DCA average price
                dca_prices = close.iloc[i:i+period]
                avg_price = dca_prices.mean()
                
                # Return after holding 60 days post-DCA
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
        if self.knn is None:
            return 30, 0.5, 0, 0.0
        
        X = np.array([features])
        X_scaled = self.scaler.transform(X)
        
        distances, indices = self.knn.kneighbors(X_scaled)
        
        # Weight by inverse distance
        weights = 1 / (distances[0] + 1e-6)
        weights /= weights.sum()
        
        # Get similar periods
        similar = self.history.iloc[indices[0]]
        
        # Weighted average of best periods
        weighted_period = sum(similar['period'].values * weights)
        avg_return = sum(similar['return'].values * weights)
        
        # Confidence based on consistency
        period_std = similar['period'].std()
        confidence = max(0.3, min(0.9, 1 - period_std / 30))
        
        return int(round(weighted_period)), confidence, len(similar), avg_return


# =============================================================================
# DCA MANAGER
# =============================================================================

class DCAManager:
    """Manages active DCA state."""
    
    def __init__(self):
        self.active = None
    
    def update(self, zscore: float, optimal_period: int, confidence: float, 
               similar_count: int, expected_return: float) -> DCASignal:
        """Update DCA state and return signal."""
        
        label, color = MultiSystemValuation.get_label(zscore)
        
        # Determine signal type
        if zscore <= -0.5:
            signal_type = 'BUY'
        elif zscore >= 0.5:
            signal_type = 'SELL'
        else:
            signal_type = 'NONE'
            self.active = None
            return DCASignal(
                signal_type='NONE',
                signal_status='NONE',
                zscore=zscore,
                label=label,
                color=color,
                dca_days=0,
                daily_pct=0,
                days_elapsed=0,
                pct_allocated=0,
                remaining_days=0,
                late_start_days=optimal_period,
                late_start_pct=100/optimal_period if optimal_period > 0 else 0,
                confidence=confidence,
                similar_count=similar_count,
                expected_return=expected_return
            )
        
        # Start or continue DCA
        if self.active is None:
            # New DCA
            daily_pct = 100 / optimal_period
            self.active = {
                'period': optimal_period,
                'daily_pct': daily_pct,
                'elapsed': 1,
                'allocated': daily_pct,
                'type': signal_type
            }
            status = 'START'
        else:
            # Continue DCA
            self.active['elapsed'] += 1
            self.active['allocated'] += self.active['daily_pct']
            status = 'CONTINUE'
            
            if self.active['allocated'] >= 100:
                self.active = None
                status = 'COMPLETE'
        
        remaining = max(0, self.active['period'] - self.active['elapsed']) if self.active else 0
        
        return DCASignal(
            signal_type=signal_type,
            signal_status=status,
            zscore=zscore,
            label=label,
            color=color,
            dca_days=self.active['period'] if self.active else optimal_period,
            daily_pct=self.active['daily_pct'] if self.active else 100/optimal_period,
            days_elapsed=self.active['elapsed'] if self.active else 0,
            pct_allocated=min(100, self.active['allocated'] if self.active else 0),
            remaining_days=remaining,
            late_start_days=optimal_period,
            late_start_pct=100/optimal_period if optimal_period > 0 else 0,
            confidence=confidence,
            similar_count=similar_count,
            expected_return=expected_return
        )


# =============================================================================
# MAIN DCA TOOL
# =============================================================================

class BitcoinDCATool:
    """Main DCA Tool combining valuation, ML optimizer, and DCA manager."""
    
    def __init__(self):
        self.valuation = MultiSystemValuation()
        self.optimizer = DCAOptimizer()
        self.manager_med = DCAManager()
        self.manager_long = DCAManager()
        
        self.df = None
        self.zscore_med = None
        self.zscore_long = None
        self.systems_med = None
        self.systems_long = None
    
    def fit(self, df: pd.DataFrame):
        """Fit on historical data."""
        self.df = df.copy()
        
        # Calculate valuations
        self.zscore_med, self.systems_med = self.valuation.calculate(df, 'medium')
        self.zscore_long, self.systems_long = self.valuation.calculate(df, 'long')
        
        # Fit optimizer on medium-term
        self.optimizer.fit(df, self.zscore_med)
        
        return self
    
    def get_signals(self) -> Tuple[DCASignal, DCASignal]:
        """Get current DCA signals."""
        z_med = self.zscore_med.iloc[-1]
        z_long = self.zscore_long.iloc[-1]
        
        # Features for optimizer
        close = self.df['Close']
        features = [
            z_med,
            self.zscore_med.iloc[-1] - self.zscore_med.iloc[-6],
            self.zscore_med.iloc[-1] - self.zscore_med.iloc[-21],
            close.pct_change(20).iloc[-1],
            close.pct_change().rolling(20).std().iloc[-1] * np.sqrt(365),
        ]
        
        period, conf, count, ret = self.optimizer.predict(features)
        
        signal_med = self.manager_med.update(z_med, period, conf, count, ret)
        signal_long = self.manager_long.update(z_long, period, conf, count, ret)
        
        return signal_med, signal_long


# =============================================================================
# DATA FETCHING
# =============================================================================

def get_exchange():
    """Get working exchange via CCXT."""
    import ccxt
    
    for exchange_id in ['binance', 'binanceus', 'kraken', 'bybit']:
        try:
            exchange = getattr(ccxt, exchange_id)({
                'enableRateLimit': True,
                'timeout': 30000,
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
    
    symbols = {
        'binance': 'BTC/USDT',
        'binanceus': 'BTC/USDT',
        'kraken': 'BTC/USD',
        'bybit': 'BTC/USDT',
    }
    symbol = symbols.get(exchange_id, 'BTC/USDT')
    
    since = exchange.parse8601(
        (datetime.utcnow() - timedelta(days=days)).isoformat() + 'Z'
    )
    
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
    
    print("Fitting tool...")
    tool = BitcoinDCATool()
    tool.fit(df)
    
    signal_med, signal_long = tool.get_signals()
    
    print(f"\nMedium Term: {signal_med.zscore:.2f} ({signal_med.label})")
    print(f"Long Term: {signal_long.zscore:.2f} ({signal_long.label})")