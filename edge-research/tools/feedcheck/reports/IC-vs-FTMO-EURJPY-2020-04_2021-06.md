# Feed comparison: EURJPY (A: EURJPY_m5_20140119) vs EURJPY (B: EURJPY_m5_20200401)

- overlap: 2020-04-02 → 2021-06-29
- B's clock shift to match A: **+0 h**
- m5 bars: A 92,595, B 92,407, both 92,277 (A only 318, B only 130)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.20 | 0.70 |
| 95th pct | 0.60 | 1.40 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.30 | 0.70 | 20.90 | 1.50 |
| high | 0.30 | 0.70 | 15.60 | 1.50 |
| low | 0.30 | 0.80 | 36.90 | 1.50 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 1,906 | 1,892 | 62.0% | 84.9% |
| Donchian20 break | m5 | 10,375 | 10,324 | 87.2% | 92.5% |
| Fractal(2) | m5 | 23,333 | 23,216 | 79.5% | 88.4% |
| EMA20/50 cross | m15 | 614 | 592 | 71.3% | 90.8% |
| Donchian20 break | m15 | 3,329 | 3,340 | 89.4% | 92.8% |
| Fractal(2) | m15 | 7,904 | 7,939 | 84.3% | 92.2% |
| EMA20/50 cross | h1 | 154 | 156 | 72.2% | 93.8% |
| Donchian20 break | h1 | 857 | 863 | 93.5% | 97.0% |
| Fractal(2) | h1 | 2,043 | 2,051 | 84.7% | 93.0% |
