"""
Intraday Crypto Trader - Adaptive Trading Strategy

A sophisticated, regime-adaptive trading strategy for cryptocurrency markets.

Architecture:
- Modular design with separation of concerns
- Regime detection for market adaptation
- Dynamic position sizing using Kelly Criterion
- Adaptive risk management
- Signal generation tailored to market regime
- Market microstructure monitoring
- Extreme event detection
- Circuit breaker safety mechanisms

Author: AI-Generated for Educational Purposes
License: MIT
"""

from jesse.strategies import Strategy
from jesse import utils
import jesse.indicators as ta

from .core import (
    RegimeDetector,
    AdaptivePositionSizer,
    DynamicRiskManager,
    SignalGenerator,
    SignalType,
    SignalStrength,
    RegimeTransitionDetector,
    LiquidityMonitor,
    ExtremeEventDetector,
    CircuitBreaker
)
from .config import StrategyConfig, get_default_config
from .indicators import AdaptiveIndicators


class IntradayCryptoTrader(Strategy):
    """
    Adaptive Intraday Cryptocurrency Trading Strategy

    This strategy adapts its behavior based on detected market regimes,
    using different indicators and approaches for trending vs mean-reverting markets.

    Key Features:
    - Market regime detection (trending, mean-reverting, high/low volatility)
    - Regime transition detection (Hamilton 1989)
    - Adaptive position sizing (Kelly Criterion, volatility-based)
    - Dynamic risk management (ATR-based stops, trailing stops)
    - Market microstructure monitoring (Kyle 1985, Amihud 2002)
    - Extreme event detection (Taleb 2007, Mandelbrot 1963)
    - Circuit breaker safety mechanisms
    - Walk-forward optimization ready
    """

    def __init__(self):
        super().__init__()

        # Initialize configuration
        self.config = get_default_config()

        # Initialize core components
        self.regime_detector = RegimeDetector(
            lookback_fast=self.config.regime_lookback_fast,
            lookback_slow=self.config.regime_lookback_slow
        )

        self.transition_detector = RegimeTransitionDetector(lookback_period=10)

        self.position_sizer = AdaptivePositionSizer(
            base_risk_pct=self.config.base_risk_pct,
            kelly_fraction=self.config.kelly_fraction,
            max_position_pct=self.config.max_position_pct,
            min_position_pct=self.config.min_position_pct
        )

        self.risk_manager = DynamicRiskManager(
            base_stop_loss_pct=self.config.base_stop_loss_pct,
            base_take_profit_pct=self.config.base_take_profit_pct,
            atr_multiplier=self.config.atr_multiplier,
            max_trade_duration_minutes=self.config.max_trade_duration_minutes,
            max_drawdown_pct=self.config.max_drawdown_pct
        )

        self.signal_generator = SignalGenerator()

        self.liquidity_monitor = LiquidityMonitor(
            min_volume_percentile=20,
            max_volume_spike=5.0,
            max_volatility_spike=3.0
        )

        self.extreme_event_detector = ExtremeEventDetector(
            sigma_threshold=4.0,
            flash_crash_threshold=0.05,
            volume_anomaly_threshold=10.0
        )

        self.circuit_breaker = CircuitBreaker(
            daily_loss_limit_pct=0.05,  # 5% max daily loss
            consecutive_loss_limit=5,
            rapid_drawdown_pct=0.03,
            cooldown_minutes=60
        )

        # State tracking
        self.current_regime = None
        self.entry_time = None
        self.last_regime_update = 0

    def hyperparameters(self):
        """
        Define hyperparameters for optimization

        These parameters can be optimized using Jesse's optimize feature
        """
        return [
            # Regime Detection
            {'name': 'regime_lookback_fast', 'type': int, 'min': 15, 'max': 30, 'default': 20},
            {'name': 'regime_lookback_slow', 'type': int, 'min': 40, 'max': 60, 'default': 50},

            # Position Sizing
            {'name': 'base_risk_pct', 'type': float, 'min': 0.01, 'max': 0.03, 'default': 0.02},
            {'name': 'kelly_fraction', 'type': float, 'min': 0.15, 'max': 0.35, 'default': 0.25},

            # Risk Management
            {'name': 'base_stop_loss_pct', 'type': float, 'min': 0.015, 'max': 0.03, 'default': 0.02},
            {'name': 'base_take_profit_pct', 'type': float, 'min': 0.03, 'max': 0.06, 'default': 0.04},
            {'name': 'atr_multiplier', 'type': float, 'min': 1.5, 'max': 3.0, 'default': 2.0},

            # Filters
            {'name': 'min_regime_confidence', 'type': float, 'min': 40.0, 'max': 70.0, 'default': 50.0},
            {'name': 'min_signal_strength', 'type': int, 'min': 1, 'max': 3, 'default': 2},
        ]

    def before(self):
        """
        Called before each candle execution

        Update all monitoring systems
        """
        # Update circuit breaker
        self.circuit_breaker.update(self.balance, self.time)

        # Update regime less frequently (every 5 candles) to save computation
        if self.index % 5 == 0 or self.current_regime is None:
            self.current_regime = self.regime_detector.detect_regime(self.candles)
            self.transition_detector.update(self.current_regime)
            self.last_regime_update = self.index

        # Update drawdown tracking
        self.risk_manager.update_drawdown(self.balance)

    def should_long(self) -> bool:
        """
        Determine if we should open a long position

        Returns:
            True if all conditions for long entry are met
        """
        # SAFETY CHECK 1: Circuit breaker
        breaker_status = self.circuit_breaker.check_breaker(self.balance, self.time)
        if breaker_status['should_halt']:
            return False

        # SAFETY CHECK 2: Extreme events
        is_extreme, event_details = self.extreme_event_detector.detect_extreme_event(self.candles)
        if is_extreme:
            # During extreme events, only allow if severity is low
            if event_details['severity'] > 40:
                return False

        # SAFETY CHECK 3: Market quality (liquidity)
        is_tradeable, quality_metrics = self.liquidity_monitor.check_market_quality(self.candles)
        if not is_tradeable:
            return False

        # SAFETY CHECK 4: Regime transition
        if self.transition_detector.should_avoid_new_positions():
            return False

        # Check if we should trade in current regime
        if not self.regime_detector.should_trade_in_regime(self.current_regime):
            return False

        # Check regime confidence (adjusted for transitions)
        transition_multiplier = self.transition_detector.get_confidence_multiplier()
        adjusted_confidence = self.current_regime['regime_confidence'] * transition_multiplier

        if adjusted_confidence < self.hp['min_regime_confidence']:
            return False

        # Check if we're in defensive mode (too much drawdown)
        if self.risk_manager.is_defensive_mode():
            # Only trade with very high confidence in defensive mode
            if adjusted_confidence < 70:
                return False

        # Generate signal
        signal, strength, details = self.signal_generator.generate_signal(
            self.candles,
            self.current_regime,
            self.time
        )

        # Check signal type and strength
        if signal != SignalType.LONG:
            return False

        if strength.value < self.hp['min_signal_strength']:
            return False

        # Additional filter: check volume if enabled
        if self.config.enable_volatility_filter:
            volume = self.candles[:, 5]
            volume_ma = ta.sma(volume, period=20)
            if self.volume < volume_ma * 0.5:  # Very low volume
                return False

        return True

    def should_short(self) -> bool:
        """
        Determine if we should open a short position

        Returns:
            True if all conditions for short entry are met
        """
        # SAFETY CHECK 1: Circuit breaker
        breaker_status = self.circuit_breaker.check_breaker(self.balance, self.time)
        if breaker_status['should_halt']:
            return False

        # SAFETY CHECK 2: Extreme events
        is_extreme, event_details = self.extreme_event_detector.detect_extreme_event(self.candles)
        if is_extreme:
            if event_details['severity'] > 40:
                return False

        # SAFETY CHECK 3: Market quality
        is_tradeable, quality_metrics = self.liquidity_monitor.check_market_quality(self.candles)
        if not is_tradeable:
            return False

        # SAFETY CHECK 4: Regime transition
        if self.transition_detector.should_avoid_new_positions():
            return False

        # Check if we should trade in current regime
        if not self.regime_detector.should_trade_in_regime(self.current_regime):
            return False

        # Check regime confidence (adjusted for transitions)
        transition_multiplier = self.transition_detector.get_confidence_multiplier()
        adjusted_confidence = self.current_regime['regime_confidence'] * transition_multiplier

        if adjusted_confidence < self.hp['min_regime_confidence']:
            return False

        # Check if we're in defensive mode
        if self.risk_manager.is_defensive_mode():
            if adjusted_confidence < 70:
                return False

        # Generate signal
        signal, strength, details = self.signal_generator.generate_signal(
            self.candles,
            self.current_regime,
            self.time
        )

        # Check signal type and strength
        if signal != SignalType.SHORT:
            return False

        if strength.value < self.hp['min_signal_strength']:
            return False

        # Additional filter: check volume
        if self.config.enable_volatility_filter:
            volume = self.candles[:, 5]
            volume_ma = ta.sma(volume, period=20)
            if self.volume < volume_ma * 0.5:
                return False

        return True

    def go_long(self):
        """
        Execute long position entry

        Calculates adaptive position size and risk levels
        """
        # Calculate base position size
        position_size = self.position_sizer.calculate_position_size(
            balance=self.balance,
            current_price=self.price,
            candles=self.candles,
            regime_info=self.current_regime,
            fee_rate=self.fee_rate
        )

        # Apply multiple safety multipliers
        # 1. Drawdown protection
        risk_multiplier = self.risk_manager.get_risk_adjusted_multiplier()
        position_size *= risk_multiplier

        # 2. Liquidity adjustment
        _, quality_metrics = self.liquidity_monitor.check_market_quality(self.candles)
        liquidity_mult = self.liquidity_monitor.calculate_size_adjustment(quality_metrics)
        position_size *= liquidity_mult

        # 3. Extreme event protection
        _, event_details = self.extreme_event_detector.detect_extreme_event(self.candles)
        extreme_mult = self.extreme_event_detector.get_risk_multiplier(event_details)
        position_size *= extreme_mult

        # 4. Transition adjustment
        transition_info = self.transition_detector.detect_transition()
        if transition_info['is_transitioning']:
            if transition_info['transition_probability'] > 60:
                position_size *= 0.5  # Halve size during transitions

        # Convert to quantity
        qty = utils.size_to_qty(position_size, self.price, fee_rate=self.fee_rate)

        # Entry order (market order for intraday)
        self.buy = qty, self.price

        # Calculate dynamic stop loss
        stop_price = self.risk_manager.calculate_stop_loss(
            entry_price=self.price,
            is_long=True,
            candles=self.candles,
            regime_info=self.current_regime
        )
        self.stop_loss = qty, stop_price

        # Calculate dynamic take profit
        tp_price = self.risk_manager.calculate_take_profit(
            entry_price=self.price,
            is_long=True,
            candles=self.candles,
            regime_info=self.current_regime
        )
        self.take_profit = qty, tp_price

        # Store entry time
        self.entry_time = self.time

    def go_short(self):
        """
        Execute short position entry

        Calculates adaptive position size and risk levels
        """
        # Calculate base position size
        position_size = self.position_sizer.calculate_position_size(
            balance=self.balance,
            current_price=self.price,
            candles=self.candles,
            regime_info=self.current_regime,
            fee_rate=self.fee_rate
        )

        # Apply multiple safety multipliers
        risk_multiplier = self.risk_manager.get_risk_adjusted_multiplier()
        position_size *= risk_multiplier

        _, quality_metrics = self.liquidity_monitor.check_market_quality(self.candles)
        liquidity_mult = self.liquidity_monitor.calculate_size_adjustment(quality_metrics)
        position_size *= liquidity_mult

        _, event_details = self.extreme_event_detector.detect_extreme_event(self.candles)
        extreme_mult = self.extreme_event_detector.get_risk_multiplier(event_details)
        position_size *= extreme_mult

        transition_info = self.transition_detector.detect_transition()
        if transition_info['is_transitioning']:
            if transition_info['transition_probability'] > 60:
                position_size *= 0.5

        # Convert to quantity
        qty = utils.size_to_qty(position_size, self.price, fee_rate=self.fee_rate)

        # Entry order (market order for intraday)
        self.sell = qty, self.price

        # Calculate dynamic stop loss
        stop_price = self.risk_manager.calculate_stop_loss(
            entry_price=self.price,
            is_long=False,
            candles=self.candles,
            regime_info=self.current_regime
        )
        self.stop_loss = qty, stop_price

        # Calculate dynamic take profit
        tp_price = self.risk_manager.calculate_take_profit(
            entry_price=self.price,
            is_long=False,
            candles=self.candles,
            regime_info=self.current_regime
        )
        self.take_profit = qty, tp_price

        # Store entry time
        self.entry_time = self.time

    def update_position(self):
        """
        Called every candle while position is open

        Implements:
        - Emergency exit on extreme events
        - Trailing stop
        - Time-based exit
        - Signal reversal exit
        - Regime change exit
        """
        if self.position.is_close:
            return

        # CRITICAL: Check for extreme events requiring emergency exit
        _, event_details = self.extreme_event_detector.detect_extreme_event(self.candles)
        if self.extreme_event_detector.should_emergency_exit(event_details):
            self.liquidate()
            self.log(f"EMERGENCY EXIT: Extreme event detected - {event_details['recommended_action']}", log_type='info')
            return

        # Check circuit breaker
        breaker_status = self.circuit_breaker.check_breaker(self.balance, self.time)
        if breaker_status['should_halt']:
            self.liquidate()
            self.log(f"Circuit breaker triggered: {breaker_status['reason']}", log_type='info')
            return

        # Update trailing stop
        new_stop = self.risk_manager.calculate_trailing_stop(
            entry_price=self.position.entry_price,
            current_price=self.price,
            current_stop=self.average_stop_loss if self.stop_loss is not None else self.position.entry_price,
            is_long=self.is_long,
            candles=self.candles
        )

        if new_stop is not None:
            self.stop_loss = abs(self.position.qty), new_stop

        # Check force close conditions
        should_close, reason = self.risk_manager.should_force_close(
            entry_time=self.entry_time,
            current_time=self.time,
            position_pnl_pct=self.position.pnl_percentage
        )

        if should_close:
            self.liquidate()
            self.log(f"Force close: {reason}", log_type='info')
            return

        # Check signal reversal
        position_type = 'long' if self.is_long else 'short'
        should_exit, exit_reason = self.signal_generator.should_exit(
            candles=self.candles,
            position_type=position_type,
            entry_price=self.position.entry_price,
            current_price=self.price,
            regime_info=self.current_regime
        )

        if should_exit:
            self.liquidate()
            self.log(f"Signal exit: {exit_reason}", log_type='info')

    def on_close_position(self, order):
        """
        Called when position is closed

        Update systems with trade results
        """
        if self.trade:
            # Update position sizer with trade result
            self.position_sizer.update_trade_history(
                trade_pnl=self.trade.pnl,
                trade_pnl_pct=self.trade.pnl_percentage
            )

            # Update circuit breaker
            is_win = self.trade.pnl > 0
            self.circuit_breaker.record_trade_result(is_win)

            # Log trade
            self.log(
                f"Trade closed: PNL={self.trade.pnl:.2f} ({self.trade.pnl_percentage:.2f}%), "
                f"Duration={self.trade.holding_period} minutes",
                log_type='info'
            )

    def should_cancel_entry(self) -> bool:
        """
        Whether to cancel pending entry orders

        Cancel if:
        - New candle formed
        - Regime changed significantly
        - Extreme event detected
        - Circuit breaker active
        """
        # Check circuit breaker
        breaker_status = self.circuit_breaker.check_breaker(self.balance, self.time)
        if breaker_status['should_halt']:
            return True

        # Check extreme events
        is_extreme, _ = self.extreme_event_detector.detect_extreme_event(self.candles)
        if is_extreme:
            return True

        return True

    def watch_list(self):
        """
        Values to display in Jesse's debug mode and charts

        Returns list of key metrics for monitoring
        """
        if self.current_regime is None:
            return []

        # Get statistics from all systems
        ps_stats = self.position_sizer.get_statistics()
        rm_stats = self.risk_manager.get_statistics()
        transition_stats = self.transition_detector.get_statistics()
        liquidity_stats = self.liquidity_monitor.get_statistics(self.candles)
        extreme_stats = self.extreme_event_detector.get_statistics(self.candles)
        breaker_stats = self.circuit_breaker.get_statistics(self.balance, self.time)

        return [
            # Regime Information
            {'key': 'Regime', 'value': self.current_regime['primary_regime'].value},
            {'key': 'Volatility', 'value': self.current_regime['volatility_regime']},
            {'key': 'Trend Str', 'value': round(self.current_regime['trend_strength'], 1)},
            {'key': 'Confidence', 'value': round(self.current_regime['regime_confidence'], 1)},

            # Transition State
            {'key': 'Transitioning', 'value': 'YES' if transition_stats['is_transitioning'] else 'NO'},
            {'key': 'Trans Prob', 'value': round(transition_stats['transition_probability'], 1)},

            # Liquidity
            {'key': 'Liquidity', 'value': liquidity_stats['quality_rating'].upper()},
            {'key': 'Liq Score', 'value': round(liquidity_stats['liquidity_score'], 1)},

            # Extreme Events
            {'key': 'Extreme', 'value': 'YES' if extreme_stats['is_extreme_event'] else 'NO'},
            {'key': 'Severity', 'value': round(extreme_stats['severity'], 1) if extreme_stats['is_extreme_event'] else 0},

            # Circuit Breaker
            {'key': 'Circuit', 'value': 'ACTIVE' if breaker_stats['is_active'] else 'OK'},
            {'key': 'Consec Loss', 'value': breaker_stats['consecutive_losses']},

            # Position Sizing
            {'key': 'Win Rate', 'value': round(ps_stats['win_rate'] * 100, 1)},
            {'key': 'Trades', 'value': ps_stats['total_trades']},

            # Risk Management
            {'key': 'DD %', 'value': round(rm_stats['current_drawdown_pct'], 2)},
            {'key': 'Defensive', 'value': 'YES' if rm_stats['defensive_mode'] else 'NO'},
        ]
