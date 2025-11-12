"""
Market Microstructure & Liquidity Monitoring Module

Monitors market quality, liquidity, and trading conditions.

Poor liquidity periods are dangerous for execution:
- Wide bid-ask spreads
- High slippage
- Difficulty entering/exiting positions
- Potential for price manipulation

References:
- Kyle, A. S. (1985). Continuous auctions and insider trading
- Amihud, Y. (2002). Illiquidity and stock returns: Cross-section and time-series effects
- Hasbrouck, J. (2007). Empirical Market Microstructure
"""

from typing import Dict, Tuple
import numpy as np
import jesse.indicators as ta


class LiquidityMonitor:
    """
    Monitors market liquidity and microstructure conditions

    Uses multiple measures:
    - Volume analysis
    - Volatility-volume relationship
    - Amihud illiquidity ratio
    - Price impact estimation
    """

    def __init__(
        self,
        min_volume_percentile: float = 20,
        max_volume_spike: float = 5.0,
        max_volatility_spike: float = 3.0,
        volume_lookback: int = 20
    ):
        """
        Initialize liquidity monitor

        Args:
            min_volume_percentile: Minimum volume percentile to trade (20 = 20th percentile)
            max_volume_spike: Maximum volume spike multiplier (5.0 = 5x average)
            max_volatility_spike: Maximum volatility spike (3.0 = 3x average)
            volume_lookback: Lookback period for volume analysis
        """
        self.min_volume_percentile = min_volume_percentile
        self.max_volume_spike = max_volume_spike
        self.max_volatility_spike = max_volatility_spike
        self.volume_lookback = volume_lookback

    def check_market_quality(self, candles: np.ndarray) -> Tuple[bool, Dict]:
        """
        Check if market conditions are suitable for trading

        Args:
            candles: OHLCV candles

        Returns:
            Tuple of (is_tradeable, quality_metrics)
        """
        volume = candles[:, 5]
        close = candles[:, 2]

        # Calculate all metrics
        volume_quality = self._check_volume_quality(volume)
        volatility_quality = self._check_volatility_quality(candles)
        liquidity_score = self._calculate_liquidity_score(candles)
        spread_estimate = self._estimate_spread(candles)

        # Combine metrics
        is_tradeable = (
            volume_quality['is_acceptable'] and
            volatility_quality['is_acceptable'] and
            liquidity_score > 40 and
            spread_estimate < 0.5  # Max 0.5% spread estimate
        )

        quality_metrics = {
            'is_tradeable': is_tradeable,
            'liquidity_score': liquidity_score,
            'volume_quality': volume_quality,
            'volatility_quality': volatility_quality,
            'estimated_spread_pct': spread_estimate,
            'quality_rating': self._calculate_quality_rating(
                liquidity_score, volume_quality, volatility_quality
            )
        }

        return is_tradeable, quality_metrics

    def _check_volume_quality(self, volume: np.ndarray) -> Dict:
        """
        Check volume quality

        Identifies:
        - Volume droughts (low liquidity)
        - Volume spikes (potential manipulation)
        - Normal trading volume
        """
        if len(volume) < self.volume_lookback:
            return {
                'is_acceptable': False,
                'reason': 'insufficient_data',
                'current_percentile': 0
            }

        recent_volume = volume[-self.volume_lookback:]
        current_volume = volume[-1]

        # Calculate volume moving average
        volume_ma = np.mean(recent_volume)
        volume_std = np.std(recent_volume)

        # Check for volume drought
        if current_volume < volume_ma * 0.2:  # Less than 20% of average
            return {
                'is_acceptable': False,
                'reason': 'volume_drought',
                'volume_ratio': current_volume / volume_ma,
                'current_percentile': self._calculate_percentile(current_volume, recent_volume)
            }

        # Check for volume spike (potential manipulation or news)
        if current_volume > volume_ma * self.max_volume_spike:
            return {
                'is_acceptable': False,
                'reason': 'volume_spike',
                'volume_ratio': current_volume / volume_ma,
                'current_percentile': self._calculate_percentile(current_volume, recent_volume)
            }

        # Calculate percentile
        percentile = self._calculate_percentile(current_volume, recent_volume)

        # Check minimum percentile
        if percentile < self.min_volume_percentile:
            return {
                'is_acceptable': False,
                'reason': 'below_minimum_percentile',
                'current_percentile': percentile
            }

        return {
            'is_acceptable': True,
            'reason': 'normal',
            'volume_ratio': current_volume / volume_ma,
            'current_percentile': percentile
        }

    def _check_volatility_quality(self, candles: np.ndarray) -> Dict:
        """
        Check volatility conditions

        Extreme volatility can indicate:
        - News events
        - Market stress
        - Poor execution conditions
        """
        # ATR for volatility
        atr = ta.atr(candles, period=14)
        close = candles[:, 2]

        # ATR as percentage of price
        atr_pct = (atr / close) * 100

        # Historical ATR
        atr_history = []
        for i in range(max(50, len(candles) - 100), len(candles)):
            if i >= 14:
                window = candles[i-14:i]
                hist_atr = ta.atr(window, period=14)
                hist_atr_pct = (hist_atr / window[-1, 2]) * 100
                atr_history.append(hist_atr_pct)

        if len(atr_history) == 0:
            return {
                'is_acceptable': False,
                'reason': 'insufficient_data'
            }

        atr_history = np.array(atr_history)
        atr_ma = np.mean(atr_history)

        # Check for volatility spike
        if atr_pct > atr_ma * self.max_volatility_spike:
            return {
                'is_acceptable': False,
                'reason': 'volatility_spike',
                'volatility_ratio': atr_pct / atr_ma,
                'atr_pct': atr_pct
            }

        # Extremely low volatility (potential for sudden moves)
        if atr_pct < atr_ma * 0.3:
            return {
                'is_acceptable': False,
                'reason': 'extremely_low_volatility',
                'volatility_ratio': atr_pct / atr_ma,
                'atr_pct': atr_pct
            }

        return {
            'is_acceptable': True,
            'reason': 'normal',
            'volatility_ratio': atr_pct / atr_ma,
            'atr_pct': atr_pct
        }

    def _calculate_liquidity_score(self, candles: np.ndarray) -> float:
        """
        Calculate overall liquidity score using Amihud illiquidity ratio

        Amihud (2002) illiquidity ratio:
        ILLIQ = |Return| / Volume

        Lower is better (more liquid)

        We invert and normalize to get a liquidity score 0-100
        """
        close = candles[:, 2]
        volume = candles[:, 5]

        # Calculate returns
        returns = np.diff(close) / close[:-1]

        # Calculate Amihud ratio for recent periods
        lookback = min(20, len(returns))
        recent_returns = np.abs(returns[-lookback:])
        recent_volume = volume[-lookback-1:-1]  # Align with returns

        # Avoid division by zero
        illiquidity_ratios = []
        for i in range(len(recent_returns)):
            if recent_volume[i] > 0:
                illiq = recent_returns[i] / recent_volume[i]
                illiquidity_ratios.append(illiq)

        if len(illiquidity_ratios) == 0:
            return 50  # Neutral score

        # Average illiquidity
        avg_illiquidity = np.mean(illiquidity_ratios)

        # Convert to liquidity score (inverse)
        # Lower illiquidity = higher liquidity score
        # Use exponential scaling to map to 0-100
        # This is empirically calibrated for crypto markets
        liquidity_score = 100 * np.exp(-avg_illiquidity * 1e6)

        return min(100, max(0, liquidity_score))

    def _estimate_spread(self, candles: np.ndarray) -> float:
        """
        Estimate bid-ask spread from price action

        Uses high-low range as proxy for spread
        (actual spread data often not available in backtesting)

        Returns:
            Estimated spread as percentage
        """
        high = candles[:, 3]
        low = candles[:, 4]
        close = candles[:, 2]

        # Use recent candles
        recent_high = high[-10:]
        recent_low = low[-10:]
        recent_close = close[-10:]

        # Calculate average HL spread
        hl_spreads = (recent_high - recent_low) / recent_close * 100

        # Use median to avoid outliers
        estimated_spread = np.median(hl_spreads)

        return estimated_spread

    def _calculate_percentile(self, value: float, array: np.ndarray) -> float:
        """Calculate percentile of value in array"""
        if len(array) == 0:
            return 50

        percentile = (np.sum(array <= value) / len(array)) * 100
        return percentile

    def _calculate_quality_rating(
        self,
        liquidity_score: float,
        volume_quality: Dict,
        volatility_quality: Dict
    ) -> str:
        """
        Calculate overall market quality rating

        Returns: 'excellent', 'good', 'fair', 'poor'
        """
        # Start with liquidity score
        if liquidity_score > 80 and volume_quality['is_acceptable'] and volatility_quality['is_acceptable']:
            return 'excellent'
        elif liquidity_score > 60 and volume_quality['is_acceptable'] and volatility_quality['is_acceptable']:
            return 'good'
        elif liquidity_score > 40:
            return 'fair'
        else:
            return 'poor'

    def calculate_size_adjustment(self, quality_metrics: Dict) -> float:
        """
        Calculate position size adjustment based on liquidity

        Poor liquidity = smaller positions

        Args:
            quality_metrics: Output from check_market_quality()

        Returns:
            Size multiplier (0.5 to 1.0)
        """
        liquidity_score = quality_metrics['liquidity_score']
        quality_rating = quality_metrics['quality_rating']

        # Base multiplier from liquidity score
        if liquidity_score > 80:
            multiplier = 1.0
        elif liquidity_score > 60:
            multiplier = 0.9
        elif liquidity_score > 40:
            multiplier = 0.75
        else:
            multiplier = 0.5

        # Adjust for quality rating
        if quality_rating == 'poor':
            multiplier *= 0.7
        elif quality_rating == 'fair':
            multiplier *= 0.85

        return max(0.5, min(1.0, multiplier))

    def get_statistics(self, candles: np.ndarray) -> Dict:
        """Get current liquidity statistics"""
        is_tradeable, quality_metrics = self.check_market_quality(candles)

        return {
            'is_tradeable': is_tradeable,
            'liquidity_score': quality_metrics['liquidity_score'],
            'quality_rating': quality_metrics['quality_rating'],
            'estimated_spread_pct': quality_metrics['estimated_spread_pct'],
            'size_adjustment': self.calculate_size_adjustment(quality_metrics),
        }
