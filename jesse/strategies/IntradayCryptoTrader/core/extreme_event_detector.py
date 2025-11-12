"""
Extreme Event Detection Module

Detects extreme market events (black swans, flash crashes, anomalies)
that require immediate defensive action.

Markets occasionally experience extreme events that fall outside normal
statistical distributions. Traditional models assume normal distributions,
but real markets have "fat tails" - extreme events happen more often
than normal distribution predicts.

References:
- Mandelbrot, B. (1963). The variation of certain speculative prices
- Taleb, N. N. (2007). The Black Swan: The Impact of the Highly Improbable
- Cont, R. (2001). Empirical properties of asset returns: Stylized facts and statistical issues
"""

from typing import Dict, Tuple
import numpy as np
import jesse.indicators as ta


class ExtremeEventDetector:
    """
    Detects extreme market events requiring defensive action

    Monitors for:
    - Black swan events (extreme price moves)
    - Flash crashes
    - Volume anomalies
    - Volatility explosions
    - Fat tail events
    """

    def __init__(
        self,
        sigma_threshold: float = 4.0,  # 4-sigma events
        flash_crash_threshold: float = 0.05,  # 5% single candle drop
        volume_anomaly_threshold: float = 10.0,  # 10x volume
        lookback_period: int = 100
    ):
        """
        Initialize extreme event detector

        Args:
            sigma_threshold: Number of standard deviations for extreme event
            flash_crash_threshold: Percentage drop for flash crash detection
            volume_anomaly_threshold: Volume multiplier for anomaly
            lookback_period: Historical lookback for statistical analysis
        """
        self.sigma_threshold = sigma_threshold
        self.flash_crash_threshold = flash_crash_threshold
        self.volume_anomaly_threshold = volume_anomaly_threshold
        self.lookback_period = lookback_period

    def detect_extreme_event(self, candles: np.ndarray) -> Tuple[bool, Dict]:
        """
        Detect if an extreme event is occurring

        Args:
            candles: OHLCV candles

        Returns:
            Tuple of (is_extreme_event, event_details)
        """
        close = candles[:, 2]
        high = candles[:, 3]
        low = candles[:, 4]
        volume = candles[:, 5]

        # Multiple detection methods
        black_swan = self._detect_black_swan(close)
        flash_crash = self._detect_flash_crash(high, low, close)
        volume_anomaly = self._detect_volume_anomaly(volume)
        volatility_explosion = self._detect_volatility_explosion(candles)
        gap_event = self._detect_gap_event(close, high, low)

        # Any extreme event triggers defensive mode
        is_extreme = any([
            black_swan['is_detected'],
            flash_crash['is_detected'],
            volume_anomaly['is_detected'],
            volatility_explosion['is_detected'],
            gap_event['is_detected']
        ])

        # Calculate severity
        severity = self._calculate_severity(
            black_swan, flash_crash, volume_anomaly,
            volatility_explosion, gap_event
        )

        event_details = {
            'is_extreme_event': is_extreme,
            'severity': severity,  # 0-100
            'black_swan': black_swan,
            'flash_crash': flash_crash,
            'volume_anomaly': volume_anomaly,
            'volatility_explosion': volatility_explosion,
            'gap_event': gap_event,
            'recommended_action': self._get_recommended_action(severity, is_extreme)
        }

        return is_extreme, event_details

    def _detect_black_swan(self, close: np.ndarray) -> Dict:
        """
        Detect black swan events using fat-tail analysis

        Black swans are events > 4 sigma (assuming normal distribution)
        In reality, they happen more often than normal distribution predicts
        """
        if len(close) < self.lookback_period:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        # Calculate returns
        returns = np.diff(close[-self.lookback_period:]) / close[-self.lookback_period-1:-1]

        if len(returns) == 0:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        # Statistical parameters
        mean_return = np.mean(returns)
        std_return = np.std(returns)

        if std_return == 0:
            return {'is_detected': False, 'reason': 'zero_volatility'}

        # Current return
        current_return = returns[-1]

        # Z-score (number of standard deviations from mean)
        z_score = (current_return - mean_return) / std_return

        # Black swan if beyond threshold
        is_black_swan = abs(z_score) > self.sigma_threshold

        return {
            'is_detected': is_black_swan,
            'z_score': z_score,
            'current_return_pct': current_return * 100,
            'sigma_threshold': self.sigma_threshold,
            'severity': min(100, abs(z_score) / self.sigma_threshold * 100)
        }

    def _detect_flash_crash(
        self,
        high: np.ndarray,
        low: np.ndarray,
        close: np.ndarray
    ) -> Dict:
        """
        Detect flash crashes (sudden extreme drops)

        Flash crash characteristics:
        - Large intra-candle range
        - Significant drop from open/high
        - Often recovers partially
        """
        if len(close) < 2:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        current_high = high[-1]
        current_low = low[-1]
        current_close = close[-1]
        prev_close = close[-2]

        # Intra-candle drop
        intra_drop = (current_high - current_low) / current_high

        # Close-to-close drop
        c2c_drop = (prev_close - current_close) / prev_close

        # High-to-low extreme range
        extreme_range = intra_drop > 0.10  # 10% intra-candle

        # Sudden drop
        sudden_drop = c2c_drop > self.flash_crash_threshold

        is_flash_crash = extreme_range or sudden_drop

        return {
            'is_detected': is_flash_crash,
            'intra_drop_pct': intra_drop * 100,
            'c2c_drop_pct': c2c_drop * 100,
            'severity': max(intra_drop, c2c_drop) * 100
        }

    def _detect_volume_anomaly(self, volume: np.ndarray) -> Dict:
        """
        Detect extreme volume anomalies

        Extreme volume can indicate:
        - Manipulation
        - Panic selling/buying
        - Large institutional orders
        - Exchange issues
        """
        if len(volume) < 20:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        recent_volume = volume[-20:-1]  # Exclude current
        current_volume = volume[-1]

        avg_volume = np.mean(recent_volume)

        if avg_volume == 0:
            return {'is_detected': False, 'reason': 'zero_volume'}

        volume_ratio = current_volume / avg_volume

        is_anomaly = volume_ratio > self.volume_anomaly_threshold

        return {
            'is_detected': is_anomaly,
            'volume_ratio': volume_ratio,
            'threshold': self.volume_anomaly_threshold,
            'severity': min(100, (volume_ratio / self.volume_anomaly_threshold) * 50)
        }

    def _detect_volatility_explosion(self, candles: np.ndarray) -> Dict:
        """
        Detect sudden volatility explosions

        Volatility regime shifts can indicate market stress
        """
        if len(candles) < 30:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        # ATR for volatility
        atr = ta.atr(candles, period=14)
        close = candles[:, 2]

        # ATR percentage
        atr_pct = (atr / close) * 100

        # Historical ATR
        atr_history = []
        for i in range(max(30, len(candles) - 100), len(candles) - 1):
            if i >= 14:
                window = candles[i-14:i]
                hist_atr = ta.atr(window, period=14)
                hist_atr_pct = (hist_atr / window[-1, 2]) * 100
                atr_history.append(hist_atr_pct)

        if len(atr_history) == 0:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        atr_history = np.array(atr_history)
        median_atr = np.median(atr_history)
        std_atr = np.std(atr_history)

        if std_atr == 0:
            return {'is_detected': False, 'reason': 'zero_volatility'}

        # Z-score for volatility
        z_score = (atr_pct - median_atr) / std_atr

        # Explosion if > 3 sigma
        is_explosion = z_score > 3.0

        return {
            'is_detected': is_explosion,
            'volatility_z_score': z_score,
            'current_atr_pct': atr_pct,
            'median_atr_pct': median_atr,
            'severity': min(100, (z_score / 3.0) * 50)
        }

    def _detect_gap_event(
        self,
        close: np.ndarray,
        high: np.ndarray,
        low: np.ndarray
    ) -> Dict:
        """
        Detect gap events (price gaps between candles)

        Gaps can indicate:
        - News events
        - Exchange outages
        - Liquidity problems
        """
        if len(close) < 2:
            return {'is_detected': False, 'reason': 'insufficient_data'}

        prev_close = close[-2]
        current_high = high[-1]
        current_low = low[-1]

        # Gap up: current low > previous close
        gap_up = (current_low - prev_close) / prev_close
        is_gap_up = gap_up > 0.02  # 2% gap

        # Gap down: current high < previous close
        gap_down = (prev_close - current_high) / prev_close
        is_gap_down = gap_down > 0.02  # 2% gap

        is_gap = is_gap_up or is_gap_down

        return {
            'is_detected': is_gap,
            'gap_up_pct': gap_up * 100 if is_gap_up else 0,
            'gap_down_pct': gap_down * 100 if is_gap_down else 0,
            'severity': max(gap_up, gap_down) * 100
        }

    def _calculate_severity(
        self,
        black_swan: Dict,
        flash_crash: Dict,
        volume_anomaly: Dict,
        volatility_explosion: Dict,
        gap_event: Dict
    ) -> float:
        """
        Calculate overall event severity (0-100)

        Combines all event types
        """
        severities = []

        if black_swan['is_detected']:
            severities.append(black_swan.get('severity', 0))
        if flash_crash['is_detected']:
            severities.append(flash_crash.get('severity', 0))
        if volume_anomaly['is_detected']:
            severities.append(volume_anomaly.get('severity', 0))
        if volatility_explosion['is_detected']:
            severities.append(volatility_explosion.get('severity', 0))
        if gap_event['is_detected']:
            severities.append(gap_event.get('severity', 0))

        if len(severities) == 0:
            return 0

        # Use maximum severity (worst case)
        return max(severities)

    def _get_recommended_action(self, severity: float, is_extreme: bool) -> str:
        """
        Get recommended action based on event severity

        Returns: Action recommendation string
        """
        if not is_extreme:
            return 'normal_trading'

        if severity > 80:
            return 'emergency_exit_all'
        elif severity > 60:
            return 'close_all_positions'
        elif severity > 40:
            return 'no_new_positions'
        else:
            return 'reduce_exposure'

    def should_emergency_exit(self, event_details: Dict) -> bool:
        """
        Determine if emergency exit is required

        Args:
            event_details: Output from detect_extreme_event()

        Returns:
            True if immediate exit required
        """
        return (
            event_details['is_extreme_event'] and
            event_details['severity'] > 70
        )

    def get_risk_multiplier(self, event_details: Dict) -> float:
        """
        Get risk multiplier during extreme events

        During extreme events, drastically reduce position sizes

        Args:
            event_details: Output from detect_extreme_event()

        Returns:
            Multiplier 0.0-1.0
        """
        if not event_details['is_extreme_event']:
            return 1.0

        severity = event_details['severity']

        # Higher severity = lower multiplier
        if severity > 80:
            return 0.0  # No new positions
        elif severity > 60:
            return 0.2
        elif severity > 40:
            return 0.5
        else:
            return 0.7

    def get_statistics(self, candles: np.ndarray) -> Dict:
        """Get current extreme event statistics"""
        is_extreme, event_details = self.detect_extreme_event(candles)

        return {
            'is_extreme_event': is_extreme,
            'severity': event_details['severity'],
            'recommended_action': event_details['recommended_action'],
            'risk_multiplier': self.get_risk_multiplier(event_details),
            'should_emergency_exit': self.should_emergency_exit(event_details),
        }
