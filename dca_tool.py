"""
Bitcoin DCA Tool - Valuation-Based Dollar Cost Averaging
=========================================================
Aggregates multiple technical indicators into a Z-score valuation oscillator
Uses ML (KNN similarity matching) to determine optimal DCA periods
Provides adaptive DCA signals based on changing market conditions
"""

import numpy as np
import pandas as pd
import pandas_ta as ta
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict
from datetime import datetime, timedelta
import warnings
import time

warnings.filterwarnings("ignore")


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class DCASignal:
    """Represents a DCA signal with all relevant information."""
    signal_type: str  # 'BUY', 'SELL', 'NONE'
    signal_status: str  # 'START', 'CONTINUE', 'NONE'
    valuation_zscore: float
    valuation_label: str  # 'Strongly Undervalued', 'Undervalued', etc.
    
    # Original DCA parameters (from signal start)
    original_dca_days: int
    original_daily_pct: float
    days_elapsed: int
    pct_allocated: float
    
    # Current adaptive DCA parameters
    remaining_days: int
    remaining_pct: float
    current_daily_pct: float
    
    # For late starters
    late_start_days: int
    late_start_daily_pct: float
    
    # Confidence and context
    confidence: float  # 0-1
    similar_periods_count: int
    avg_return_similar: float


@dataclass
class ValuationResult:
    """Result of valuation calculation."""
    composite_zscore: float
    label: str
    color: str
    individual_zscores: Dict[str, float]


# =============================================================================
# VALUATION INDICATOR - AGGREGATES MULTIPLE TECHNICAL INDICATORS
# =============================================================================

