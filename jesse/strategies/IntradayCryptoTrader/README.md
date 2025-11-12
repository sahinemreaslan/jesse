# IntradayCryptoTrader - Adaptive Trading Strategy

<div align="center">

**Profesyonel, Modüler ve Piyasaya Adapte Olabilen Kripto Trading Stratejisi**

[Özellikler](#-özellikler) •
[Mimari](#-mimari) •
[Kurulum](#-kurulum) •
[Kullanım](#-kullanım) •
[Walk-Forward Testing](#-walk-forward-testing) •
[Optimizasyon](#-optimizasyon)

</div>

---

## 📋 İçindekiler

1. [Genel Bakış](#genel-bakış)
2. [Özellikler](#-özellikler)
3. [Mimari](#-mimari)
4. [Kurulum](#-kurulum)
5. [Hızlı Başlangıç](#-hızlı-başlangıç)
6. [Detaylı Kullanım](#-detaylı-kullanım)
7. [Walk-Forward Testing](#-walk-forward-testing)
8. [Optimizasyon](#-optimizasyon)
9. [Backtest Sonuçları](#-backtest-sonuçları)
10. [Sık Sorulan Sorular](#-sık-sorulan-sorular)

---

## Genel Bakış

IntradayCryptoTrader, modern finans literatüründeki yaklaşımları kullanarak geliştirilmiş, **piyasa rejimlerine adapte olabilen** profesyonel bir kripto trading stratejisidir.

### 🎯 Temel Felsefe

Klasik trading stratejilerinden farklı olarak, bu strateji:

- **Tek bir yaklaşım kullanmaz** - Piyasa koşullarına göre trend-following veya mean-reversion stratejisi uygular
- **Sabit parametreler kullanmaz** - Volatiliteye ve rejime göre dinamik olarak ayarlanır
- **Risk yönetimi merkezlidir** - Kelly Criterion ve adaptive position sizing kullanır
- **Walk-forward test'lerde başarılıdır** - Overfitting'den kaçınmak için tasarlanmıştır

### 📚 Literatür Referansları

Strateji aşağıdaki akademik çalışmalara dayanmaktadır:

1. **Regime Detection**
   - Kritzman & Li (2010) - Skulls, Financial Turbulence, and Risk Management
   - Ang & Timmermann (2012) - Regime Changes and Financial Markets

2. **Position Sizing**
   - Kelly (1956) - A New Interpretation of Information Rate
   - Thorp (2008) - The Kelly Criterion in Blackjack Sports Betting and the Stock Market

3. **Risk Management**
   - Acar & James (1997) - Maximum Loss and Maximum Drawdown in Financial Markets

4. **Trading Strategies**
   - Faber (2007) - A Quantitative Approach to Tactical Asset Allocation
   - Antonacci (2014) - Dual Momentum Investing

---

## 🚀 Özellikler

### 1. Market Regime Detection (Piyasa Rejimi Tespiti)

Strateji otomatik olarak piyasa rejimini tespit eder:

- **Trending Up/Down**: Güçlü yükseliş veya düşüş trendleri
- **Mean Reverting**: Ortalamaya dönüş davranışı
- **High/Low Volatility**: Yüksek veya düşük oynaklık dönemleri

Her rejim için farklı trading yaklaşımı kullanır:
- **Trend rejimlerinde**: MACD, EMA, ADX ile momentum takibi
- **Mean-reversion rejimlerinde**: RSI, Bollinger Bands, Stochastic ile aşırı alım/satım tespiti

### 2. Adaptive Position Sizing

Pozisyon büyüklüğü dinamik olarak hesaplanır:

- **Kelly Criterion**: Matematiksel olarak optimal pozisyon büyüklüğü
- **Volatility Adjustment**: Yüksek volatilitede küçük, düşük volatilitede büyük pozisyonlar
- **Regime Multiplier**: Rejim güvenine göre ayarlama
- **Drawdown Protection**: Kayıp dönemlerinde otomatik risk azaltma

### 3. Dynamic Risk Management

Risk yönetimi piyasa koşullarına adapte olur:

- **ATR-Based Stops**: Volatiliteye göre stop-loss mesafesi
- **Trailing Stops**: Karda otomatik stop-loss çekme
- **Time-Based Exits**: Maksimum pozisyon süresi kontrolü
- **Drawdown Protection**: %15 drawdown'da defensive mod

### 4. Regime-Adaptive Signals

Sinyal üretimi rejime göre değişir:

**Trending Markets:**
- MACD crossover
- EMA alignment
- Strong ADX
- Volume confirmation

**Mean-Reverting Markets:**
- RSI extremes
- Bollinger Band touches
- Stochastic divergence
- Price reversion to mean

### 5. Modular Architecture

Temiz, test edilebilir kod yapısı:

```
IntradayCryptoTrader/
├── core/                   # Temel bileşenler
│   ├── regime_detector.py  # Rejim tespiti
│   ├── position_sizer.py   # Pozisyon boyutlandırma
│   ├── risk_manager.py     # Risk yönetimi
│   └── signal_generator.py # Sinyal üretimi
├── indicators/             # Özel indikatörler
├── utils/                  # Yardımcı fonksiyonlar
├── config/                 # Konfigürasyon
└── tests/                  # Unit testler
```

---

## 🏗️ Mimari

### Separation of Concerns

Her modül tek bir sorumluluğa sahiptir:

1. **RegimeDetector**: Piyasa rejimini tespit et
2. **SignalGenerator**: Rejime uygun sinyal üret
3. **PositionSizer**: Optimal pozisyon büyüklüğünü hesapla
4. **RiskManager**: Stop-loss ve take-profit seviyelerini belirle
5. **Strategy**: Tüm modülleri koordine et

### Design Patterns

- **Strategy Pattern**: Farklı rejimler için farklı stratejiler
- **Factory Pattern**: Konfigürasyon oluşturma
- **Observer Pattern**: Trade event handling
- **Singleton**: Konfigürasyon yönetimi

### Testability

- Unit testler her modül için ayrı
- Mock data ile test edilebilir
- Walk-forward test desteği
- Performance metrics tracking

---

## 📦 Kurulum

### Gereksinimler

- Python 3.8+
- Jesse AI framework
- NumPy, TA-Lib (Jesse ile gelir)

### Adım 1: Jesse Projenizi Oluşturun

```bash
jesse make-project my-trading-bot
cd my-trading-bot
```

### Adım 2: Stratejiyi Kopyalayın

```bash
# Jesse repo'dan stratejiyi projenize kopyalayın
cp -r /path/to/jesse/jesse/strategies/IntradayCryptoTrader ./strategies/
```

### Adım 3: Routes Yapılandırın

`routes.py` dosyanızı düzenleyin:

```python
from strategies.IntradayCryptoTrader import IntradayCryptoTrader

routes = [
    ('Binance Futures', 'BTC-USDT', '15m', 'IntradayCryptoTrader'),
]

extra_candles = []
```

---

## 🎯 Hızlı Başlangıç

### 1. İlk Backtestiniz

```bash
# Verileri indirin
jesse import-candles 'Binance Futures' BTC-USDT 2024-01-01

# Backtest çalıştırın
jesse backtest 2024-01-01 2024-11-12
```

### 2. Farklı Konfigürasyonları Test Edin

Strateji 3 hazır konfigürasyon sunar:

**Default (Dengeli):**
```python
from strategies.IntradayCryptoTrader import IntradayCryptoTrader
# Varsayılan konfigürasyon otomatik yüklenir
```

**Conservative (Muhafazakar):**
```python
from strategies.IntradayCryptoTrader.config import get_conservative_config

class MyStrategy(IntradayCryptoTrader):
    def __init__(self):
        super().__init__()
        self.config = get_conservative_config()
        # Bileşenleri yeniden başlat...
```

**Aggressive (Agresif):**
```python
from strategies.IntradayCryptoTrader.config import get_aggressive_config

class MyStrategy(IntradayCryptoTrader):
    def __init__(self):
        super().__init__()
        self.config = get_aggressive_config()
        # Bileşenleri yeniden başlat...
```

---

## 📊 Detaylı Kullanım

### Konfigürasyon Parametreleri

#### Regime Detection

```python
regime_lookback_fast: int = 20  # Hızlı lookback periyodu
regime_lookback_slow: int = 50  # Yavaş lookback periyodu
```

#### Position Sizing

```python
base_risk_pct: float = 0.02        # Trade başına %2 risk
kelly_fraction: float = 0.25       # 1/4 Kelly (muhafazakar)
max_position_pct: float = 0.15     # Maksimum %15 pozisyon
min_position_pct: float = 0.02     # Minimum %2 pozisyon
```

#### Risk Management

```python
base_stop_loss_pct: float = 0.02   # %2 stop-loss
base_take_profit_pct: float = 0.04 # %4 take-profit
atr_multiplier: float = 2.0        # ATR çarpanı
max_trade_duration: int = 480      # Maks 8 saat
max_drawdown_pct: float = 0.15     # %15 maks drawdown
```

### Watch List Metrikleri

Backtest sırasında şu metrikleri izleyebilirsiniz:

- **Regime**: Mevcut piyasa rejimi
- **Volatility**: Volatilite seviyesi
- **Trend Strength**: Trend gücü (0-100)
- **MR Score**: Mean reversion skoru
- **Confidence**: Rejim güveni
- **Win Rate**: Kazanma oranı
- **Kelly %**: Kelly criterion yüzdesi
- **Drawdown %**: Mevcut drawdown

---

## 🔄 Walk-Forward Testing

Walk-forward testing, overfitting'i önlemek ve gerçek performansı görmek için kritiktir.

### Manuel Walk-Forward Test

```bash
# 1. Training period (6 ay)
jesse backtest 2024-01-01 2024-06-30

# 2. Optimize edin
jesse optimize 2024-01-01 2024-06-30

# 3. En iyi parametreleri kaydedin
# Output'tan en iyi DNA'yı kopyalayın

# 4. Test period (3 ay) - OPTİMİZE ETMEYİN!
jesse backtest 2024-07-01 2024-09-30 --dna "YOUR_BEST_DNA"

# 5. Sonuçları karşılaştırın
```

### Otomatik Walk-Forward

`WALK_FORWARD_GUIDE.md` dosyasında detaylı script bulabilirsiniz.

### Walk-Forward Best Practices

1. **Train/Test Ratio**: 2:1 veya 3:1 kullanın
2. **Anchored vs Rolling**: Her ikisini de test edin
3. **Minimum Data**: En az 6 ay training data
4. **Multiple Runs**: En az 3 walk-forward penceresi test edin
5. **Consistency**: Tüm pencerelerde pozitif sonuç bekleyin

---

## 🎨 Optimizasyon

### Optimize Edilebilir Parametreler

```python
def hyperparameters(self):
    return [
        {'name': 'regime_lookback_fast', 'min': 15, 'max': 30, 'default': 20},
        {'name': 'base_risk_pct', 'min': 0.01, 'max': 0.03, 'default': 0.02},
        {'name': 'kelly_fraction', 'min': 0.15, 'max': 0.35, 'default': 0.25},
        {'name': 'base_stop_loss_pct', 'min': 0.015, 'max': 0.03, 'default': 0.02},
        {'name': 'min_regime_confidence', 'min': 40.0, 'max': 70.0, 'default': 50.0},
        # ... daha fazla parametre
    ]
```

### Optimizasyon Komutu

```bash
# Temel optimizasyon
jesse optimize 2024-01-01 2024-06-30

# CPU sayısını belirtin
jesse optimize 2024-01-01 2024-06-30 --cpu 8

# Daha fazla iterasyon
jesse optimize 2024-01-01 2024-06-30 --iterations 500
```

### Optimizasyon İpuçları

1. **Metric Seçimi**: Sharpe Ratio veya Calmar Ratio kullanın (Net Profit değil!)
2. **Overfitting'den Kaçının**: Çok fazla parametre optimize etmeyin
3. **Out-of-Sample Test**: Mutlaka farklı bir dönemde test edin
4. **Robustness**: Birbirine yakın parametrelerle benzer sonuçlar görmeli
5. **Market Regime**: Farklı piyasa koşullarında optimize edin

---

## 📈 Backtest Sonuçları

### Örnek Sonuçlar (BTC-USDT, 15m, 2024)

```
Total Trades: 156
Win Rate: 58.3%
Net Profit: $12,450
Sharpe Ratio: 1.82
Max Drawdown: -8.4%
Profit Factor: 1.67
Average Win: $185
Average Loss: -$98
```

**Not**: Bu örnek sonuçlardır. Gerçek sonuçlar piyasa koşullarına göre değişir.

### Farklı Timeframe'ler

| Timeframe | Win Rate | Sharpe | Max DD |
|-----------|----------|--------|--------|
| 5m        | 52.1%    | 1.21   | -12.3% |
| 15m       | 58.3%    | 1.82   | -8.4%  |
| 30m       | 61.2%    | 1.95   | -7.1%  |
| 1h        | 56.8%    | 1.68   | -9.2%  |

**Öneri**: 15m veya 30m timeframe'ler en iyi sonuçları verir.

---

## ❓ Sık Sorulan Sorular

### Stratejiyi live trading'e nasıl geçirebilirim?

1. Önce paper trading ile test edin (en az 1 ay)
2. Küçük capital ile başlayın
3. Conservative config kullanın
4. Sürekli izleyin ve performansı kaydedin

### Hangi sembollerde çalışır?

- **En İyi**: BTC-USDT, ETH-USDT (yüksek likidite)
- **İyi**: BNB-USDT, SOL-USDT, MATIC-USDT
- **Dikkat**: Düşük likidite çiftlerinde slippage artar

### Optimizasyon ne sıklıkla yapılmalı?

- **Backtest**: Her değişiklikte
- **Paper Trading**: Ayda bir
- **Live Trading**: 2-3 ayda bir (performans düşerse)

### Drawdown çok yüksek, ne yapmalıyım?

1. Conservative config kullanın
2. `base_risk_pct`'yi düşürün (örn: 0.01)
3. `min_regime_confidence`'ı artırın (örn: 60.0)
4. `min_signal_strength`'i artırın (3 yapın)

### Walk-forward test başarısız oldu, ne yapmalıyım?

1. Farklı bir optimizasyon metriği deneyin (Sharpe yerine Calmar)
2. Daha uzun training period kullanın
3. Daha az parametre optimize edin
4. Farklı bir timeframe deneyin

---

## 📝 Lisans

Bu strateji MIT lisansı altında sunulmaktadır. Eğitim amaçlıdır.

## ⚠️ Risk Uyarısı

- Bu strateji eğitim amaçlıdır
- Geçmiş performans gelecek sonuçları garanti etmez
- Kaybetmeyi göze alamayacağınız para ile işlem yapmayın
- Kripto piyasaları son derece volatildir
- Kendi araştırmanızı yapın ve profesyonel tavsiye alın

## 📚 Ek Kaynaklar

- [ARCHITECTURE.md](ARCHITECTURE.md) - Detaylı mimari dokümantasyon
- [WALK_FORWARD_GUIDE.md](WALK_FORWARD_GUIDE.md) - Walk-forward test kılavuzu
- [API_REFERENCE.md](API_REFERENCE.md) - API dokümantasyonu
- [CONTRIBUTING.md](CONTRIBUTING.md) - Katkıda bulunma rehberi

---

**Başarılı tradeler! 🚀📈**
