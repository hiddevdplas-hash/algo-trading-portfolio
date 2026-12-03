# Feed comparison: USTEC (A: USTEC_m5_20140921) vs US100.cash (B: US100.cash_m5_20250623)

- overlap: 2025-07-01 → 2026-10-30
- B's clock shift to match A: **+0 h**
- m5 bars: A 94,918, B 93,952, both 93,915 (A only 1,003, B only 37)

| spread (pips / points) | A | B |
|---|---|---|
| median | 10.00 | 15.00 |
| 95th pct | 10.00 | 19.50 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 3.20 | 8.50 | 156.70 | 0.32 |
| high | 2.50 | 6.50 | 287.80 | 0.25 |
| low | 3.70 | 10.70 | 330.60 | 0.37 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 1,747 | 1,713 | 71.4% | 90.7% |
| Donchian20 break | m5 | 11,860 | 11,687 | 94.6% | 98.0% |
| Fractal(2) | m5 | 24,205 | 24,005 | 91.7% | 95.5% |
| EMA20/50 cross | m15 | 646 | 638 | 92.2% | 97.5% |
| Donchian20 break | m15 | 4,063 | 4,051 | 97.6% | 98.7% |
| Fractal(2) | m15 | 8,146 | 8,157 | 94.7% | 97.4% |
| EMA20/50 cross | h1 | 138 | 138 | 94.4% | 100.0% |
| Donchian20 break | h1 | 1,017 | 1,010 | 97.8% | 99.7% |
| Fractal(2) | h1 | 1,994 | 2,006 | 96.9% | 98.6% |