class BitcoinValuationIndicator:
    """
    Aggregates multiple technical indicators into a single Z-score valuation.
    Similar to the VALOREM indicator shown in the reference image.
    """
    
    def __init__(self, lookback_zscore: int = 252):
        """
        Args:
            lookback_zscore: Period for calculating Z-scores (default 252 = ~1 year)
        """
        self.lookback = lookback_zscore
        
    def calculate_zscore(self, series: pd.Series, window: int = None) -> pd.Series:
        """Calculate rolling Z-score of a series."""
        window = window or self.lookback
        mean = series.rolling(window).mean()
        std = series.rolling(window).std()
        return (series - mean) / std.replace(0, np.nan)
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all component indicators and their Z-scores.
        
        Args:
            df: DataFrame with OHLCV data (columns: Open, High, Low, Close, Volume)
        
        Returns:
            DataFrame with all indicator Z-scores
        """
        close = df['Close']
        high = df['High']
        low = df['Low']
        volume = df.get('Volume', pd.Series(0, index=df.index))
        
        indicators = {}
        
        # 1. RSI Z-score
        rsi = ta.rsi(close, length=14)
        indicators['RSI_Z'] = self.calculate_zscore(rsi)
        
        # 2. MACD Histogram Z-score
        macd = ta.macd(close)
        if macd is not None and 'MACDh_12_26_9' in macd.columns:
            indicators['MACD_Z'] = self.calculate_zscore(macd['MACDh_12_26_9'])
        
        # 3. Bollinger Band %B Z-score
        bbands = ta.bbands(close, length=20)
        if bbands is not None and 'BBP_20_2.0' in bbands.columns:
            indicators['BB_PCT_Z'] = self.calculate_zscore(bbands['BBP_20_2.0'])
        
        # 4. CCI Z-score (already a Z-score-like indicator)
        cci = ta.cci(high, low, close, length=20)
        indicators['CCI_Z'] = self.calculate_zscore(cci)
        
        # 5. Stochastic %K Z-score
        stoch = ta.stoch(high, low, close)
        if stoch is not None and 'STOCHk_14_3_3' in stoch.columns:
            indicators['STOCH_Z'] = self.calculate_zscore(stoch['STOCHk_14_3_3'])
        
        # 6. Williams %R Z-score
        willr = ta.willr(high, low, close, length=14)
        indicators['WILLR_Z'] = self.calculate_zscore(willr)
        
        # 7. Price vs SMA (multiple timeframes)
        for period in [20, 50, 200]:
            sma = ta.sma(close, length=period)
            pct_from_sma = (close - sma) / sma * 100
            indicators[f'SMA{period}_Z'] = self.calculate_zscore(pct_from_sma)
        
        # 8. ROC (Rate of Change) Z-score
        roc = ta.roc(close, length=10)
        indicators['ROC_Z'] = self.calculate_zscore(roc)
        
        # 9. Momentum Z-score
        mom = ta.mom(close, length=10)
        indicators['MOM_Z'] = self.calculate_zscore(mom)
        
        # 10. TEMA Z-score (deviation from TEMA)
        tema = ta.tema(close, length=30)
        tema_dev = (close - tema) / tema * 100
        indicators['TEMA_Z'] = self.calculate_zscore(tema_dev)
        
        # 11. Chande Momentum Oscillator Z-score
        cmo = ta.cmo(close, length=14)
        indicators['CMO_Z'] = self.calculate_zscore(cmo)
        
        # 12. Ultimate Oscillator Z-score
        uo = ta.uo(high, low, close)
        indicators['UO_Z'] = self.calculate_zscore(uo)
        
        # 13. Relative Volatility (ATR-based)
        atr = ta.atr(high, low, close, length=14)
        rel_vol = atr / close * 100
        indicators['ATR_Z'] = self.calculate_zscore(rel_vol)
        
        # 14. Price Disparity (from EMA)
        ema21 = ta.ema(close, length=21)
        disparity = (close - ema21) / ema21 * 100
        indicators['DISPARITY_Z'] = self.calculate_zscore(disparity)
        
        # 15. MFI Z-score (if volume available)
        if volume.sum() > 0:
            mfi = ta.mfi(high, low, close, volume, length=14)
            indicators['MFI_Z'] = self.calculate_zscore(mfi)
        
        # 16. Sharpe-like metric (rolling return / rolling std)
        returns = close.pct_change()
        rolling_sharpe = returns.rolling(20).mean() / returns.rolling(20).std()
        indicators['SHARPE_Z'] = self.calculate_zscore(rolling_sharpe)
        
        return pd.DataFrame(indicators)
    
    def calculate_composite_valuation(
        self, 
        df: pd.DataFrame,
        timeframe: str = 'medium'  # 'medium' or 'long'
    ) -> Tuple[pd.Series, pd.DataFrame]:
        """
        Calculate composite valuation Z-score.
        
        Args:
            df: OHLCV DataFrame
            timeframe: 'medium' (252-day lookback) or 'long' (504-day lookback)
        
        Returns:
            Tuple of (composite_zscore Series, individual indicators DataFrame)
        """
        # Adjust lookback based on timeframe
        if timeframe == 'long':
            self.lookback = 504  # ~2 years
        else:
            self.lookback = 252  # ~1 year
        
        # Calculate all indicators
        indicators_df = self.calculate_all_indicators(df)
        
        # Weights for different indicators (can be tuned)
        weights = {
            'RSI_Z': 1.0,
            'MACD_Z': 1.0,
            'BB_PCT_Z': 1.2,
            'CCI_Z': 0.8,
            'STOCH_Z': 0.9,
            'WILLR_Z': 0.9,
            'SMA20_Z': 1.0,
            'SMA50_Z': 1.1,
            'SMA200_Z': 1.3,
            'ROC_Z': 0.8,
            'MOM_Z': 0.8,
            'TEMA_Z': 1.0,
            'CMO_Z': 0.9,
            'UO_Z': 0.8,
            'ATR_Z': 0.7,
            'DISPARITY_Z': 1.0,
            'MFI_Z': 1.0,
            'SHARPE_Z': 1.1,
        }
        
        # Calculate weighted average
        weighted_sum = pd.Series(0.0, index=df.index)
        total_weight = 0
        
        for col in indicators_df.columns:
            if col in weights:
                # Invert certain indicators so negative = undervalued
                invert = col in ['ATR_Z']  # High volatility = more undervalued opportunity
                
                indicator = indicators_df[col].fillna(0)
                if invert:
                    indicator = -indicator
                
                weighted_sum += indicator * weights[col]
                total_weight += weights[col]
        
        composite = weighted_sum / total_weight
        
        # Invert so negative = undervalued, positive = overvalued
        composite = -composite
        
        return composite, indicators_df
    
    def get_valuation_label(self, zscore: float) -> Tuple[str, str]:
        """Get valuation label and color based on Z-score."""
        if zscore <= -2.5:
            return "Extremely Undervalued", "#00ff88"
        elif zscore <= -1.8:
            return "Strongly Undervalued", "#22d3ee"
        elif zscore <= -1.0:
            return "Undervalued", "#60a5fa"
        elif zscore <= -0.5:
            return "Slightly Undervalued", "#a5b4fc"
        elif zscore <= 0.5:
            return "Fair Value", "#94a3b8"
        elif zscore <= 1.0:
            return "Slightly Overvalued", "#fbbf24"
        elif zscore <= 1.8:
            return "Overvalued", "#f97316"
        elif zscore <= 2.5:
            return "Strongly Overvalued", "#ef4444"
        else:
            return "Extremely Overvalued", "#dc2626"


# =============================================================================
# ML-BASED DCA PERIOD OPTIMIZER
# =============================================================================

class DCAPeriodOptimizer:
    """
    Uses ML (K-Nearest Neighbors) to find optimal DCA periods
    based on historical similar valuation zones.
    """
    
    def __init__(self, n_neighbors: int = 10):
        self.n_neighbors = n_neighbors
        self.scaler = StandardScaler()
        self.knn = NearestNeighbors(n_neighbors=n_neighbors, metric='euclidean')
        self.historical_dca_results = None
        
    def _calculate_features(self, df: pd.DataFrame, zscore: pd.Series) -> pd.DataFrame:
        """Calculate features for similarity matching."""
        features = pd.DataFrame(index=df.index)
        
        # Z-score level
        features['zscore'] = zscore
        
        # Z-score momentum (how fast it's changing)
        features['zscore_mom_5'] = zscore.diff(5)
        features['zscore_mom_10'] = zscore.diff(10)
        
        # Z-score acceleration
        features['zscore_accel'] = features['zscore_mom_5'].diff(5)
        
        # Distance from recent extremes
        features['zscore_from_min_20'] = zscore - zscore.rolling(20).min()
        features['zscore_from_max_20'] = zscore.rolling(20).max() - zscore
        
        # Price momentum context
        close = df['Close']
        features['price_roc_10'] = ta.roc(close, length=10)
        features['price_roc_20'] = ta.roc(close, length=20)
        
        # Volatility context
        returns = close.pct_change()
        features['volatility_20'] = returns.rolling(20).std() * np.sqrt(365)
        
        return features.fillna(0)
    
    def _simulate_dca_outcomes(
        self, 
        df: pd.DataFrame, 
        zscore: pd.Series,
        dca_periods: List[int] = [7, 14, 21, 30, 45, 60, 90]
    ) -> pd.DataFrame:
        """
        Simulate DCA outcomes for historical data.
        For each undervalued point, simulate different DCA periods and track returns.
        """
        close = df['Close']
        results = []
        
        # Find undervalued zones (zscore < -1.0)
        undervalued_mask = zscore < -1.0
        
        for i in range(len(df) - max(dca_periods) - 30):
            if not undervalued_mask.iloc[i]:
                continue
            
            entry_date = df.index[i]
            entry_zscore = zscore.iloc[i]
            entry_price = close.iloc[i]
            
            # Get features at entry
            features = self._calculate_features(df, zscore).iloc[i]
            
            for period in dca_periods:
                if i + period >= len(df):
                    continue
                
                # Simulate DCA: average price over period
                dca_prices = close.iloc[i:i+period]
                avg_entry_price = dca_prices.mean()
                
                # Calculate returns at different horizons
                for hold_days in [30, 60, 90, 180]:
                    exit_idx = i + period + hold_days
                    if exit_idx >= len(df):
                        continue
                    
                    exit_price = close.iloc[exit_idx]
                    dca_return = (exit_price - avg_entry_price) / avg_entry_price
                    
                    results.append({
                        'entry_date': entry_date,
                        'entry_zscore': entry_zscore,
                        'dca_period': period,
                        'hold_days': hold_days,
                        'dca_return': dca_return,
                        **features.to_dict()
                    })
        
        return pd.DataFrame(results)
    
    def fit(self, df: pd.DataFrame, zscore: pd.Series):
        """
        Train the optimizer on historical data.
        """
        # Simulate DCA outcomes
        self.historical_dca_results = self._simulate_dca_outcomes(df, zscore)
        
        if len(self.historical_dca_results) < self.n_neighbors:
            return self
        
        # Prepare features for KNN
        feature_cols = [
            'entry_zscore', 'zscore_mom_5', 'zscore_mom_10', 'zscore_accel',
            'zscore_from_min_20', 'zscore_from_max_20', 
            'price_roc_10', 'price_roc_20', 'volatility_20'
        ]
        
        X = self.historical_dca_results[feature_cols].values
        self.scaler.fit(X)
        X_scaled = self.scaler.transform(X)
        self.knn.fit(X_scaled)
        self.feature_cols = feature_cols
        
        return self
    
    def predict_optimal_dca_period(
        self, 
        current_features: Dict[str, float],
        signal_type: str = 'BUY'
    ) -> Tuple[int, float, int, float]:
        """
        Predict optimal DCA period based on current market conditions.
        
        Returns:
            Tuple of (optimal_period, confidence, n_similar_periods, avg_return)
        """
        if self.historical_dca_results is None or len(self.historical_dca_results) < self.n_neighbors:
            # Default if not enough data
            return 30, 0.5, 0, 0.0
        
        # Prepare current features
        X_current = np.array([[current_features.get(col, 0) for col in self.feature_cols]])
        X_scaled = self.scaler.transform(X_current)
        
        # Find similar historical periods
        distances, indices = self.knn.kneighbors(X_scaled)
        
        similar_results = self.historical_dca_results.iloc[indices[0]]
        
        # Weight by inverse distance
        weights = 1 / (distances[0] + 1e-6)
        weights = weights / weights.sum()
        
        # Find best performing DCA periods for similar situations
        # Group by DCA period and calculate weighted average return
        period_returns = {}
        for period in similar_results['dca_period'].unique():
            period_mask = similar_results['dca_period'] == period
            period_weights = weights[period_mask.values]
            period_returns[period] = (
                similar_results[period_mask]['dca_return'].values * period_weights
            ).sum()
        
        # Select period with best weighted return
        best_period = max(period_returns.keys(), key=lambda x: period_returns[x])
        
        # Calculate confidence based on consistency
        period_std = similar_results.groupby('dca_period')['dca_return'].std().mean()
        confidence = max(0.3, min(0.95, 1 - period_std))
        
        avg_return = period_returns[best_period]
        
        return int(best_period), confidence, len(similar_results), avg_return


# =============================================================================
# ADAPTIVE DCA MANAGER
# =============================================================================

class AdaptiveDCAManager:
    """
    Manages the adaptive DCA process, tracking progress and adjusting periods.
    """
    
    def __init__(self):
        self.active_dca = None  # Track active DCA state
        
    def reset(self):
        """Reset DCA state."""
        self.active_dca = None
    
    def update(
        self,
        current_date: datetime,
        current_zscore: float,
        optimal_period: int,
        confidence: float,
        signal_type: str  # 'BUY', 'SELL', 'NONE'
    ) -> DCASignal:
        """
        Update DCA state and return current signal.
        """
        valuation_indicator = BitcoinValuationIndicator()
        label, color = valuation_indicator.get_valuation_label(current_zscore)
        
        # Check if we should start a new DCA
        should_dca = (
            (signal_type == 'BUY' and current_zscore < -1.0) or
            (signal_type == 'SELL' and current_zscore > 1.0)
        )
        
        if not should_dca:
            # No DCA signal
            self.active_dca = None
            return DCASignal(
                signal_type='NONE',
                signal_status='NONE',
                valuation_zscore=current_zscore,
                valuation_label=label,
                original_dca_days=0,
                original_daily_pct=0,
                days_elapsed=0,
                pct_allocated=0,
                remaining_days=0,
                remaining_pct=0,
                current_daily_pct=0,
                late_start_days=optimal_period,
                late_start_daily_pct=100.0 / optimal_period if optimal_period > 0 else 0,
                confidence=confidence,
                similar_periods_count=0,
                avg_return_similar=0
            )
        
        # Check if this is a new DCA or continuation
        if self.active_dca is None:
            # Start new DCA
            daily_pct = 100.0 / optimal_period
            
            self.active_dca = {
                'start_date': current_date,
                'original_period': optimal_period,
                'original_daily_pct': daily_pct,
                'days_elapsed': 1,
                'pct_allocated': daily_pct,
                'signal_type': signal_type
            }
            
            return DCASignal(
                signal_type=signal_type,
                signal_status='START',
                valuation_zscore=current_zscore,
                valuation_label=label,
                original_dca_days=optimal_period,
                original_daily_pct=daily_pct,
                days_elapsed=1,
                pct_allocated=daily_pct,
                remaining_days=optimal_period - 1,
                remaining_pct=100.0 - daily_pct,
                current_daily_pct=daily_pct,
                late_start_days=optimal_period,
                late_start_daily_pct=daily_pct,
                confidence=confidence,
                similar_periods_count=0,
                avg_return_similar=0
            )
        else:
            # Continue existing DCA with adaptive adjustment
            self.active_dca['days_elapsed'] += 1
            
            # Calculate remaining allocation
            remaining_pct = 100.0 - self.active_dca['pct_allocated']
            
            # Adaptive adjustment: recalculate remaining period based on current conditions
            # If valuation improved (less undervalued), speed up DCA
            # If valuation worsened (more undervalued), slow down DCA
            
            original_remaining = self.active_dca['original_period'] - self.active_dca['days_elapsed']
            
            # Adjustment factor based on z-score change
            zscore_intensity = abs(current_zscore)
            if zscore_intensity < 1.0:
                # Value is normalizing, speed up
                adjustment = 0.7
            elif zscore_intensity > 2.0:
                # Still very undervalued, slow down to get better average
                adjustment = 1.3
            else:
                adjustment = 1.0
            
            adaptive_remaining = max(1, int(original_remaining * adjustment))
            adaptive_remaining = min(adaptive_remaining, int(remaining_pct / 1))  # At least 1% per day
            
            # Calculate daily allocation for remaining period
            if adaptive_remaining > 0 and remaining_pct > 0:
                current_daily_pct = remaining_pct / adaptive_remaining
            else:
                current_daily_pct = remaining_pct
            
            # Update allocated amount
            self.active_dca['pct_allocated'] += current_daily_pct
            
            # Calculate late starter parameters
            # If someone starts now, how long should they DCA?
            late_start_days = optimal_period  # Use fresh optimal period
            late_start_daily_pct = 100.0 / late_start_days if late_start_days > 0 else 0
            
            # Check if DCA is complete
            if self.active_dca['pct_allocated'] >= 99.9 or adaptive_remaining <= 0:
                signal_status = 'COMPLETE'
                self.active_dca = None
            else:
                signal_status = 'CONTINUE'
            
            return DCASignal(
                signal_type=signal_type,
                signal_status=signal_status,
                valuation_zscore=current_zscore,
                valuation_label=label,
                original_dca_days=self.active_dca['original_period'] if self.active_dca else optimal_period,
                original_daily_pct=self.active_dca['original_daily_pct'] if self.active_dca else 100.0/optimal_period,
                days_elapsed=self.active_dca['days_elapsed'] if self.active_dca else 0,
                pct_allocated=self.active_dca['pct_allocated'] if self.active_dca else 0,
                remaining_days=adaptive_remaining,
                remaining_pct=remaining_pct,
                current_daily_pct=current_daily_pct,
                late_start_days=late_start_days,
                late_start_daily_pct=late_start_daily_pct,
                confidence=confidence,
                similar_periods_count=0,
                avg_return_similar=0
            )


# =============================================================================
# MAIN DCA TOOL
# =============================================================================

class BitcoinDCATool:
    """
    Main DCA Tool that combines valuation indicator, ML optimizer, and adaptive manager.
    """
    
    def __init__(self):
        self.valuation = BitcoinValuationIndicator()
        self.optimizer = DCAPeriodOptimizer()
        self.manager_medium = AdaptiveDCAManager()
        self.manager_long = AdaptiveDCAManager()
        
        self.zscore_medium = None
        self.zscore_long = None
        self.indicators_medium = None
        self.indicators_long = None
        self.df = None
        
    def fit(self, df: pd.DataFrame):
        """
        Fit the DCA tool on historical data.
        
        Args:
            df: DataFrame with OHLCV data
        """
        self.df = df.copy()
        
        # Calculate valuations
        self.zscore_medium, self.indicators_medium = self.valuation.calculate_composite_valuation(
            df, timeframe='medium'
        )
        self.zscore_long, self.indicators_long = self.valuation.calculate_composite_valuation(
            df, timeframe='long'
        )
        
        # Fit optimizers
        self.optimizer.fit(df, self.zscore_medium)
        
        return self
    
    def get_current_signals(self) -> Tuple[DCASignal, DCASignal]:
        """
        Get current DCA signals for both medium and long term.
        
        Returns:
            Tuple of (medium_term_signal, long_term_signal)
        """
        if self.df is None:
            raise ValueError("Must call fit() first")
        
        current_date = self.df.index[-1]
        
        # Medium term
        current_zscore_med = self.zscore_medium.iloc[-1]
        signal_type_med = 'BUY' if current_zscore_med < -0.5 else ('SELL' if current_zscore_med > 0.5 else 'NONE')
        
        # Get features for optimizer
        features_df = self.optimizer._calculate_features(self.df, self.zscore_medium)
        current_features = features_df.iloc[-1].to_dict()
        
        optimal_period_med, confidence_med, n_similar, avg_return = self.optimizer.predict_optimal_dca_period(
            current_features, signal_type_med
        )
        
        signal_medium = self.manager_medium.update(
            current_date, current_zscore_med, optimal_period_med, confidence_med, signal_type_med
        )
        signal_medium.similar_periods_count = n_similar
        signal_medium.avg_return_similar = avg_return
        
        # Long term
        current_zscore_long = self.zscore_long.iloc[-1]
        signal_type_long = 'BUY' if current_zscore_long < -0.5 else ('SELL' if current_zscore_long > 0.5 else 'NONE')
        
        features_df_long = self.optimizer._calculate_features(self.df, self.zscore_long)
        current_features_long = features_df_long.iloc[-1].to_dict()
        
        optimal_period_long, confidence_long, n_similar_long, avg_return_long = self.optimizer.predict_optimal_dca_period(
            current_features_long, signal_type_long
        )
        
        signal_long = self.manager_long.update(
            current_date, current_zscore_long, optimal_period_long, confidence_long, signal_type_long
        )
        signal_long.similar_periods_count = n_similar_long
        signal_long.avg_return_similar = avg_return_long
        
        return signal_medium, signal_long
    
    def get_valuation_history(self) -> Tuple[pd.Series, pd.Series]:
        """Get historical valuation Z-scores."""
        return self.zscore_medium, self.zscore_long
    
    def get_indicator_breakdown(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Get individual indicator Z-scores."""
        return self.indicators_medium, self.indicators_long


