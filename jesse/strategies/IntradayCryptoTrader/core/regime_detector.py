"""
Market Regime Detection Module

This module implements market regime detection based on recent literature:
- Trend vs Mean-Reversion regimes
- Volatility regimes (Low, Medium, High)
- Volume profile analysis

References:
- Kritzman, M., & Li, Y. (2010). Skulls, financial turbulence, and risk management
- Ang, A., & Timmermann, A. (2012). Regime changes and financial markets
"""

from enum import Enum
from typing import Dict, Tuple
import numpy as np
import jesse.indicators as ta


class MarketRegime(Enum):
    """Market regime types"""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    MEAN_REVERTING = "mean_reverting"
    HIGH_VOLATILITY = "high_volatility"
    LOW_VOLATILITY = "low_volatility"
    BREAKOUT = "breakout"


class RegimeDetector:
    """
    Detects current market regime using multiple statistical methods

    This is a critical component for adaptive trading strategies.
    Different regimes require different trading approaches.
    """

    def __init__(self, lookback_fast: int = 20, lookback_slow: int = 50):
        """
        Initialize regime detector

        Args:
            lookback_fast: Fast lookback period for regime detection
            lookback_slow: Slow lookback period for regime detection
        """
        self.lookback_fast = lookback_fast
        self.lookback_slow = lookback_slow
        self._cache = {}

    def detect_regime(self, candles: np.ndarray) -> Dict[str, any]:
        """
        Detect current market regime

        Args:
            candles: OHLCV candles array

        Returns:
            Dictionary containing:
            - primary_regime: Main regime type
            - volatility_regime: Volatility level
            - trend_strength: Strength of trend (0-100)
            - mean_reversion_score: Mean reversion likelihood (0-100)
            - regime_confidence: Confidence level (0-100)
        """
        # Trend regime detection
        trend_regime, trend_strength = self._detect_trend_regime(candles)

        # Volatility regime detection
        volatility_regime = self._detect_volatility_regime(candles)

        # Mean reversion vs momentum
        mean_reversion_score = self._calculate_mean_reversion_score(candles)

        # Regime confidence
        confidence = self._calculate_regime_confidence(
            trend_strength,
            volatility_regime,
            mean_reversion_score
        )

        return {
            'primary_regime': trend_regime,
            'volatility_regime': volatility_regime,
            'trend_strength': trend_strength,
            'mean_reversion_score': mean_reversion_score,
            'regime_confidence': confidence,
            'is_trending': trend_strength > 60,
            'is_mean_reverting': mean_reversion_score > 60,
        }

    def _detect_trend_regime(self, candles: np.ndarray) -> Tuple[MarketRegime, float]:
        """
        Detect trend regime using multiple indicators

        Uses ADX, linear regression slope, and moving average alignment
        """
        close = candles[:, 2]

        # ADX for trend strength
        adx = ta.adx(candles, period=14)

        # Linear regression slope
        slope = self._calculate_regression_slope(close, self.lookback_fast)

        # Moving average alignment
        ema_fast = ta.ema(candles, period=12)
        ema_mid = ta.ema(candles, period=26)
        ema_slow = ta.ema(candles, period=50)

        # Check alignment
        ma_aligned_up = ema_fast > ema_mid > ema_slow
        ma_aligned_down = ema_fast < ema_mid < ema_slow

        # Determine trend
        if adx > 25 and slope > 0 and ma_aligned_up:
            regime = MarketRegime.TRENDING_UP
            strength = min(100, adx * 2)
        elif adx > 25 and slope < 0 and ma_aligned_down:
            regime = MarketRegime.TRENDING_DOWN
            strength = min(100, adx * 2)
        else:
            regime = MarketRegime.MEAN_REVERTING
            strength = 100 - min(100, adx * 2)

        return regime, strength

    def _detect_volatility_regime(self, candles: np.ndarray) -> str:
        """
        Detect volatility regime using ATR and Bollinger Bands width

        Returns: 'low', 'medium', or 'high'
        """
        close = candles[:, 2]

        # ATR for absolute volatility
        atr = ta.atr(candles, period=14)
        atr_pct = (atr / close) * 100

        # Historical ATR percentiles
        atr_history = []
        for i in range(max(50, len(candles) - 200), len(candles)):
            if i >= 14:
                window = candles[i-14:i]
                hist_atr = ta.atr(window, period=14)
                hist_atr_pct = (hist_atr / window[-1, 2]) * 100
                atr_history.append(hist_atr_pct)

        if len(atr_history) > 0:
            atr_history = np.array(atr_history)
            percentile_25 = np.percentile(atr_history, 25)
            percentile_75 = np.percentile(atr_history, 75)

            if atr_pct < percentile_25:
                return 'low'
            elif atr_pct > percentile_75:
                return 'high'

        return 'medium'

    def _calculate_mean_reversion_score(self, candles: np.ndarray) -> float:
        """
        Calculate mean reversion likelihood using Hurst exponent approximation

        Hurst < 0.5: Mean reverting
        Hurst = 0.5: Random walk
        Hurst > 0.5: Trending

        Returns: Score 0-100 (higher = more mean reverting)
        """
        close = candles[:, 2]

        # Use recent price data
        prices = close[-self.lookback_slow:]

        # Simplified Hurst exponent calculation
        # Based on rescaled range (R/S) analysis
        lags = [2, 4, 8, 16]
        rs_values = []

        for lag in lags:
            if len(prices) >= lag * 2:
                # Calculate mean for subseries
                subseries = prices[-lag*2:]
                mean = np.mean(subseries)

                # Calculate cumulative deviations
                deviations = subseries - mean
                cumsum = np.cumsum(deviations)

                # Calculate range
                R = np.max(cumsum) - np.min(cumsum)

                # Calculate standard deviation
                S = np.std(subseries)

                # Avoid division by zero
                if S > 0:
                    rs_values.append(R / S)

        if len(rs_values) >= 2:
            # Estimate Hurst from R/S values
            # Lower Hurst = more mean reverting
            hurst = np.mean(rs_values) / len(lags)

            # Convert to 0-100 scale
            # Hurst < 0.5 is mean reverting
            if hurst < 0.5:
                score = (0.5 - hurst) * 200  # 0-100
            else:
                score = 0

            return min(100, max(0, score))

        return 50  # Neutral if not enough data

    def _calculate_regression_slope(self, prices: np.ndarray, period: int) -> float:
        """Calculate linear regression slope for trend detection"""
        if len(prices) < period:
            return 0.0

        y = prices[-period:]
        x = np.arange(len(y))

        # Calculate slope
        slope = np.polyfit(x, y, 1)[0]

        # Normalize by price level
        normalized_slope = (slope / np.mean(y)) * 100

        return normalized_slope

    def _calculate_regime_confidence(
        self,
        trend_strength: float,
        volatility_regime: str,
        mean_reversion_score: float
    ) -> float:
        """
        Calculate confidence in regime detection

        Higher confidence when:
        - Strong trend OR strong mean reversion
        - Stable volatility (not extreme)
        """
        # Base confidence from trend/mean reversion clarity
        if trend_strength > 70 or mean_reversion_score > 70:
            base_confidence = 80
        elif trend_strength > 50 or mean_reversion_score > 50:
            base_confidence = 60
        else:
            base_confidence = 40

        # Adjust for volatility
        if volatility_regime == 'high':
            confidence = base_confidence * 0.8  # Less confident in high volatility
        elif volatility_regime == 'low':
            confidence = base_confidence * 0.9  # Less confident in low volatility
        else:
            confidence = base_confidence

        return min(100, max(0, confidence))

    def should_trade_in_regime(self, regime_info: Dict) -> bool:
        """
        Determine if trading is advisable in current regime

        Args:
            regime_info: Output from detect_regime()

        Returns:
            True if trading conditions are favorable
        """
        # Don't trade if confidence is too low
        if regime_info['regime_confidence'] < 50:
            return False

        # Don't trade in extreme volatility
        if regime_info['volatility_regime'] == 'high':
            return regime_info['regime_confidence'] > 70

        # Don't trade in unclear regimes
        if not regime_info['is_trending'] and not regime_info['is_mean_reverting']:
            return False

        return True
