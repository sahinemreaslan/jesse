"""
Regime Transition Detection Module

Implements regime transition detection using Markov switching models approach.

This module detects when the market is transitioning between regimes,
which are often the riskiest periods for trading strategies.

References:
- Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary
  time series and the business cycle
- Ang, A., & Bekaert, G. (2002). Regime switches in interest rates
"""

from typing import Dict, List, Tuple
from collections import deque
import numpy as np

from .regime_detector import MarketRegime


class RegimeTransitionDetector:
    """
    Detects transitions between market regimes

    During regime transitions:
    - Market behavior is unstable
    - Traditional indicators give mixed signals
    - Risk is elevated
    - False breakouts are common

    Strategy should be more defensive during transitions.
    """

    def __init__(self, lookback_period: int = 10):
        """
        Initialize transition detector

        Args:
            lookback_period: Number of periods to track regime history
        """
        self.lookback_period = lookback_period
        self.regime_history: deque = deque(maxlen=lookback_period)
        self.confidence_history: deque = deque(maxlen=lookback_period)

    def update(self, regime_info: Dict):
        """
        Update regime history with latest detection

        Args:
            regime_info: Latest regime detection result
        """
        self.regime_history.append(regime_info['primary_regime'])
        self.confidence_history.append(regime_info['regime_confidence'])

    def detect_transition(self) -> Dict:
        """
        Detect if we're in a regime transition period

        Returns:
            Dictionary with transition information:
            - is_transitioning: bool
            - transition_probability: 0-100
            - regime_stability: 0-100 (higher = more stable)
            - recommended_action: str
        """
        if len(self.regime_history) < 3:
            return {
                'is_transitioning': False,
                'transition_probability': 0,
                'regime_stability': 50,
                'recommended_action': 'insufficient_data'
            }

        # Calculate regime stability
        stability = self._calculate_regime_stability()

        # Calculate transition probability
        transition_prob = self._calculate_transition_probability()

        # Determine if we're transitioning
        is_transitioning = (
            transition_prob > 60 or
            stability < 40 or
            self._has_recent_regime_flip()
        )

        # Recommended action
        if is_transitioning:
            if transition_prob > 80:
                action = 'no_new_positions'
            elif transition_prob > 60:
                action = 'reduce_size_50pct'
            else:
                action = 'increase_caution'
        else:
            action = 'normal_trading'

        return {
            'is_transitioning': is_transitioning,
            'transition_probability': transition_prob,
            'regime_stability': stability,
            'recommended_action': action,
        }

    def _calculate_regime_stability(self) -> float:
        """
        Calculate how stable the current regime is

        Uses two methods:
        1. Regime consistency (how often regime changes)
        2. Confidence stability (how stable is confidence)

        Returns:
            Stability score 0-100 (higher = more stable)
        """
        # Method 1: Regime consistency
        regime_changes = 0
        for i in range(1, len(self.regime_history)):
            if self.regime_history[i] != self.regime_history[i-1]:
                regime_changes += 1

        # Normalize: 0 changes = 100%, all changes = 0%
        max_possible_changes = len(self.regime_history) - 1
        if max_possible_changes > 0:
            regime_consistency = (1 - regime_changes / max_possible_changes) * 100
        else:
            regime_consistency = 100

        # Method 2: Confidence stability
        if len(self.confidence_history) > 0:
            conf_array = np.array(list(self.confidence_history))
            conf_std = np.std(conf_array)
            conf_mean = np.mean(conf_array)

            # Lower std deviation = more stable
            # Coefficient of variation
            if conf_mean > 0:
                cv = conf_std / conf_mean
                confidence_stability = max(0, 100 - (cv * 100))
            else:
                confidence_stability = 0
        else:
            confidence_stability = 50

        # Combine both methods
        stability = (regime_consistency * 0.6 + confidence_stability * 0.4)

        return stability

    def _calculate_transition_probability(self) -> float:
        """
        Calculate probability that we're transitioning between regimes

        Based on:
        1. Recent regime changes
        2. Declining confidence
        3. Confidence volatility

        Returns:
            Transition probability 0-100
        """
        if len(self.regime_history) < 3:
            return 0

        prob = 0

        # Check 1: Recent regime change (last 3 periods)
        recent_regimes = list(self.regime_history)[-3:]
        unique_recent = len(set(recent_regimes))

        if unique_recent == 3:  # All different
            prob += 40
        elif unique_recent == 2:  # Changed once
            prob += 20

        # Check 2: Declining confidence trend
        if len(self.confidence_history) >= 3:
            recent_conf = list(self.confidence_history)[-3:]

            # Is confidence declining?
            is_declining = (recent_conf[-1] < recent_conf[-2] < recent_conf[-3])

            if is_declining:
                prob += 30
            elif recent_conf[-1] < 50:  # Low confidence
                prob += 15

        # Check 3: Confidence volatility
        if len(self.confidence_history) >= 5:
            conf_array = np.array(list(self.confidence_history)[-5:])
            conf_std = np.std(conf_array)

            # High volatility in confidence = likely transitioning
            if conf_std > 20:
                prob += 30
            elif conf_std > 10:
                prob += 15

        return min(100, prob)

    def _has_recent_regime_flip(self) -> bool:
        """
        Check if regime flipped in last 2-3 periods

        A "flip" is a change followed by a change back:
        TRENDING_UP -> MEAN_REVERTING -> TRENDING_UP

        This indicates instability.
        """
        if len(self.regime_history) < 3:
            return False

        recent = list(self.regime_history)[-3:]

        # Check for flip pattern
        if recent[0] == recent[2] and recent[0] != recent[1]:
            return True

        return False

    def get_confidence_multiplier(self) -> float:
        """
        Get multiplier for signal confidence based on transition state

        During transitions, reduce confidence in signals

        Returns:
            Multiplier 0.5-1.0
        """
        transition_info = self.detect_transition()

        if transition_info['is_transitioning']:
            transition_prob = transition_info['transition_probability']

            # Higher transition probability = lower multiplier
            # 60% prob -> 0.85x, 80% prob -> 0.65x, 100% prob -> 0.5x
            multiplier = 1.0 - (transition_prob / 100) * 0.5
            return max(0.5, multiplier)

        return 1.0

    def should_avoid_new_positions(self) -> bool:
        """
        Determine if new positions should be avoided

        Returns:
            True if market conditions suggest avoiding new trades
        """
        transition_info = self.detect_transition()

        return (
            transition_info['is_transitioning'] and
            transition_info['transition_probability'] > 75
        )

    def get_statistics(self) -> Dict:
        """Get current transition detector statistics"""
        transition_info = self.detect_transition()

        return {
            'is_transitioning': transition_info['is_transitioning'],
            'transition_probability': transition_info['transition_probability'],
            'regime_stability': transition_info['regime_stability'],
            'confidence_multiplier': self.get_confidence_multiplier(),
            'regime_changes_recent': self._count_recent_changes(),
        }

    def _count_recent_changes(self) -> int:
        """Count regime changes in recent history"""
        if len(self.regime_history) < 2:
            return 0

        changes = 0
        for i in range(1, len(self.regime_history)):
            if self.regime_history[i] != self.regime_history[i-1]:
                changes += 1

        return changes
