# Architecture Documentation

Bu dokümantasyon IntradayCryptoTrader stratejisinin teknik mimarisini detaylı olarak açıklar.

## 📐 Genel Mimari

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  IntradayCryptoTrader                   │
│                    (Main Strategy)                       │
└───────────┬─────────────────────────────────────────────┘
            │
            ├─► RegimeDetector
            │   ├─ Trend Detection
            │   ├─ Volatility Regime
            │   └─ Mean Reversion Score
            │
            ├─► SignalGenerator
            │   ├─ Trend Following Signals
            │   └─ Mean Reversion Signals
            │
            ├─► AdaptivePositionSizer
            │   ├─ Kelly Criterion
            │   ├─ Volatility Adjustment
            │   └─ Regime Multiplier
            │
            ├─► DynamicRiskManager
            │   ├─ ATR-Based Stops
            │   ├─ Trailing Stops
            │   └─ Drawdown Protection
            │
            └─► StrategyConfig
                └─ Hyperparameters
```

---

## 🏛️ Design Principles

### 1. Separation of Concerns

Her modül tek bir sorumluluğa sahiptir:

- **RegimeDetector**: Sadece piyasa rejimini tespit eder
- **SignalGenerator**: Sadece trading sinyalleri üretir
- **PositionSizer**: Sadece pozisyon büyüklüğünü hesaplar
- **RiskManager**: Sadece risk yönetimi yapar

**Avantajlar:**
- Her modül bağımsız test edilebilir
- Kod tekrarı yok
- Kolay bakım
- Değişiklikler izole

### 2. Dependency Injection

```python
class IntradayCryptoTrader(Strategy):
    def __init__(self):
        # Bağımlılıklar dışarıdan enjekte edilebilir
        self.regime_detector = RegimeDetector(...)
        self.position_sizer = AdaptivePositionSizer(...)
        # ...
```

**Avantajlar:**
- Unit testing kolay
- Mock objeler kullanılabilir
- Esneklik

### 3. Configuration Management

```python
@dataclass
class StrategyConfig:
    base_risk_pct: float = 0.02
    kelly_fraction: float = 0.25
    # ...
```

**Avantajlar:**
- Tüm parametreler tek yerde
- Type safety
- Easy validation
- Multiple presets (conservative, aggressive)

---

## 🔧 Core Modules

### 1. RegimeDetector

**Sorumluluk**: Piyasa rejimini tespit et

**Input:**
- OHLCV candles

**Output:**
```python
{
    'primary_regime': MarketRegime,
    'volatility_regime': str,  # 'low', 'medium', 'high'
    'trend_strength': float,    # 0-100
    'mean_reversion_score': float,  # 0-100
    'regime_confidence': float,     # 0-100
    'is_trending': bool,
    'is_mean_reverting': bool,
}
```

**Algoritma:**

1. **Trend Detection**
   ```
   ADX > 25 AND
   Linear Regression Slope > 0 AND
   EMA_fast > EMA_mid > EMA_slow
   → TRENDING_UP
   ```

2. **Volatility Regime**
   ```
   ATR_percentile < 25% → LOW
   ATR_percentile > 75% → HIGH
   Else → MEDIUM
   ```

3. **Mean Reversion Score**
   ```
   Hurst Exponent Approximation
   Hurst < 0.5 → Mean Reverting
   Hurst > 0.5 → Trending
   ```

**Complexity:** O(n) where n = candle count

---

### 2. SignalGenerator

**Sorumluluk**: Trading sinyalleri üret

**Input:**
- OHLCV candles
- Regime info

**Output:**
```python
(
    signal_type: SignalType,      # LONG, SHORT, NEUTRAL
    signal_strength: SignalStrength,  # WEAK, MEDIUM, STRONG
    signal_details: Dict           # Indicator values, reason, etc.
)
```

**Strategy Pattern:**

```python
if regime_info['is_trending']:
    return self._generate_trend_following_signal(...)
elif regime_info['is_mean_reverting']:
    return self._generate_mean_reversion_signal(...)
```

**Trend Following Logic:**
```
LONG Signal:
- MACD cross above signal
- EMA aligned (fast > mid > slow)
- ADX > 25
- Volume > MA * 1.2 (optional)

SHORT Signal:
- MACD cross below signal
- EMA aligned (fast < mid < slow)
- ADX > 25
- Volume > MA * 1.2 (optional)
```

**Mean Reversion Logic:**
```
LONG Signal:
- RSI < 30
- Price < BB_lower
- Stochastic oversold

SHORT Signal:
- RSI > 70
- Price > BB_upper
- Stochastic overbought
```

---

### 3. AdaptivePositionSizer

**Sorumluluk**: Optimal pozisyon büyüklüğünü hesapla

**Input:**
- Balance
- Current price
- Candles (for volatility)
- Regime info
- Fee rate

**Output:**
- Position size in quote currency

**Algorithm:**

```python
# 1. Base position
base = balance * base_risk_pct

# 2. Volatility adjustment
volatility_mult = calculate_volatility_multiplier()
volatility_adjusted = base * volatility_mult

