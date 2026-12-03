# Feed comparison: GBPUSD (A: GBPUSD_m5_20140119) vs GBPUSD (B: GBPUSD_m5_20200401)

- overlap: 2020-04-02 → 2021-06-29
- B's clock shift to match A: **+0 h**
- m5 bars: A 92,534, B 92,353, both 92,177 (A only 357, B only 176)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.20 | 1.00 |
| 95th pct | 0.60 | 1.70 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.40 | 1.00 | 21.20 | 2.00 |
| high | 0.40 | 1.00 | 16.60 | 2.00 |
| low | 0.40 | 1.00 | 21.90 | 2.00 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 1,799 | 1,805 | 66.4% | 86.0% |
| Donchian20 break | m5 | 10,822 | 10,740 | 88.5% | 93.9% |
| Fractal(2) | m5 | 23,006 | 22,746 | 78.0% | 88.3% |
| EMA20/50 cross | m15 | 593 | 591 | 80.2% | 96.0% |
| Donchian20 break | m15 | 3,487 | 3,503 | 91.6% | 94.5% |
| Fractal(2) | m15 | 7,997 | 7,940 | 83.9% | 92.2% |
| EMA20/50 cross | h1 | 165 | 171 | 75.9% | 93.1% |
| Donchian20 break | h1 | 901 | 896 | 95.1% | 97.0% |
| Fractal(2) | h1 | 2,035 | 2,014 | 85.7% | 93.5% |
