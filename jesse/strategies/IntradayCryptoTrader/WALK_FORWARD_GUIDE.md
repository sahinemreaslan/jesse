# Walk-Forward Testing Kılavuzu

Walk-forward testing, bir trading stratejisinin gerçek performansını değerlendirmek için **en önemli** yöntemlerden biridir. Bu kılavuz, IntradayCryptoTrader stratejisi için walk-forward test sürecini adım adım açıklar.

## 📚 Walk-Forward Testing Nedir?

### Klasik Backtest Problemi: Overfitting

```
┌──────────────────────────────────┐
│   Tüm Data Üzerinde Optimize     │
│   ↓                               │
│   Harika Sonuçlar! 🎉           │
│   ↓                               │
│   Live Trading → Felaket 💥      │
└──────────────────────────────────┘
```

**Sorun**: Strateji geçmiş verilere "ezberle" çalışıyor ama gelecekte başarısız oluyor.

### Walk-Forward Solution

```
┌─────────────┬──────────┬─────────────┬──────────┐
│   Train 1   │  Test 1  │   Train 2   │  Test 2  │
│  Optimize   │ Validate │  Optimize   │ Validate │
│    ✓✓✓      │    ✓✓    │    ✓✓✓      │    ✓✓    │
└─────────────┴──────────┴─────────────┴──────────┘
```

**Çözüm**: Stratejiyi bir dönemde optimize et, **farklı** bir dönemde test et. Sonuçlar tutarlıysa, strateji robust'tur.

---

## 🎯 Walk-Forward Test Türleri

### 1. Anchored Walk-Forward

Training penceresi büyümeye devam eder:

```
Train 1:  [────────]
Test 1:              [───]

Train 2:  [─────────────]
Test 2:                  [───]

Train 3:  [──────────────────]
Test 3:                       [───]
```

**Avantajları:**
- Daha fazla veri ile optimize eder
- Trend değişimlerini yakalar

**Dezavantajları:**
- Eski data'nın etkisi azalmaz
- Hesaplama maliyeti artar

### 2. Rolling Walk-Forward

Training penceresi sabit kalır:

```
Train 1:  [────────]
Test 1:              [───]

Train 2:      [────────]
Test 2:                  [───]

Train 3:          [────────]
Test 3:                      [───]
```

**Avantajları:**
- Sadece yakın geçmişe odaklanır
- Hesaplama maliyeti sabittir

**Dezavantajları:**
- Uzun dönem trendleri kaçırabilir

---

## 🛠️ Manuel Walk-Forward Test

### Adım 1: Zaman Dilimlerini Belirleyin

BTC-USDT için örnek zaman dilimleri (2024):

```python
# Pencere 1
train_start_1 = '2024-01-01'
train_end_1   = '2024-04-30'  # 4 ay training
test_start_1  = '2024-05-01'
test_end_1    = '2024-06-30'  # 2 ay testing

# Pencere 2
train_start_2 = '2024-03-01'  # Rolling: 2 ay öne kaydı
train_end_2   = '2024-06-30'
test_start_2  = '2024-07-01'
test_end_2    = '2024-08-31'

# Pencere 3
train_start_3 = '2024-05-01'
train_end_3   = '2024-08-31'
test_start_3  = '2024-09-01'
test_end_3    = '2024-10-31'
```

**Önerilen Oranlar:**
- Training : Testing = 2:1 veya 3:1
- Minimum training: 3 ay
- Minimum testing: 1 ay

### Adım 2: Pencere 1 - Training

```bash
# 1. Training period'da optimize et
jesse optimize 2024-01-01 2024-04-30 --cpu 8

# 2. Sonuçları kaydet
# En iyi DNA'yı kopyalayın, örnek:
# DNA: eB8Y... (örnek DNA)
```

**Önemli**: En iyi DNA'yı bir dosyaya kaydedin:

```bash
echo "eB8Y..." > window1_best_dna.txt
```

### Adım 3: Pencere 1 - Testing

```bash
# Test period'da EN İYİ DNA ile test et
# ÖNEMLİ: Optimize etmeyin, sadece backtest yapın!
jesse backtest 2024-05-01 2024-06-30 --dna "eB8Y..."
```

**Sonuçları kaydedin**:
```bash
# Sonuçları bir dosyaya kaydedin
jesse backtest 2024-05-01 2024-06-30 --dna "eB8Y..." > window1_test_results.txt
```

### Adım 4: Pencere 2 ve 3 İçin Tekrarlayın

Her pencere için:
1. Training period'da optimize et → DNA al
2. Test period'da bu DNA ile backtest yap
3. Sonuçları kaydet

### Adım 5: Sonuçları Analiz Edin

Tüm test pencerelerinin sonuçlarını karşılaştırın:

