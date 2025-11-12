"""
Adaptive Position Sizing Module

Implements dynamic position sizing based on:
- Kelly Criterion (with fractional Kelly for safety)
- Volatility-based sizing (ATR)
- Market regime adjustments
- Risk parity principles

References:
- Kelly, J. L. (1956). A new interpretation of information rate
- Thorp, E. O. (2008). The Kelly criterion in blackjack sports betting and the stock market
"""

from typing import Dict
import numpy as np
import jesse.indicators as ta


class AdaptivePositionSizer:
    """
    Calculates optimal position size based on multiple factors

    This is crucial for long-term profitability and drawdown control.
    """

    def __init__(
        self,
        base_risk_pct: float = 0.02,
        kelly_fraction: float = 0.25,
        max_position_pct: float = 0.20,
        min_position_pct: float = 0.02
    ):
        """
        Initialize position sizer

        Args:
            base_risk_pct: Base risk per trade (2% default)
            kelly_fraction: Fraction of Kelly to use (0.25 = 1/4 Kelly, conservative)
            max_position_pct: Maximum position size as % of capital
            min_position_pct: Minimum position size as % of capital
        """
        self.base_risk_pct = base_risk_pct
        self.kelly_fraction = kelly_fraction
        self.max_position_pct = max_position_pct
        self.min_position_pct = min_position_pct

        # Track trade history for Kelly calculation
        self.trade_history = {
            'wins': [],
            'losses': [],
            'win_rate': 0.5,  # Start neutral
            'avg_win': 0,
            'avg_loss': 0,
        }

    def calculate_position_size(
        self,
        balance: float,
        current_price: float,
        candles: np.ndarray,
        regime_info: Dict,
        fee_rate: float = 0.0004
    ) -> float:
        """
        Calculate optimal position size

        Args:
            balance: Available capital
            current_price: Current asset price
            candles: OHLCV candles for volatility calculation
            regime_info: Current market regime information
            fee_rate: Trading fee rate

        Returns:
            Position size in base currency
        """
        # 1. Calculate base position from risk percentage
        base_position = balance * self.base_risk_pct

        # 2. Calculate volatility-adjusted size
        volatility_multiplier = self._calculate_volatility_multiplier(candles)
        volatility_adjusted = base_position * volatility_multiplier

        # 3. Calculate Kelly-based size (if we have enough trade history)
        kelly_size = self._calculate_kelly_position(balance)

        # 4. Regime-adjusted size
        regime_multiplier = self._calculate_regime_multiplier(regime_info)

        # Combine all factors
        # Use weighted average: 40% volatility, 30% Kelly, 30% base
        if kelly_size > 0:
            final_size = (
                volatility_adjusted * 0.4 +
                kelly_size * 0.3 +
                base_position * 0.3
            ) * regime_multiplier
        else:
            # If no Kelly estimate yet, use volatility and base
            final_size = (
                volatility_adjusted * 0.6 +
                base_position * 0.4
            ) * regime_multiplier

        # Apply min/max constraints
        min_size = balance * self.min_position_pct
        max_size = balance * self.max_position_pct

        final_size = max(min_size, min(max_size, final_size))

        return final_size

    def _calculate_volatility_multiplier(self, candles: np.ndarray) -> float:
        """
        Calculate position size multiplier based on volatility

        Higher volatility = smaller position
        Lower volatility = larger position

        Uses ATR for volatility measurement
        """
        close = candles[:, 2]
        atr = ta.atr(candles, period=14)
        atr_pct = (atr / close) * 100

        # Historical volatility percentile
        atr_history = []
        for i in range(max(50, len(candles) - 100), len(candles)):
            if i >= 14:
                window = candles[i-14:i]
                hist_atr = ta.atr(window, period=14)
                hist_atr_pct = (hist_atr / window[-1, 2]) * 100
                atr_history.append(hist_atr_pct)

        if len(atr_history) > 0:
            atr_history = np.array(atr_history)
            median_volatility = np.median(atr_history)

            # Calculate multiplier
            # If current volatility is 2x median, reduce size by 50%
            # If current volatility is 0.5x median, increase size by 50%
            if median_volatility > 0:
                volatility_ratio = atr_pct / median_volatility
                multiplier = 1 / volatility_ratio
                # Clamp between 0.5 and 2.0
                multiplier = max(0.5, min(2.0, multiplier))
                return multiplier

        return 1.0  # Neutral multiplier if no history

    def _calculate_kelly_position(self, balance: float) -> float:
        """
        Calculate position size using Kelly Criterion

        Kelly % = W - [(1-W) / R]
        Where:
        W = Winning probability
        R = Win/Loss ratio

        We use fractional Kelly (typically 1/4 to 1/2) for safety
        """
        if len(self.trade_history['wins']) < 5:
            return 0  # Not enough data

        win_rate = self.trade_history['win_rate']
        avg_win = self.trade_history['avg_win']
        avg_loss = abs(self.trade_history['avg_loss'])

        if avg_loss == 0:
            return 0

        win_loss_ratio = avg_win / avg_loss

        # Kelly formula
        kelly_pct = win_rate - ((1 - win_rate) / win_loss_ratio)

        # Apply fractional Kelly
        kelly_pct = kelly_pct * self.kelly_fraction

        # Kelly can be negative (don't trade) or > 1 (too aggressive)
        kelly_pct = max(0, min(0.5, kelly_pct))

        return balance * kelly_pct

    def _calculate_regime_multiplier(self, regime_info: Dict) -> float:
        """
        Adjust position size based on market regime

        Args:
            regime_info: Market regime information

        Returns:
            Multiplier for position size (0.5 to 1.5)
        """
        multiplier = 1.0

        # Reduce size in high volatility
        if regime_info['volatility_regime'] == 'high':
            multiplier *= 0.7
        elif regime_info['volatility_regime'] == 'low':
            multiplier *= 1.2

        # Adjust based on regime confidence
        confidence = regime_info['regime_confidence']
        if confidence > 80:
            multiplier *= 1.2
        elif confidence < 50:
            multiplier *= 0.7

        # Adjust based on regime type
        if regime_info['is_trending'] and regime_info['trend_strength'] > 70:
            multiplier *= 1.1  # Slightly larger positions in strong trends
        elif regime_info['is_mean_reverting']:
            multiplier *= 0.9  # Smaller positions in mean-reverting markets

        # Ensure multiplier is within reasonable bounds
        return max(0.5, min(1.5, multiplier))

    def update_trade_history(self, trade_pnl: float, trade_pnl_pct: float):
        """
        Update trade history for Kelly calculation

        Args:
            trade_pnl: Trade profit/loss in currency
            trade_pnl_pct: Trade profit/loss in percentage
        """
        if trade_pnl > 0:
            self.trade_history['wins'].append(trade_pnl_pct)
        else:
            self.trade_history['losses'].append(trade_pnl_pct)

        # Keep only recent trades (last 50)
        self.trade_history['wins'] = self.trade_history['wins'][-50:]
        self.trade_history['losses'] = self.trade_history['losses'][-50:]

        # Recalculate statistics
        total_trades = len(self.trade_history['wins']) + len(self.trade_history['losses'])
        if total_trades > 0:
            self.trade_history['win_rate'] = len(self.trade_history['wins']) / total_trades

            if len(self.trade_history['wins']) > 0:
                self.trade_history['avg_win'] = np.mean(self.trade_history['wins'])
            else:
                self.trade_history['avg_win'] = 0

            if len(self.trade_history['losses']) > 0:
                self.trade_history['avg_loss'] = np.mean(self.trade_history['losses'])
            else:
                self.trade_history['avg_loss'] = 0

    def get_statistics(self) -> Dict:
        """Get current position sizing statistics"""
        return {
            'total_trades': len(self.trade_history['wins']) + len(self.trade_history['losses']),
            'win_rate': self.trade_history['win_rate'],
            'avg_win': self.trade_history['avg_win'],
            'avg_loss': self.trade_history['avg_loss'],
            'kelly_pct': self._calculate_kelly_position(100) / 100  # Normalized
        }
