# Feed comparison: AUDUSD (A: AUDUSD_m5_20140119) vs AUDUSD (B: AUDUSD_m5_20200401)

- overlap: 2020-04-02 → 2021-06-29
- B's clock shift to match A: **+0 h**
- m5 bars: A 92,563, B 92,365, both 92,204 (A only 359, B only 161)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.20 | 0.50 |
| 95th pct | 0.40 | 0.90 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.20 | 0.50 | 10.90 | 1.00 |
| high | 0.20 | 0.50 | 14.90 | 1.00 |
| low | 0.20 | 0.50 | 22.70 | 1.00 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 1,873 | 1,893 | 72.0% | 90.0% |
| Donchian20 break | m5 | 11,041 | 10,924 | 89.6% | 94.9% |
| Fractal(2) | m5 | 22,375 | 22,338 | 80.2% | 88.1% |
| EMA20/50 cross | m15 | 610 | 612 | 81.3% | 95.5% |
| Donchian20 break | m15 | 3,503 | 3,487 | 92.5% | 95.8% |
| Fractal(2) | m15 | 7,832 | 7,828 | 86.9% | 92.8% |
| EMA20/50 cross | h1 | 147 | 145 | 86.0% | 98.6% |
| Donchian20 break | h1 | 893 | 889 | 96.0% | 97.8% |
| Fractal(2) | h1 | 2,031 | 2,030 | 89.6% | 93.9% |
