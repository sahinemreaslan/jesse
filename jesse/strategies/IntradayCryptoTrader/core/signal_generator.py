"""
Signal Generation Module

Implements regime-adaptive signal generation:
- Different signals for trending vs mean-reverting markets
- Multi-timeframe confirmation
- Volume profile analysis
- Momentum and mean-reversion indicators

References:
- Faber, M. T. (2007). A quantitative approach to tactical asset allocation
- Antonacci, G. (2014). Dual momentum investing
"""

from typing import Dict, Tuple, Optional
from enum import Enum
import numpy as np
import jesse.indicators as ta


class SignalType(Enum):
    """Signal types"""
    LONG = "long"
    SHORT = "short"
    NEUTRAL = "neutral"
    CLOSE = "close"


class SignalStrength(Enum):
    """Signal strength levels"""
    WEAK = 1
    MEDIUM = 2
    STRONG = 3


class SignalGenerator:
    """
    Generates trading signals adapted to market regime

    Uses different indicator combinations based on regime
    """

    def __init__(self):
        """Initialize signal generator"""
        self.last_signal = None
        self.last_signal_time = 0

    def generate_signal(
        self,
        candles: np.ndarray,
        regime_info: Dict,
        current_time: int
    ) -> Tuple[SignalType, SignalStrength, Dict]:
        """
        Generate trading signal based on market regime

        Args:
            candles: OHLCV candles
            regime_info: Current market regime
            current_time: Current timestamp

        Returns:
            Tuple of (signal_type, signal_strength, signal_details)
        """
        # Choose signal generation method based on regime
        if regime_info['is_trending']:
            signal, strength, details = self._generate_trend_following_signal(
                candles, regime_info
            )
        elif regime_info['is_mean_reverting']:
            signal, strength, details = self._generate_mean_reversion_signal(
                candles, regime_info
            )
        else:
            # Unclear regime - no signal
            signal = SignalType.NEUTRAL
            strength = SignalStrength.WEAK
            details = {'reason': 'unclear_regime'}

        # Add timestamp to details
        details['timestamp'] = current_time
        details['regime'] = regime_info['primary_regime'].value

        # Update last signal
        self.last_signal = signal
        self.last_signal_time = current_time

        return signal, strength, details

    def _generate_trend_following_signal(
        self,
        candles: np.ndarray,
        regime_info: Dict
    ) -> Tuple[SignalType, SignalStrength, Dict]:
        """
        Generate trend-following signals

        Uses:
        - MACD for momentum
        - EMA alignment for trend
        - ADX for trend strength
        - Volume confirmation
        """
        close = candles[:, 2]
        volume = candles[:, 5]

        # Calculate indicators
        macd_result = ta.macd(candles, fast_period=12, slow_period=26, signal_period=9)
        macd_line = macd_result[0]
        signal_line = macd_result[1]

        ema_fast = ta.ema(candles, period=12)
        ema_mid = ta.ema(candles, period=26)
        ema_slow = ta.ema(candles, period=50)

        adx = ta.adx(candles, period=14)

        # Volume analysis
        volume_ma = ta.sma(volume, period=20)
        volume_surge = volume > volume_ma * 1.2

        # Trend following conditions
        # Long signal
        macd_bullish = macd_line > signal_line and macd_line[-2] <= signal_line[-2]
        ema_aligned_up = ema_fast > ema_mid > ema_slow
        strong_trend_up = adx > 25 and regime_info['primary_regime'].value == 'trending_up'

        # Short signal
        macd_bearish = macd_line < signal_line and macd_line[-2] >= signal_line[-2]
        ema_aligned_down = ema_fast < ema_mid < ema_slow
        strong_trend_down = adx > 25 and regime_info['primary_regime'].value == 'trending_down'

        details = {
            'method': 'trend_following',
            'macd': macd_line,
            'signal': signal_line,
            'adx': adx,
            'volume_surge': volume_surge,
        }

        # Generate signal
        if macd_bullish and ema_aligned_up and strong_trend_up:
            strength = SignalStrength.STRONG if volume_surge else SignalStrength.MEDIUM
            details['reason'] = 'macd_cross_up_with_trend'
            return SignalType.LONG, strength, details

        elif macd_bearish and ema_aligned_down and strong_trend_down:
            strength = SignalStrength.STRONG if volume_surge else SignalStrength.MEDIUM
            details['reason'] = 'macd_cross_down_with_trend'
            return SignalType.SHORT, strength, details

        else:
            details['reason'] = 'no_trend_signal'
            return SignalType.NEUTRAL, SignalStrength.WEAK, details

    def _generate_mean_reversion_signal(
        self,
        candles: np.ndarray,
        regime_info: Dict
    ) -> Tuple[SignalType, SignalStrength, Dict]:
        """
        Generate mean-reversion signals

        Uses:
        - RSI for overbought/oversold
        - Bollinger Bands for price extremes
        - Stochastic for momentum
        - Volume divergence
        """
        close = candles[:, 2]

        # Calculate indicators
        rsi = ta.rsi(candles, period=14)

        bb = ta.bollinger_bands(candles, period=20, devup=2.0, devdn=2.0)
        bb_upper = bb.upperband
        bb_lower = bb.lowerband
        bb_middle = bb.middleband

        stoch_k, stoch_d = ta.stoch(candles, fastk_period=14, slowk_period=3, slowd_period=3)

        # Calculate Bollinger Band width
        bb_width = (bb_upper - bb_lower) / bb_middle * 100

        # Mean reversion conditions
        # Long signal - oversold
        rsi_oversold = rsi < 30
        price_below_bb = close < bb_lower
        stoch_oversold = stoch_k < 20 and stoch_k > stoch_d  # Starting to turn up

        # Short signal - overbought
        rsi_overbought = rsi > 70
        price_above_bb = close > bb_upper
        stoch_overbought = stoch_k > 80 and stoch_k < stoch_d  # Starting to turn down

        details = {
            'method': 'mean_reversion',
            'rsi': rsi,
            'bb_width': bb_width,
            'stoch_k': stoch_k,
            'price_to_bb_upper': (close - bb_upper) / bb_upper * 100,
            'price_to_bb_lower': (close - bb_lower) / bb_lower * 100,
        }

        # Generate signal
        if rsi_oversold and price_below_bb:
            strength = SignalStrength.STRONG if stoch_oversold else SignalStrength.MEDIUM
            details['reason'] = 'oversold_reversal'
            return SignalType.LONG, strength, details

        elif rsi_overbought and price_above_bb:
            strength = SignalStrength.STRONG if stoch_overbought else SignalStrength.MEDIUM
            details['reason'] = 'overbought_reversal'
            return SignalType.SHORT, strength, details

        else:
            details['reason'] = 'no_reversal_signal'
            return SignalType.NEUTRAL, SignalStrength.WEAK, details

    def should_exit(
        self,
        candles: np.ndarray,
        position_type: str,
        entry_price: float,
        current_price: float,
        regime_info: Dict
    ) -> Tuple[bool, str]:
        """
        Check if position should be exited based on signal reversal

        Args:
            candles: OHLCV candles
            position_type: 'long' or 'short'
            entry_price: Entry price
            current_price: Current price
            regime_info: Market regime info

        Returns:
            Tuple of (should_exit, reason)
        """
        close = candles[:, 2]

        # Exit on regime change
        if position_type == 'long' and regime_info['primary_regime'].value == 'trending_down':
            return True, "regime_changed_to_downtrend"
        elif position_type == 'short' and regime_info['primary_regime'].value == 'trending_up':
            return True, "regime_changed_to_uptrend"

        # Exit on signal reversal
        signal, strength, details = self.generate_signal(candles, regime_info, 0)

        if position_type == 'long' and signal == SignalType.SHORT and strength.value >= 2:
            return True, "reversal_signal_short"
        elif position_type == 'short' and signal == SignalType.LONG and strength.value >= 2:
            return True, "reversal_signal_long"

        # Exit on mean reversion completion
        if regime_info['is_mean_reverting']:
            bb = ta.bollinger_bands(candles, period=20, devup=2.0, devdn=2.0)
            bb_middle = bb.middleband

            if position_type == 'long' and current_price >= bb_middle:
                return True, "mean_reversion_complete_long"
            elif position_type == 'short' and current_price <= bb_middle:
                return True, "mean_reversion_complete_short"

        return False, ""

    def get_signal_quality_score(self, signal_details: Dict) -> float:
        """
        Calculate quality score for signal (0-100)

        Higher score = better quality signal

        Args:
            signal_details: Signal details dictionary

        Returns:
            Quality score (0-100)
        """
        score = 50  # Base score

        # Boost for strong signals
        if signal_details.get('volume_surge'):
            score += 15

        # Boost for trend alignment
        method = signal_details.get('method')
        if method == 'trend_following':
            adx = signal_details.get('adx', 0)
            score += min(25, adx)  # Up to +25 for strong ADX
        elif method == 'mean_reversion':
            # Boost for extreme RSI
            rsi = signal_details.get('rsi', 50)
            if rsi < 25 or rsi > 75:
                score += 20
            elif rsi < 30 or rsi > 70:
                score += 10

        return min(100, max(0, score))