# 3. Kelly sizing (if enough history)
kelly_size = calculate_kelly_position()

# 4. Regime adjustment
regime_mult = calculate_regime_multiplier()

# 5. Combine
final_size = (
    volatility_adjusted * 0.4 +
    kelly_size * 0.3 +
    base * 0.3
) * regime_mult

# 6. Apply constraints
return clamp(final_size, min_size, max_size)
```

**Kelly Criterion:**
```
Kelly % = W - [(1-W) / R]

Where:
W = Win Rate
R = Win/Loss Ratio

Fractional Kelly = Kelly % * kelly_fraction (0.25)
```

**Volatility Multiplier:**
```
multiplier = median_volatility / current_volatility

Clamped to [0.5, 2.0]
```

---

### 4. DynamicRiskManager

**Sorumluluk**: Risk yönetimi (stops, time-based exits, drawdown)

**Input:**
- Entry price
- Current price
- Candles
- Regime info
- Position info

**Output:**
- Stop loss price
- Take profit price
- Force close decision

**Stop Loss Calculation:**

```python
# ATR-based stop
atr = ATR(14)
atr_stop = entry_price ± (atr * atr_multiplier)

# Percentage-based stop
pct_stop = entry_price * (1 ± base_stop_loss_pct)

# Use wider of the two (more conservative)
stop_loss = max(atr_stop_distance, pct_stop_distance)

# Adjust for regime
if volatility == 'high':
    stop_loss *= 1.5  # Wider stop
elif volatility == 'low':
    stop_loss *= 0.8  # Tighter stop
```

**Trailing Stop:**

```python
if profit_pct > 2%:
    new_stop = current_price - (ATR * 1.5)

    # Only move stop in favorable direction
    if is_long and new_stop > current_stop:
        return new_stop
    elif is_short and new_stop < current_stop:
        return new_stop
```

**Drawdown Protection:**

```python
current_drawdown = (peak_balance - current_balance) / peak_balance

if current_drawdown > max_drawdown * 0.5:
    position_multiplier = 0.75  # Reduce size

if current_drawdown > max_drawdown:
    position_multiplier = 0.5   # Halve size
    close_losing_trades()       # Close if PnL < -1%
```

---

## 📊 Data Flow

### Entry Signal Flow

```
1. New Candle
   ↓
2. RegimeDetector.detect_regime()
   ↓
3. should_long() / should_short()
   ├─ Check regime confidence
   ├─ Check defensive mode
   └─ SignalGenerator.generate_signal()
       ↓
4. go_long() / go_short()
   ├─ PositionSizer.calculate_position_size()
   ├─ RiskManager.calculate_stop_loss()
   ├─ RiskManager.calculate_take_profit()
   └─ Submit orders
```

### Position Update Flow

```
1. Every Candle (while position open)
   ↓
2. update_position()
   ├─ RiskManager.calculate_trailing_stop()
   ├─ RiskManager.should_force_close()
   └─ SignalGenerator.should_exit()
       ↓
3. Update stops or liquidate
```

### Trade Close Flow

```
1. Position Closed
   ↓
2. on_close_position()
   ↓
3. PositionSizer.update_trade_history()
   ├─ Update win/loss arrays
   ├─ Recalculate win_rate
   ├─ Recalculate avg_win/avg_loss
   └─ Update Kelly parameters
```

---

## 🧪 Testing Strategy

### Unit Tests

Each module has its own unit tests:

```python
# test_regime_detector.py
def test_detect_trending_up():
    candles = create_trending_up_candles()
    regime = detector.detect_regime(candles)
    assert regime['primary_regime'] == MarketRegime.TRENDING_UP
```

**Coverage Goals:**
- RegimeDetector: 90%+
- SignalGenerator: 85%+
- PositionSizer: 90%+
- RiskManager: 90%+

### Integration Tests

Test multiple modules together:

```python
def test_full_signal_to_order_flow():
    # Setup
    detector = RegimeDetector()
    signal_gen = SignalGenerator()

    # Execute
    regime = detector.detect_regime(candles)
    signal, strength, details = signal_gen.generate_signal(candles, regime)

    # Assert
    assert signal in [SignalType.LONG, SignalType.SHORT, SignalType.NEUTRAL]
```

### Backtest Tests

```bash
# Quick sanity check backtest
jesse backtest 2024-10-01 2024-11-01

# Should complete without errors
# Should generate trades
# Should have reasonable metrics
```

### Walk-Forward Tests

See [WALK_FORWARD_GUIDE.md](WALK_FORWARD_GUIDE.md)

---

## 🔄 Execution Flow

### Initialization

```python
1. __init__()
   ├─ Load config
   ├─ Create RegimeDetector
   ├─ Create PositionSizer
   ├─ Create RiskManager
   ├─ Create SignalGenerator
   └─ Initialize state variables
```

### Every Candle

```python
1. before()
   ├─ Update regime (every 5 candles)
   └─ Update drawdown tracking

