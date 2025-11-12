"""
Adaptive Indicators Module

Implements indicators that adapt their parameters based on market conditions
"""

import numpy as np
import jesse.indicators as ta


class AdaptiveIndicators:
    """
    Collection of adaptive technical indicators

    These indicators automatically adjust their parameters
    based on market volatility and regime
    """

    @staticmethod
    def adaptive_rsi(candles: np.ndarray, volatility_regime: str) -> float:
        """
        RSI with adaptive period based on volatility

        High volatility -> shorter period (more responsive)
        Low volatility -> longer period (less noise)
        """
        if volatility_regime == 'high':
            period = 10
        elif volatility_regime == 'low':
            period = 18
        else:
            period = 14

        return ta.rsi(candles, period=period)

    @staticmethod
    def adaptive_ema(candles: np.ndarray, base_period: int, volatility_regime: str) -> float:
        """
        EMA with adaptive period based on volatility
        """
        if volatility_regime == 'high':
            period = int(base_period * 0.7)  # Faster in high volatility
        elif volatility_regime == 'low':
            period = int(base_period * 1.3)  # Slower in low volatility
        else:
            period = base_period

        return ta.ema(candles, period=period)

    @staticmethod
    def adaptive_bollinger_bands(
        candles: np.ndarray,
        volatility_regime: str,
        period: int = 20
    ):
        """
        Bollinger Bands with adaptive standard deviation

        High volatility -> wider bands
        Low volatility -> narrower bands
        """
        if volatility_regime == 'high':
            std_dev = 2.5
        elif volatility_regime == 'low':
            std_dev = 1.5
        else:
            std_dev = 2.0

        return ta.bollinger_bands(candles, period=period, devup=std_dev, devdn=std_dev)

    @staticmethod
    def keltner_channels(candles: np.ndarray, period: int = 20, atr_multiplier: float = 2.0):
        """
        Keltner Channels - alternative to Bollinger Bands

        Uses ATR instead of standard deviation
        Often better for trending markets
        """
        close = candles[:, 2]
        ema = ta.ema(candles, period=period)
        atr = ta.atr(candles, period=period)

        upper = ema + (atr * atr_multiplier)
        lower = ema - (atr * atr_multiplier)

        return upper, ema, lower

    @staticmethod
    def supertrend(candles: np.ndarray, period: int = 10, multiplier: float = 3.0):
        """
        SuperTrend indicator - excellent for trend identification

        Returns the SuperTrend line and trend direction
        """
        high = candles[:, 3]
        low = candles[:, 4]
        close = candles[:, 2]

        # Calculate ATR
        atr = ta.atr(candles, period=period)

        # Calculate basic upper and lower bands
        hl_avg = (high + low) / 2
        upper_band = hl_avg + (multiplier * atr)
        lower_band = hl_avg - (multiplier * atr)

        # Initialize arrays
        supertrend = np.zeros(len(close))
        direction = np.zeros(len(close))

        # Calculate SuperTrend
        for i in range(period, len(close)):
            # Previous values
            prev_st = supertrend[i-1] if i > period else hl_avg[i]
            prev_dir = direction[i-1] if i > period else 1

            # Current bands
            curr_upper = upper_band[i]
            curr_lower = lower_band[i]

            # Adjust bands
            if close[i-1] <= prev_st:
                curr_upper = min(curr_upper, upper_band[i-1])
            if close[i-1] >= prev_st:
                curr_lower = max(curr_lower, lower_band[i-1])

            # Determine trend
            if close[i] > curr_upper:
                direction[i] = 1  # Uptrend
                supertrend[i] = curr_lower
            elif close[i] < curr_lower:
                direction[i] = -1  # Downtrend
                supertrend[i] = curr_upper
            else:
                direction[i] = prev_dir
                supertrend[i] = curr_upper if direction[i] == -1 else curr_lower

        return supertrend, direction
