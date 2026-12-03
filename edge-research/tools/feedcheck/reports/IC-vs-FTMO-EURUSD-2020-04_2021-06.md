# Feed comparison: EURUSD (A: EURUSD_m5_20180101) vs EURUSD (B: EURUSD_h1_20200401)

- overlap: 2020-04-02 → 2021-06-30
- B's clock shift to match A: **+0 h**
- m5 bars: A 92,873, B 92,677, both 92,532 (A only 341, B only 145)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.20 (fixed: m1-bar export) | 0.40 |
| 95th pct | 0.20 | 0.60 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.20 | 0.50 | 11.10 | 0.50 |
| high | 0.20 | 0.40 | 12.70 | 0.50 |
| low | 0.20 | 0.50 | 14.60 | 0.50 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 1,858 | 1,820 | 73.1% | 89.0% |
| Donchian20 break | m5 | 10,789 | 10,694 | 90.1% | 94.6% |
| Fractal(2) | m5 | 22,359 | 22,334 | 80.2% | 87.8% |
| EMA20/50 cross | m15 | 535 | 543 | 85.2% | 96.4% |
| Donchian20 break | m15 | 3,386 | 3,397 | 93.4% | 95.8% |
| Fractal(2) | m15 | 7,845 | 7,813 | 86.3% | 92.6% |
| EMA20/50 cross | h1 | 141 | 143 | 83.2% | 97.2% |
| Donchian20 break | h1 | 854 | 858 | 96.8% | 98.4% |
| Fractal(2) | h1 | 2,031 | 2,023 | 89.0% | 95.1% |
