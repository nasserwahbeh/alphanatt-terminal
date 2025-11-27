"""
Bitcoin DCA Tool - AlphaNatt DCA Engine
=======================================
Multi-system valuation averaging 7 distinct technical systems (VALOREM)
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
# VALUATION SYSTEMS
# =============================================================================

class MultiSystemValuation:
    """
    VALOREM Valuation Engine: Combines 7 distinct metrics into a composite Z-Score.
    Metrics: Price, RSI, ROC, Sharpe, Sortino, Omega, BB%
    """
    
    def calculate(self, df: pd.DataFrame) -> Tuple[pd.Series, Dict[str, pd.Series]]:
        """
        Calculate composite valuation based on VALOREM logic.
        
        Returns:
            (composite_zscore, dict of individual system scores)
        """
        close = df['Close']
        
        # --- Parameters ---
        len_ratios = 180
        len_z_risk = 140  # Sharpe, Sortino, Omega
        len_z_price = 150
        len_z_rsi = 150
        len_z_roc = 130
        len_z_bbr = 150
        
        # --- 1. Calculate Base Indicators ---
        
        # Returns
        rtr = close.pct_change()
        
        # RSI (len=70)
        rsi = ta.rsi(close, length=70)
        
        # ROC (len=30)
        roc = ta.roc(close, length=30)
        
        # BB% (len=120, std=2)
        bb = ta.bbands(close, length=120, std=2.0)
        if bb is not None and 'BBP_120_2.0' in bb.columns:
            bbr = bb['BBP_120_2.0']
        else:
            # Fallback calculation if pandas_ta fails
            basis = ta.sma(close, length=120)
            dev = 2 * ta.stdev(close, length=120)
            upper = basis + dev
            lower = basis - dev
            bbr = (close - lower) / (upper - lower)

        # --- 2. Calculate Ratios (Sharpe, Sortino, Omega) ---
        # We need rolling calculations for these over 'len_ratios' (180)
        
        srp_list, srt_list, omg_list = [], [], []
        rtr_values = rtr.values
        
        for i in range(len(rtr)):
            if i < len_ratios:
                srp_list.append(np.nan)
                srt_list.append(np.nan)
                omg_list.append(np.nan)
                continue
                
            window = rtr_values[i-len_ratios+1 : i+1]
            # Filter NaNs if any
            window = window[~np.isnan(window)]
            
            if len(window) < len_ratios * 0.9: # Require mostly full window
                srp_list.append(np.nan)
                srt_list.append(np.nan)
                omg_list.append(np.nan)
                continue

            pos = window[window > 0]
            neg = window[window < 0]
            
            avg_rtr = np.mean(window)
            std_rtr = np.std(window)
            std_neg = np.std(neg) if len(neg) > 1 else 1.0
            
            sum_pos = np.sum(pos)
            sum_neg = np.sum(neg)
            
            srp = (avg_rtr / std_rtr * np.sqrt(len_ratios)) if std_rtr > 1e-9 else 0
            srt = (avg_rtr / std_neg * np.sqrt(len_ratios)) if std_neg > 1e-9 else 0
            omg = (sum_pos / sum_neg * -1) if abs(sum_neg) > 1e-9 else 0
            
            srp_list.append(srp)
            srt_list.append(srt)
            omg_list.append(omg)
            
        srp_series = pd.Series(srp_list, index=rtr.index)
        srt_series = pd.Series(srt_list, index=rtr.index)
        omg_series = pd.Series(omg_list, index=rtr.index)

        # --- 3. Calculate Z-Scores ---
        
        def zscore(series, length):
            mean = series.rolling(length).mean()
            std = series.rolling(length).std()
            return (series - mean) / std

        z_price = zscore(close, len_z_price)
        z_rsi = zscore(rsi, len_z_rsi)
        z_roc = zscore(roc, len_z_roc)
        z_bbr = zscore(bbr, len_z_bbr)
        z_srp = zscore(srp_series, len_z_risk)
        z_srt = zscore(srt_series, len_z_risk)
        z_omg = zscore(omg_series, len_z_risk)
        
        # --- 4. Composite Score ---
        
        systems = {
            'Price Z': z_price,
            'RSI Z': z_rsi,
            'ROC Z': z_roc,
            'BB% Z': z_bbr,
            'Sharpe Z': z_srp,
            'Sortino Z': z_srt,
            'Omega Z': z_omg
        }
        
        # Calculate average, handling NaNs (ignoring them)
        systems_df = pd.DataFrame(systems)
        composite = systems_df.mean(axis=1)
        
        return composite.fillna(0), systems
    
    @staticmethod
    def get_label(zscore: float) -> Tuple[str, str]:
        """Get valuation label and color based on Z-score."""
        if zscore <= -2:
            return "Strongly Undervalued", "#00ff88"
        elif zscore <= -1.5:
            return "Moderately Undervalued", "#22d3ee"
        elif zscore <= -1.0:
            return "Slightly Undervalued", "#60a5fa"
        elif zscore < 1.0:
            return "Fair Value", "#94a3b8"
        elif zscore < 1.5:
            return "Slightly Overvalued", "#fbbf24"
        elif zscore < 2.0:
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
        
        # Build feature matrix for each undervalued period (Z <= -1.0)
        features = []
        outcomes = []
        
        for i in range(300, len(df) - 100):
            z = zscore.iloc[i]
            if z > -1.0:  # Only train on properly undervalued periods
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
    
    # Signal thresholds - must be at least ±1.0 SD
    BUY_THRESHOLD = -1.0
    SELL_THRESHOLD = 1.0
    
    def __init__(self):
        self.active = None
    
    def update(self, zscore: float, optimal_period: int, confidence: float, 
               similar_count: int, expected_return: float) -> DCASignal:
        """Update DCA state and return signal."""
        
        label, color = MultiSystemValuation.get_label(zscore)
        
        # Determine signal type - stricter thresholds
        if zscore <= self.BUY_THRESHOLD:
            signal_type = 'BUY'
        elif zscore >= self.SELL_THRESHOLD:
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
    """AlphaNatt DCA Engine - Multi-system valuation with ML-optimized DCA periods."""
    
    def __init__(self):
        self.valuation = MultiSystemValuation()
        self.optimizer = DCAOptimizer()
        self.manager = DCAManager()
        
        self.df = None
        self.zscore = None
        self.systems = None
    
    def fit(self, df: pd.DataFrame):
        """Fit on historical data."""
        self.df = df.copy()
        
        # Calculate valuation
        self.zscore, self.systems = self.valuation.calculate(df)
        
        # Fit optimizer
        self.optimizer.fit(df, self.zscore)
        
        return self
    
    def get_signal(self) -> DCASignal:
        """Get current DCA signal."""
        z = self.zscore.iloc[-1]
        
        # Features for optimizer
        close = self.df['Close']
        features = [
            z,
            self.zscore.iloc[-1] - self.zscore.iloc[-6],
            self.zscore.iloc[-1] - self.zscore.iloc[-21],
            close.pct_change(20).iloc[-1],
            close.pct_change().rolling(20).std().iloc[-1] * np.sqrt(365),
        ]
        
        period, conf, count, ret = self.optimizer.predict(features)
        
        return self.manager.update(z, period, conf, count, ret)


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
    
    print("Fitting AlphaNatt DCA Engine...")
    tool = BitcoinDCATool()
    tool.fit(df)
    
    signal = tool.get_signal()
    
    print(f"\nValuation: {signal.zscore:.2f} ({signal.label})")
    print(f"Signal: {signal.signal_type} - {signal.signal_status}")
    if signal.signal_type != 'NONE':
        print(f"DCA Period: {signal.dca_days} days @ {signal.daily_pct:.2f}%/day")