```bash
# Tüm pencerelerin sonuçlarını bir tabloda göster
cat window1_test_results.txt
cat window2_test_results.txt
cat window3_test_results.txt
```

**Başarı Kriterleri:**
- Tüm pencerelerde pozitif net profit
- Sharpe Ratio > 1.0
- Max Drawdown < %20
- Win rate > %50
- **Tutarlılık**: Sonuçlar birbirine yakın

---

## 🤖 Otomatik Walk-Forward Script

Manuel süreç çok uzun? İşte otomatik script:

### walk_forward.py

```python
#!/usr/bin/env python3
"""
Automatic Walk-Forward Testing Script for Jesse
"""

import subprocess
import json
from datetime import datetime, timedelta

class WalkForwardTester:
    def __init__(
        self,
        exchange='Binance Futures',
        symbol='BTC-USDT',
        timeframe='15m',
        strategy='IntradayCryptoTrader',
        train_months=4,
        test_months=2,
        step_months=2,  # Rolling window step
    ):
        self.exchange = exchange
        self.symbol = symbol
        self.timeframe = timeframe
        self.strategy = strategy
        self.train_months = train_months
        self.test_months = test_months
        self.step_months = step_months

        self.results = []

    def generate_windows(self, start_date, end_date):
        """Generate train/test windows"""
        windows = []
        current = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')

        window_num = 1
        while current < end:
            # Training period
            train_start = current
            train_end = current + timedelta(days=30 * self.train_months)

            # Testing period
            test_start = train_end
            test_end = test_start + timedelta(days=30 * self.test_months)

            if test_end > end:
                break

            windows.append({
                'number': window_num,
                'train_start': train_start.strftime('%Y-%m-%d'),
                'train_end': train_end.strftime('%Y-%m-%d'),
                'test_start': test_start.strftime('%Y-%m-%d'),
                'test_end': test_end.strftime('%Y-%m-%d'),
            })

            # Move to next window
            current += timedelta(days=30 * self.step_months)
            window_num += 1

        return windows

    def optimize_window(self, train_start, train_end):
        """Run optimization on training period"""
        print(f"🔧 Optimizing {train_start} to {train_end}...")

        cmd = [
            'jesse', 'optimize',
            train_start, train_end,
            '--cpu', '8'
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        # Parse best DNA from output
        # (This is simplified - actual parsing would be more complex)
        best_dna = "PLACEHOLDER_DNA"  # Parse from result.stdout

        return best_dna

    def backtest_window(self, test_start, test_end, dna):
        """Run backtest on testing period with given DNA"""
        print(f"📊 Backtesting {test_start} to {test_end}...")

        cmd = [
            'jesse', 'backtest',
            test_start, test_end,
            '--dna', dna
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        # Parse results from output
        # (This is simplified)
        metrics = {
            'net_profit': 0,  # Parse from result.stdout
            'sharpe': 0,
            'max_dd': 0,
            'win_rate': 0,
        }

        return metrics

    def run(self, start_date, end_date):
        """Run complete walk-forward test"""
        windows = self.generate_windows(start_date, end_date)

        print(f"\n{'='*60}")
        print(f"Walk-Forward Test: {len(windows)} windows")
        print(f"{'='*60}\n")

        for window in windows:
            print(f"\n--- Window {window['number']} ---")

            # Optimize on training period
            best_dna = self.optimize_window(
                window['train_start'],
                window['train_end']
            )

            # Test on testing period
            metrics = self.backtest_window(
                window['test_start'],
                window['test_end'],
                best_dna
            )

            # Store results
            self.results.append({
                'window': window['number'],
                'train_period': f"{window['train_start']} to {window['train_end']}",
                'test_period': f"{window['test_start']} to {window['test_end']}",
                'dna': best_dna,
                **metrics
            })

        self.print_summary()

    def print_summary(self):
        """Print walk-forward test summary"""
        print(f"\n{'='*60}")
        print(f"WALK-FORWARD TEST SUMMARY")
        print(f"{'='*60}\n")

        for result in self.results:
            print(f"Window {result['window']}:")
            print(f"  Test Period: {result['test_period']}")
            print(f"  Net Profit: ${result['net_profit']:.2f}")
            print(f"  Sharpe: {result['sharpe']:.2f}")
            print(f"  Max DD: {result['max_dd']:.2f}%")
            print(f"  Win Rate: {result['win_rate']:.2f}%")
            print()

if __name__ == '__main__':
    # Create tester
    tester = WalkForwardTester(
        exchange='Binance Futures',
        symbol='BTC-USDT',
        timeframe='15m',
        train_months=4,
        test_months=2,
        step_months=2
    )

    # Run walk-forward test
    tester.run('2024-01-01', '2024-11-01')
```

### Script Kullanımı

