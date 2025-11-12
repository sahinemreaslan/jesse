"""
Strategy Configuration

Centralized configuration for all strategy components
"""

from dataclasses import dataclass
from typing import Dict


@dataclass
class StrategyConfig:
    """
    Configuration for IntradayCryptoTrader strategy

    All parameters are centralized here for easy tuning and optimization
    """

    # Regime Detection Parameters
    regime_lookback_fast: int = 20
    regime_lookback_slow: int = 50

    # Position Sizing Parameters
    base_risk_pct: float = 0.02  # 2% risk per trade
    kelly_fraction: float = 0.25  # 1/4 Kelly (conservative)
    max_position_pct: float = 0.15  # Max 15% of capital per position
    min_position_pct: float = 0.02  # Min 2% of capital per position

    # Risk Management Parameters
    base_stop_loss_pct: float = 0.02  # 2% stop loss
    base_take_profit_pct: float = 0.04  # 4% take profit
    atr_multiplier: float = 2.0  # ATR multiplier for stops
    max_trade_duration_minutes: int = 480  # 8 hours max
    max_drawdown_pct: float = 0.15  # 15% max drawdown

    # Signal Generation Parameters
    enable_trend_following: bool = True
    enable_mean_reversion: bool = True
    min_signal_strength: int = 2  # Minimum signal strength (1=weak, 2=medium, 3=strong)

    # Adaptive Indicators
    use_adaptive_indicators: bool = True

    # Trading Hours (24h by default)
    trading_start_hour: int = 0
    trading_end_hour: int = 24

    # Filters
    min_regime_confidence: float = 50.0  # Minimum regime confidence to trade
    enable_volatility_filter: bool = True

    def to_dict(self) -> Dict:
        """Convert config to dictionary"""
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, config_dict: Dict) -> 'StrategyConfig':
        """Create config from dictionary"""
        return cls(**{k: v for k, v in config_dict.items() if k in cls.__annotations__})


def get_default_config() -> StrategyConfig:
    """Get default strategy configuration"""
    return StrategyConfig()


def get_conservative_config() -> StrategyConfig:
    """
    Get conservative configuration (lower risk, higher thresholds)

    Good for:
    - Live trading start
    - High volatility markets
    - Learning/testing
    """
    return StrategyConfig(
        base_risk_pct=0.01,  # 1% risk
        kelly_fraction=0.15,  # Very conservative Kelly
        max_position_pct=0.10,  # Max 10% per position
        base_stop_loss_pct=0.015,  # 1.5% stop
        base_take_profit_pct=0.03,  # 3% take profit
        min_signal_strength=3,  # Only strong signals
        min_regime_confidence=60.0,  # Higher confidence required
    )


def get_aggressive_config() -> StrategyConfig:
    """
    Get aggressive configuration (higher risk, lower thresholds)

    Good for:
    - Backtesting
    - Bull markets
    - Experienced traders

    WARNING: Higher drawdown risk!
    """
    return StrategyConfig(
        base_risk_pct=0.03,  # 3% risk
        kelly_fraction=0.35,  # More aggressive Kelly
        max_position_pct=0.20,  # Max 20% per position
        base_stop_loss_pct=0.025,  # 2.5% stop
        base_take_profit_pct=0.06,  # 6% take profit
        min_signal_strength=1,  # Accept weak signals
        min_regime_confidence=40.0,  # Lower confidence ok
    )
