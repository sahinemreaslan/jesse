"""
Dynamic Risk Management Module

Implements adaptive risk management:
- Dynamic stop-loss based on volatility
- Trailing stop mechanisms
- Time-based stops
- Drawdown protection

References:
- Acar, E., & James, S. (1997). Maximum loss and maximum drawdown in financial markets
"""

from typing import Dict, Tuple, Optional
import numpy as np
import jesse.indicators as ta


class DynamicRiskManager:
    """
    Manages risk dynamically based on market conditions

    Adjusts stop-loss and take-profit levels based on:
    - Current volatility
    - Market regime
    - Trade duration
    - Portfolio drawdown
    """

    def __init__(
        self,
        base_stop_loss_pct: float = 0.02,
        base_take_profit_pct: float = 0.04,
        atr_multiplier: float = 2.0,
        max_trade_duration_minutes: int = 480,  # 8 hours
        max_drawdown_pct: float = 0.15  # 15%
    ):
        """
        Initialize risk manager

        Args:
            base_stop_loss_pct: Base stop loss percentage
            base_take_profit_pct: Base take profit percentage
            atr_multiplier: ATR multiplier for stop loss
            max_trade_duration_minutes: Maximum trade duration before force close
            max_drawdown_pct: Maximum allowed drawdown before defensive mode
        """
        self.base_stop_loss_pct = base_stop_loss_pct
        self.base_take_profit_pct = base_take_profit_pct
        self.atr_multiplier = atr_multiplier
        self.max_trade_duration_minutes = max_trade_duration_minutes
        self.max_drawdown_pct = max_drawdown_pct

        self.peak_balance = 0
        self.current_drawdown = 0

    def calculate_stop_loss(
        self,
        entry_price: float,
        is_long: bool,
        candles: np.ndarray,
        regime_info: Dict
    ) -> float:
        """
        Calculate dynamic stop loss price

        Uses ATR-based stop loss, adjusted for regime

        Args:
            entry_price: Entry price of the position
            is_long: True if long position
            candles: OHLCV candles
            regime_info: Market regime information

        Returns:
            Stop loss price
        """
        # Calculate ATR-based stop
        atr = ta.atr(candles, period=14)
        atr_stop_distance = atr * self.atr_multiplier

        # Adjust for regime
        if regime_info['volatility_regime'] == 'high':
            # Wider stop in high volatility
            atr_stop_distance *= 1.5
        elif regime_info['volatility_regime'] == 'low':
            # Tighter stop in low volatility
            atr_stop_distance *= 0.8

        # Calculate percentage-based stop
        pct_stop_distance = entry_price * self.base_stop_loss_pct

        # Use the wider of the two (more conservative)
        stop_distance = max(atr_stop_distance, pct_stop_distance)

        # Calculate stop price
        if is_long:
            stop_price = entry_price - stop_distance
        else:
            stop_price = entry_price + stop_distance

        return stop_price

    def calculate_take_profit(
        self,
        entry_price: float,
        is_long: bool,
        candles: np.ndarray,
        regime_info: Dict
    ) -> float:
        """
        Calculate dynamic take profit price

        Adjusts take profit based on regime and volatility

        Args:
            entry_price: Entry price of the position
            is_long: True if long position
            candles: OHLCV candles
            regime_info: Market regime information

        Returns:
            Take profit price
        """
        # Base take profit
        tp_distance = entry_price * self.base_take_profit_pct

        # Adjust for regime
        if regime_info['is_trending'] and regime_info['trend_strength'] > 70:
            # Wider TP in strong trends - let profits run
            tp_distance *= 1.5
        elif regime_info['is_mean_reverting']:
            # Tighter TP in mean-reverting markets
            tp_distance *= 0.8

        # Adjust for volatility
        if regime_info['volatility_regime'] == 'high':
            tp_distance *= 1.3  # Wider TP in high volatility
        elif regime_info['volatility_regime'] == 'low':
            tp_distance *= 0.9  # Tighter TP in low volatility

        # Calculate TP price
        if is_long:
            tp_price = entry_price + tp_distance
        else:
            tp_price = entry_price - tp_distance

        return tp_price

    def calculate_trailing_stop(
        self,
        entry_price: float,
        current_price: float,
        current_stop: float,
        is_long: bool,
        candles: np.ndarray
    ) -> Optional[float]:
        """
        Calculate trailing stop price

        Trails the stop once in profit by certain amount

        Args:
            entry_price: Entry price
            current_price: Current market price
            current_stop: Current stop loss price
            is_long: True if long position
            candles: OHLCV candles

        Returns:
            New stop price or None if no change
        """
        atr = ta.atr(candles, period=14)
        trailing_distance = atr * 1.5

        if is_long:
            # For long positions
            profit_pct = (current_price - entry_price) / entry_price

            # Start trailing after 2% profit
            if profit_pct > 0.02:
                new_stop = current_price - trailing_distance

                # Only move stop up, never down
                if new_stop > current_stop:
                    return new_stop
        else:
            # For short positions
            profit_pct = (entry_price - current_price) / entry_price

            # Start trailing after 2% profit
            if profit_pct > 0.02:
                new_stop = current_price + trailing_distance

                # Only move stop down, never up
                if new_stop < current_stop:
                    return new_stop

        return None

    def should_force_close(
        self,
        entry_time: int,
        current_time: int,
        position_pnl_pct: float
    ) -> Tuple[bool, str]:
        """
        Check if position should be force-closed

        Reasons:
        - Maximum trade duration exceeded
        - Drawdown protection triggered

        Args:
            entry_time: Position entry timestamp (milliseconds)
            current_time: Current timestamp (milliseconds)
            position_pnl_pct: Current position P&L percentage

        Returns:
            Tuple of (should_close, reason)
        """
        # Check trade duration
        duration_minutes = (current_time - entry_time) / 60000
        if duration_minutes > self.max_trade_duration_minutes:
            return True, "max_duration_exceeded"

        # Check if we're in drawdown protection mode
        if self.current_drawdown > self.max_drawdown_pct:
            # In drawdown protection, close losing trades quickly
            if position_pnl_pct < -0.01:  # -1%
                return True, "drawdown_protection"

        return False, ""

    def update_drawdown(self, current_balance: float):
        """
        Update drawdown tracking

        Args:
            current_balance: Current account balance
        """
        # Update peak
        if current_balance > self.peak_balance:
            self.peak_balance = current_balance

        # Calculate current drawdown
        if self.peak_balance > 0:
            self.current_drawdown = (self.peak_balance - current_balance) / self.peak_balance
        else:
            self.current_drawdown = 0

    def is_defensive_mode(self) -> bool:
        """
        Check if we should be in defensive trading mode

        Returns True if drawdown is significant
        """
        return self.current_drawdown > self.max_drawdown_pct * 0.5

    def get_risk_adjusted_multiplier(self) -> float:
        """
        Get risk adjustment multiplier based on current drawdown

        Returns multiplier for position sizing (0.5 to 1.0)
        """
        if self.current_drawdown > self.max_drawdown_pct:
            return 0.5  # Halve position sizes
        elif self.current_drawdown > self.max_drawdown_pct * 0.5:
            return 0.75  # Reduce position sizes by 25%
        else:
            return 1.0  # Normal position sizes

    def get_statistics(self) -> Dict:
        """Get current risk management statistics"""
        return {
            'peak_balance': self.peak_balance,
            'current_drawdown_pct': self.current_drawdown * 100,
            'defensive_mode': self.is_defensive_mode(),
            'risk_multiplier': self.get_risk_adjusted_multiplier(),
        }