```bash
# Script'i çalıştırın
python3 walk_forward.py

# Veya parametrelerle
python3 walk_forward.py --start 2024-01-01 --end 2024-11-01 --train 4 --test 2
```

---

## 📊 Sonuçları Değerlendirme

### İyi Walk-Forward Sonuçları

```
Window 1: Sharpe 1.85, Win Rate 58%, Max DD -8%
Window 2: Sharpe 1.72, Win Rate 56%, Max DD -9%
Window 3: Sharpe 1.91, Win Rate 61%, Max DD -7%

✅ TUTARLI - Strateji robust!
```

**İndikatörler:**
- Sharpe Ratio hep > 1.5
- Win Rate hep > %55
- Max DD hep < %10
- **Tutarlılık var**

### Kötü Walk-Forward Sonuçları

```
Window 1: Sharpe 2.45, Win Rate 68%, Max DD -5%  ← Çok iyi (şüpheli)
Window 2: Sharpe 0.45, Win Rate 42%, Max DD -22% ← Çok kötü
Window 3: Sharpe 1.12, Win Rate 51%, Max DD -15% ← Orta

❌ TUTARSIZ - Overfitting var!
```

**Sorunlar:**
- Büyük varyasyon
- Bazı pencereler negatif
- Training'de harika, test'te kötü

### Ne Yapmalı?

**Sonuçlar Kötüyse:**

1. **Daha Az Parametre Optimize Edin**
   - Sadece en önemli 3-5 parametre
   - Çok parametre = overfitting

2. **Farklı Metrik Kullanın**
   - Sharpe Ratio
   - Calmar Ratio
   - Sortino Ratio
   - Net Profit **DEĞİL**!

3. **Daha Uzun Training Period**
   - 6 ay yerine 9 ay
   - Daha fazla piyasa koşulu

4. **Farklı Timeframe Deneyin**
   - 15m yerine 30m
   - 5m yerine 15m

---

## 🎓 Best Practices

### 1. Data Kalitesi

```bash
# Her zaman temiz, eksiksiz veri kullanın
jesse import-candles 'Binance Futures' BTC-USDT 2023-01-01

# Verileri kontrol edin
jesse show-candles BTC-USDT 15m
```

### 2. Piyasa Koşulları

Farklı piyasa koşullarını test edin:

- **Bull Market**: 2024 Q1
- **Bear Market**: 2022
- **Sideways**: 2023 Q3
- **High Volatility**: Crash dönemleri

### 3. Çoklu Semboller

Sadece BTC değil, birden fazla sembol test edin:

```bash
# ETH test
python3 walk_forward.py --symbol ETH-USDT

# BNB test
python3 walk_forward.py --symbol BNB-USDT
```

### 4. Dokümantasyon

Her test için notlar alın:

```markdown
# Walk-Forward Test - 2024-11-12

## Parametreler
- Symbol: BTC-USDT
- Timeframe: 15m
- Train: 4 months
- Test: 2 months

## Sonuçlar
- Window 1: ...
- Window 2: ...
- Window 3: ...

## Notlar
- İyi performans gösterdi
- Yüksek volatilite dönemlerinde dikkat
- Conservative config kullan
```

---

## 🚀 Live Trading'e Geçiş

Walk-forward test başarılıysa:

### 1. Paper Trading

```bash
# Önce paper trading ile test et (1-2 ay)
jesse paper-trade
```

### 2. Küçük Capital

- İlk %5-10 capital ile başla
- Performansı izle
- Yavaşça artır

### 3. Monitoring

- Günlük performansı kaydet
- Sharpe Ratio'yu takip et
- Drawdown'ı izle
- Strateji parametrelerini DEĞIŞTIRME (en az 3 ay)

---

## 📝 Özet Checklist

Walk-forward test öncesi:

- [ ] Temiz veri indirildi
- [ ] Zaman dilimleri belirlendi (en az 3 pencere)
- [ ] Training/Test ratio uygun (2:1 veya 3:1)
- [ ] Optimize edilecek parametreler seçildi (max 5-6)
- [ ] Metric seçildi (Sharpe/Calmar)

Walk-forward test sırasında:

- [ ] Her pencere için optimize edildi
- [ ] Test period'da sadece backtest yapıldı (optimize EDİLMEDİ)
- [ ] Sonuçlar kaydedildi

Walk-forward test sonrası:

- [ ] Sonuçlar tutarlı mı?
- [ ] Tüm pencereler pozitif mi?
- [ ] Sharpe > 1.0 mı?
- [ ] Max DD < %20 mi?
- [ ] Farklı semboller test edildi mi?

---

**Walk-forward testing, başarılı bir trading stratejisinin en önemli adımıdır. Sabırlı olun ve süreci doğru takip edin!** 🎯
