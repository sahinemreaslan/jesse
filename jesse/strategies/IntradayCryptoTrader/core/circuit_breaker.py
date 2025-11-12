"""
Circuit Breaker Module

Implements trading circuit breakers to prevent catastrophic losses.

Circuit breakers automatically halt trading when certain loss thresholds
are exceeded, similar to how stock exchanges halt trading during crashes.

This is a critical safety mechanism for automated trading systems.

References:
- Greenwald, B., & Stein, J. (1991). Transactional risk, market crashes, and the role of circuit breakers
- SEC (2010). Concept Release on Equity Market Structure
"""

from typing import Dict, Optional
from datetime import datetime, timedelta


class CircuitBreaker:
    """
    Circuit breaker for automated trading safety

    Monitors:
    - Daily loss limits
    - Consecutive loss limits
    - Rapid drawdown detection
    - Session-based limits
    """

    def __init__(
        self,
        daily_loss_limit_pct: float = 0.05,  # 5% max daily loss
        consecutive_loss_limit: int = 5,  # 5 consecutive losses
        rapid_drawdown_pct: float = 0.03,  # 3% loss in short time
        rapid_drawdown_minutes: int = 30,  # Within 30 minutes
        cooldown_minutes: int = 60  # 1 hour cooldown after trigger
    ):
        """
        Initialize circuit breaker

        Args:
            daily_loss_limit_pct: Maximum daily loss before halt (0.05 = 5%)
            consecutive_loss_limit: Maximum consecutive losses
            rapid_drawdown_pct: Maximum rapid drawdown (0.03 = 3%)
            rapid_drawdown_minutes: Time window for rapid drawdown
            cooldown_minutes: Cooldown period after circuit breaker triggers
        """
        self.daily_loss_limit_pct = daily_loss_limit_pct
        self.consecutive_loss_limit = consecutive_loss_limit
        self.rapid_drawdown_pct = rapid_drawdown_pct
        self.rapid_drawdown_minutes = rapid_drawdown_minutes
        self.cooldown_minutes = cooldown_minutes

        # State tracking
        self.session_start_balance = 0
        self.session_start_time = 0
        self.last_reset_time = 0

        self.consecutive_losses = 0
        self.is_active = False
        self.trigger_time = 0
        self.trigger_reason = None

        # Rapid drawdown tracking
        self.balance_history = []  # [(timestamp, balance), ...]
        self.max_balance_recent = 0

    def reset_session(self, current_balance: float, current_time: int):
        """
        Reset for new trading session (called daily)

        Args:
            current_balance: Current account balance
            current_time: Current timestamp (milliseconds)
        """
        self.session_start_balance = current_balance
        self.session_start_time = current_time
        self.last_reset_time = current_time

        self.consecutive_losses = 0
        self.balance_history = [(current_time, current_balance)]
        self.max_balance_recent = current_balance

        # Note: Don't reset is_active - cooldown must expire naturally

    def update(self, current_balance: float, current_time: int):
        """
        Update circuit breaker state

        Args:
            current_balance: Current account balance
            current_time: Current timestamp (milliseconds)
        """
        # Add to balance history
        self.balance_history.append((current_time, current_balance))

        # Update max balance
        if current_balance > self.max_balance_recent:
            self.max_balance_recent = current_balance

        # Clean old balance history (keep only recent)
        cutoff_time = current_time - (self.rapid_drawdown_minutes * 60 * 1000)
        self.balance_history = [
            (t, b) for t, b in self.balance_history if t > cutoff_time
        ]

        # Check if we should reset session (new day)
        if self._should_reset_session(current_time):
            self.reset_session(current_balance, current_time)

        # Check if cooldown has expired
        if self.is_active:
            if self._has_cooldown_expired(current_time):
                self._deactivate()

    def check_breaker(
        self,
        current_balance: float,
        current_time: int
    ) -> Dict:
        """
        Check if circuit breaker should trigger

        Args:
            current_balance: Current account balance
            current_time: Current timestamp (milliseconds)

        Returns:
            Dictionary with breaker status
        """
        # Already active - check cooldown
        if self.is_active:
            return {
                'should_halt': True,
                'is_active': True,
                'reason': self.trigger_reason,
                'cooldown_remaining_minutes': self._get_cooldown_remaining(current_time),
            }

        # Check all conditions
        daily_loss = self._check_daily_loss(current_balance)
        consecutive_loss = self._check_consecutive_loss()
        rapid_dd = self._check_rapid_drawdown(current_balance, current_time)

        # Trigger if any condition met
        if daily_loss['triggered']:
            self._activate('daily_loss_limit', current_time)
            return {
                'should_halt': True,
                'is_active': True,
                'reason': 'daily_loss_limit',
                'details': daily_loss,
            }

        if consecutive_loss['triggered']:
            self._activate('consecutive_losses', current_time)
            return {
                'should_halt': True,
                'is_active': True,
                'reason': 'consecutive_losses',
                'details': consecutive_loss,
            }

        if rapid_dd['triggered']:
            self._activate('rapid_drawdown', current_time)
            return {
                'should_halt': True,
                'is_active': True,
                'reason': 'rapid_drawdown',
                'details': rapid_dd,
            }

        # No trigger
        return {
            'should_halt': False,
            'is_active': False,
            'reason': None,
            'daily_loss_pct': daily_loss['current_loss_pct'],
            'consecutive_losses': consecutive_loss['count'],
            'rapid_dd_pct': rapid_dd['current_dd_pct'],
        }

    def _check_daily_loss(self, current_balance: float) -> Dict:
        """Check daily loss limit"""
        if self.session_start_balance == 0:
            return {'triggered': False, 'current_loss_pct': 0}

        loss = self.session_start_balance - current_balance
        loss_pct = loss / self.session_start_balance

        triggered = loss_pct > self.daily_loss_limit_pct

        return {
            'triggered': triggered,
            'current_loss_pct': loss_pct * 100,
            'limit_pct': self.daily_loss_limit_pct * 100,
            'loss_amount': loss,
        }

    def _check_consecutive_loss(self) -> Dict:
        """Check consecutive loss limit"""
        triggered = self.consecutive_losses >= self.consecutive_loss_limit

        return {
            'triggered': triggered,
            'count': self.consecutive_losses,
            'limit': self.consecutive_loss_limit,
        }

    def _check_rapid_drawdown(
        self,
        current_balance: float,
        current_time: int
    ) -> Dict:
        """Check rapid drawdown"""
        if len(self.balance_history) == 0:
            return {'triggered': False, 'current_dd_pct': 0}

        # Find max balance in recent history
        recent_max = max(b for t, b in self.balance_history)

        # Calculate drawdown from recent max
        if recent_max > 0:
            dd = (recent_max - current_balance) / recent_max
        else:
            dd = 0

        triggered = dd > self.rapid_drawdown_pct

        return {
            'triggered': triggered,
            'current_dd_pct': dd * 100,
            'limit_pct': self.rapid_drawdown_pct * 100,
            'recent_max': recent_max,
            'current_balance': current_balance,
        }

    def record_trade_result(self, is_win: bool):
        """
        Record trade result for consecutive loss tracking

        Args:
            is_win: True if trade was profitable
        """
        if is_win:
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1

    def _activate(self, reason: str, current_time: int):
        """Activate circuit breaker"""
        self.is_active = True
        self.trigger_time = current_time
        self.trigger_reason = reason

    def _deactivate(self):
        """Deactivate circuit breaker after cooldown"""
        self.is_active = False
        self.trigger_time = 0
        self.trigger_reason = None

    def _has_cooldown_expired(self, current_time: int) -> bool:
        """Check if cooldown period has expired"""
        if self.trigger_time == 0:
            return True

        elapsed_minutes = (current_time - self.trigger_time) / 60000
        return elapsed_minutes >= self.cooldown_minutes

    def _get_cooldown_remaining(self, current_time: int) -> float:
        """Get remaining cooldown time in minutes"""
        if self.trigger_time == 0:
            return 0

        elapsed_minutes = (current_time - self.trigger_time) / 60000
        remaining = self.cooldown_minutes - elapsed_minutes

        return max(0, remaining)

    def _should_reset_session(self, current_time: int) -> bool:
        """
        Check if we should reset session (new trading day)

        Simple implementation: reset every 24 hours
        """
        if self.last_reset_time == 0:
            return True

        elapsed_hours = (current_time - self.last_reset_time) / (60 * 60 * 1000)
        return elapsed_hours >= 24

    def force_reset(self, current_balance: float, current_time: int):
        """
        Force reset circuit breaker (manual override)

        Use with caution!
        """
        self.reset_session(current_balance, current_time)
        self._deactivate()

    def get_statistics(self, current_balance: float, current_time: int) -> Dict:
        """Get current circuit breaker statistics"""
        breaker_status = self.check_breaker(current_balance, current_time)

        return {
            'is_active': self.is_active,
            'should_halt': breaker_status['should_halt'],
            'trigger_reason': self.trigger_reason,
            'consecutive_losses': self.consecutive_losses,
            'cooldown_remaining_min': (
                self._get_cooldown_remaining(current_time) if self.is_active else 0
            ),
            'daily_loss_pct': breaker_status.get('daily_loss_pct', 0),
        }