2. should_long() / should_short()
   ├─ Check regime tradability
   ├─ Check confidence
   ├─ Generate signal
   └─ Return True/False

3. go_long() / go_short() [if signal]
   ├─ Calculate position size
   ├─ Calculate stops
   └─ Submit orders

4. update_position() [if position open]
   ├─ Update trailing stop
   ├─ Check force close
   └─ Check signal reversal

5. after()
   ├─ (Currently unused)
   └─ (Can add custom logic)
```

---

## 🎯 Performance Optimization

### 1. Regime Caching

```python
# Update regime every 5 candles instead of every candle
if self.index % 5 == 0 or self.current_regime is None:
    self.current_regime = self.regime_detector.detect_regime(self.candles)
```

**Impact:** 5x reduction in regime detection calls

### 2. Indicator Caching

Jesse automatically caches indicator values within a candle.

### 3. Vectorized Operations

Use NumPy for array operations:

```python
# Good
slope = np.polyfit(x, y, 1)[0]

# Bad
slope = manual_slope_calculation()
```

### 4. Early Returns

```python
def should_long(self):
    # Quick checks first
    if not self.regime_detector.should_trade_in_regime(self.current_regime):
        return False  # Early exit

    # Expensive checks after
    signal, strength, details = self.signal_generator.generate_signal(...)
```

---

## 📈 Scalability

### Multi-Symbol Support

Strategy supports trading multiple symbols simultaneously:

```python
routes = [
    ('Binance Futures', 'BTC-USDT', '15m', 'IntradayCryptoTrader'),
    ('Binance Futures', 'ETH-USDT', '15m', 'IntradayCryptoTrader'),
    ('Binance Futures', 'BNB-USDT', '15m', 'IntradayCryptoTrader'),
]
```

Each symbol gets its own strategy instance with independent:
- Regime detection
- Position sizing
- Risk management
- Trade history

### Multi-Timeframe Support

Can be used with different timeframes:

```python
routes = [
    ('Binance Futures', 'BTC-USDT', '5m', 'IntradayCryptoTrader'),
    ('Binance Futures', 'BTC-USDT', '15m', 'IntradayCryptoTrader'),
    ('Binance Futures', 'BTC-USDT', '1h', 'IntradayCryptoTrader'),
]
```

**Recommendation:** 15m or 30m for best balance

---

## 🔒 Safety Features

### 1. Defensive Mode

Automatically activates when drawdown > 7.5%:
- Reduces position sizes by 25-50%
- Requires higher confidence signals
- Closes losing trades faster

### 2. Max Drawdown Protection

Hard stop at 15% drawdown:
- Halves all position sizes
- Only takes highest confidence trades
- Force closes positions with < -1% PnL

### 3. Time-Based Exits

Maximum trade duration: 8 hours (default)
- Prevents positions from staying open indefinitely
- Configurable per strategy

### 4. Force Close Triggers

```python
Force close if:
- Trade duration > max_duration
- Drawdown protection active AND position PnL < -1%
- Signal reversal with strong strength
- Regime change against position
```

---

## 🛠️ Extensibility

### Adding New Indicators

```python
# indicators/adaptive_indicators.py

class AdaptiveIndicators:
    @staticmethod
    def your_new_indicator(candles, regime_info):
        # Your logic here
        return indicator_value
```

### Adding New Signal Methods

```python
# core/signal_generator.py

class SignalGenerator:
    def _generate_your_new_signal(self, candles, regime_info):
        # Your signal logic
        return signal_type, strength, details
```

### Adding New Regimes

```python
# core/regime_detector.py

class MarketRegime(Enum):
    # Existing
    TRENDING_UP = "trending_up"
    # Add new
    YOUR_NEW_REGIME = "your_new_regime"
```

### Custom Configuration

```python
# config/strategy_config.py

def get_your_custom_config() -> StrategyConfig:
    return StrategyConfig(
        base_risk_pct=0.015,
        # Your custom parameters
    )
```

---

## 📝 Code Style

### Naming Conventions

- **Classes**: PascalCase (`RegimeDetector`)
- **Functions/Methods**: snake_case (`detect_regime`)
- **Constants**: UPPER_SNAKE_CASE (`MAX_POSITION_PCT`)
- **Private methods**: `_private_method`

### Type Hints

Always use type hints:

```python
def calculate_position_size(
    self,
    balance: float,
    price: float,
    candles: np.ndarray
) -> float:
    ...
```

### Docstrings

Use Google-style docstrings:

```python
def example_function(param1: int, param2: str) -> bool:
    """
    Short description.

    Longer description if needed.

    Args:
        param1: Description of param1
        param2: Description of param2

    Returns:
        Description of return value
    """
```

---

## 🎓 Further Reading

- **Jesse Documentation**: https://docs.jesse.trade
- **Kelly Criterion**: https://en.wikipedia.org/wiki/Kelly_criterion
- **Regime Detection**: Kritzman & Li (2010)
- **Walk-Forward Analysis**: Pardo (2008)

---

**Happy Coding!** 🚀