# =============================================================================
# DATA FETCHING (with exchange fallback)
# =============================================================================

def get_exchange():
    """Get a working exchange - tries multiple options."""
    import ccxt
    
    exchanges_to_try = [
        ('binance', {}),
        ('binanceus', {}),
        ('kraken', {}),
        ('coinbasepro', {}),
        ('bybit', {}),
    ]
    
    last_error = None
    for exchange_id, config in exchanges_to_try:
        try:
            exchange_class = getattr(ccxt, exchange_id)
            exchange = exchange_class({
                'enableRateLimit': True,
                'timeout': 30000,
                **config
            })
            exchange.load_markets()
            print(f"Using exchange: {exchange_id}")
            return exchange, exchange_id
        except Exception as e:
            print(f"  {exchange_id} failed: {e}")
            last_error = e
            continue
    
    raise Exception(f"No working exchange found. Last error: {last_error}")


def fetch_bitcoin_data(days: int = 1500, max_retries: int = 3) -> pd.DataFrame:
    """Fetch Bitcoin OHLCV data using CCXT with exchange fallback."""
    import ccxt
    from datetime import datetime, timezone
    
    for attempt in range(max_retries):
        try:
            exchange, exchange_id = get_exchange()
            
            # Symbol mapping per exchange
            symbol_map = {
                'binance': 'BTC/USDT',
                'binanceus': 'BTC/USDT',
                'kraken': 'BTC/USD',
                'coinbasepro': 'BTC/USD',
                'bybit': 'BTC/USDT',
            }
            
            symbol = symbol_map.get(exchange_id, 'BTC/USDT')
            
            since = exchange.parse8601(
                (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
            )
            
            all_candles = []
            limit = 1000
            
            while True:
                try:
                    candles = exchange.fetch_ohlcv(symbol, '1d', since=since, limit=limit)
                    if not candles:
                        break
                    all_candles.extend(candles)
                    since = candles[-1][0] + 1
                    if len(candles) < limit:
                        break
                    time.sleep(exchange.rateLimit / 1000)
                except Exception as e:
                    print(f"Fetch error: {e}")
                    break
            
            if not all_candles:
                raise ValueError(f"No data fetched from {exchange_id}")
            
            df = pd.DataFrame(all_candles, columns=['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
            df.set_index('timestamp', inplace=True)
            df.index = df.index.tz_localize(None)
            df = df[~df.index.duplicated(keep='last')]
            
            print(f"Fetched {len(df)} candles from {exchange_id}")
            return df
            
        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(2)  # Wait before retry
            else:
                raise


if __name__ == "__main__":
    # Test
    print("Fetching Bitcoin data...")
    df = fetch_bitcoin_data(days=1500)
    print(f"Got {len(df)} days of data")
    
    print("\nFitting DCA Tool...")
    tool = BitcoinDCATool()
    tool.fit(df)
    
    print("\nGetting current signals...")
    signal_med, signal_long = tool.get_current_signals()
    
    print(f"\n=== Medium Term ===")
    print(f"Z-Score: {signal_med.valuation_zscore:.2f} ({signal_med.valuation_label})")
    print(f"Signal: {signal_med.signal_type} - {signal_med.signal_status}")
    if signal_med.signal_type != 'NONE':
        print(f"DCA Period: {signal_med.original_dca_days} days @ {signal_med.current_daily_pct:.2f}%/day")
        print(f"Progress: {signal_med.pct_allocated:.1f}% allocated")
    
    print(f"\n=== Long Term ===")
    print(f"Z-Score: {signal_long.valuation_zscore:.2f} ({signal_long.valuation_label})")
    print(f"Signal: {signal_long.signal_type} - {signal_long.signal_status}")