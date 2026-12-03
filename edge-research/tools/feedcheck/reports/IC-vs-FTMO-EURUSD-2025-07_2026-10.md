# Feed comparison: EURUSD (A: EURUSD_m5_20140119) vs EURUSD (B: EURUSD_h1_20200401)

- overlap: 2025-07-01 → 2026-10-30
- B's clock shift to match A: **+0 h**
- m5 bars: A 99,824, B 99,185, both 99,122 (A only 702, B only 63)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.00 | 0.10 |
| 95th pct | 0.20 | 0.40 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.10 | 0.30 | 9.90 | – |
| high | 0.10 | 0.30 | 8.40 | – |
| low | 0.10 | 0.30 | 13.30 | – |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 2,013 | 2,003 | 70.1% | 89.9% |
| Donchian20 break | m5 | 12,152 | 11,855 | 89.5% | 95.9% |
| Fractal(2) | m5 | 23,908 | 23,863 | 81.3% | 87.9% |
| EMA20/50 cross | m15 | 667 | 661 | 88.9% | 98.2% |
| Donchian20 break | m15 | 3,783 | 3,812 | 94.0% | 96.7% |
| Fractal(2) | m15 | 8,385 | 8,386 | 87.8% | 92.9% |
| EMA20/50 cross | h1 | 148 | 148 | 96.0% | 98.7% |
| Donchian20 break | h1 | 845 | 851 | 95.8% | 97.7% |
| Fractal(2) | h1 | 2,188 | 2,162 | 90.8% | 94.5% |
