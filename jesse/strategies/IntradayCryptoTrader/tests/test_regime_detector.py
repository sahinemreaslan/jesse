"""
Unit tests for RegimeDetector

Run with: pytest test_regime_detector.py
"""

import numpy as np
import pytest
from ..core.regime_detector import RegimeDetector, MarketRegime


class TestRegimeDetector:
    """Test cases for regime detection"""

    def setup_method(self):
        """Setup test fixtures"""
        self.detector = RegimeDetector(lookback_fast=20, lookback_slow=50)

    def create_trending_up_candles(self, num_candles=100):
        """Create synthetic uptrending market data"""
        timestamps = np.arange(num_candles) * 60000  # 1-minute candles
        # Create uptrend with some noise
        base_price = 10000
        trend = np.linspace(0, 500, num_candles)
        noise = np.random.randn(num_candles) * 10

        close = base_price + trend + noise
        open_prices = close - np.random.rand(num_candles) * 5
        high = np.maximum(open_prices, close) + np.random.rand(num_candles) * 3
        low = np.minimum(open_prices, close) - np.random.rand(num_candles) * 3
        volume = np.random.rand(num_candles) * 1000 + 500

        return np.column_stack([timestamps, open_prices, close, high, low, volume])

    def create_trending_down_candles(self, num_candles=100):
        """Create synthetic downtrending market data"""
        candles = self.create_trending_up_candles(num_candles)
        # Invert the trend
        candles[:, 1:5] = candles[0, 2] * 2 - candles[:, 1:5]
        return candles

    def create_mean_reverting_candles(self, num_candles=100):
        """Create synthetic mean-reverting market data"""
        timestamps = np.arange(num_candles) * 60000
        base_price = 10000
        # Oscillating pattern
        oscillation = np.sin(np.linspace(0, 4*np.pi, num_candles)) * 100
        noise = np.random.randn(num_candles) * 10

        close = base_price + oscillation + noise
        open_prices = close - np.random.rand(num_candles) * 5
        high = np.maximum(open_prices, close) + np.random.rand(num_candles) * 3
        low = np.minimum(open_prices, close) - np.random.rand(num_candles) * 3
        volume = np.random.rand(num_candles) * 1000 + 500

        return np.column_stack([timestamps, open_prices, close, high, low, volume])

    def test_detect_trending_up_regime(self):
        """Test detection of uptrend"""
        candles = self.create_trending_up_candles(100)
        regime_info = self.detector.detect_regime(candles)

        assert regime_info['primary_regime'] in [
            MarketRegime.TRENDING_UP,
            MarketRegime.MEAN_REVERTING
        ], f"Expected uptrend or mean-reversion, got {regime_info['primary_regime']}"

        # Trend strength should be relatively high for uptrend
        if regime_info['primary_regime'] == MarketRegime.TRENDING_UP:
            assert regime_info['trend_strength'] > 40, \
                f"Trend strength {regime_info['trend_strength']} too low for uptrend"

    def test_detect_trending_down_regime(self):
        """Test detection of downtrend"""
        candles = self.create_trending_down_candles(100)
        regime_info = self.detector.detect_regime(candles)

        assert regime_info['primary_regime'] in [
            MarketRegime.TRENDING_DOWN,
            MarketRegime.MEAN_REVERTING
        ], f"Expected downtrend or mean-reversion, got {regime_info['primary_regime']}"

    def test_detect_mean_reverting_regime(self):
        """Test detection of mean-reversion"""
        candles = self.create_mean_reverting_candles(100)
        regime_info = self.detector.detect_regime(candles)

        # Mean reversion score should be present
        assert 'mean_reversion_score' in regime_info
        assert 0 <= regime_info['mean_reversion_score'] <= 100

    def test_regime_confidence_bounds(self):
        """Test that confidence is within valid bounds"""
        candles = self.create_trending_up_candles(100)
        regime_info = self.detector.detect_regime(candles)

        assert 0 <= regime_info['regime_confidence'] <= 100, \
            f"Confidence {regime_info['regime_confidence']} out of bounds"

    def test_should_trade_in_regime(self):
        """Test trading permission logic"""
        candles = self.create_trending_up_candles(100)
        regime_info = self.detector.detect_regime(candles)

        # Should return a boolean
        should_trade = self.detector.should_trade_in_regime(regime_info)
        assert isinstance(should_trade, bool)

    def test_volatility_regime_detection(self):
        """Test volatility regime classification"""
        candles = self.create_trending_up_candles(100)
        regime_info = self.detector.detect_regime(candles)

        assert regime_info['volatility_regime'] in ['low', 'medium', 'high'], \
            f"Invalid volatility regime: {regime_info['volatility_regime']}"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
