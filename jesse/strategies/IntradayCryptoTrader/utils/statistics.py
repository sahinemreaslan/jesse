"""
Statistical utility functions
"""

import numpy as np


def calculate_sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.0) -> float:
    """
    Calculate Sharpe Ratio

    Args:
        returns: Array of returns
        risk_free_rate: Risk-free rate (annualized)

    Returns:
        Sharpe ratio
    """
    if len(returns) == 0:
        return 0.0

    excess_returns = returns - risk_free_rate
    if np.std(excess_returns) == 0:
        return 0.0

    return np.mean(excess_returns) / np.std(excess_returns)


def calculate_sortino_ratio(returns: np.ndarray, risk_free_rate: float = 0.0) -> float:
    """
    Calculate Sortino Ratio (only considers downside deviation)

    Args:
        returns: Array of returns
        risk_free_rate: Risk-free rate (annualized)

    Returns:
        Sortino ratio
    """
    if len(returns) == 0:
        return 0.0

    excess_returns = returns - risk_free_rate
    downside_returns = excess_returns[excess_returns < 0]

    if len(downside_returns) == 0 or np.std(downside_returns) == 0:
        return 0.0

    return np.mean(excess_returns) / np.std(downside_returns)


def rolling_sharpe(returns: np.ndarray, window: int = 30) -> np.ndarray:
    """
    Calculate rolling Sharpe ratio

    Args:
        returns: Array of returns
        window: Rolling window size

    Returns:
        Array of rolling Sharpe ratios
    """
    if len(returns) < window:
        return np.array([0.0])

    rolling_sharpes = []
    for i in range(window, len(returns) + 1):
        window_returns = returns[i-window:i]
        sharpe = calculate_sharpe_ratio(window_returns)
        rolling_sharpes.append(sharpe)

    return np.array(rolling_sharpes)
