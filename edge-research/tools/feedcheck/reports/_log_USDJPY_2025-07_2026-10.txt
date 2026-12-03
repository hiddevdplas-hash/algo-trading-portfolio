# Feed comparison: USDJPY (A: USDJPY_m5_20140119) vs USDJPY (B: USDJPY_m5_20200401)

- overlap: 2025-07-01 → 2026-10-30
- B's clock shift to match A: **+0 h**
- m5 bars: A 99,776, B 99,151, both 99,057 (A only 719, B only 94)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.10 | 0.50 |
| 95th pct | 0.20 | 1.20 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.30 | 0.60 | 10.30 | 3.00 |
| high | 0.30 | 0.60 | 9.40 | 3.00 |
| low | 0.30 | 0.70 | 14.40 | 3.00 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 2,087 | 2,077 | 68.2% | 87.5% |
| Donchian20 break | m5 | 11,773 | 11,509 | 88.8% | 95.7% |
| Fractal(2) | m5 | 24,732 | 24,737 | 81.5% | 89.0% |
| EMA20/50 cross | m15 | 645 | 655 | 90.9% | 96.7% |
| Donchian20 break | m15 | 3,763 | 3,740 | 93.5% | 96.4% |
| Fractal(2) | m15 | 8,520 | 8,552 | 87.2% | 93.2% |
| EMA20/50 cross | h1 | 176 | 176 | 92.3% | 100.0% |
| Donchian20 break | h1 | 943 | 933 | 96.2% | 98.1% |
| Fractal(2) | h1 | 2,225 | 2,233 | 92.3% | 97.0% |
