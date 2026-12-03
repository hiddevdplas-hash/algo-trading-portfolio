# Feed comparison: USDJPY (A: USDJPY_m5_20140119) vs USDJPY (B: USDJPY_m5_20200401)

- overlap: 2020-04-02 → 2021-06-29
- B's clock shift to match A: **+0 h**
- m5 bars: A 92,555, B 92,352, both 92,196 (A only 359, B only 156)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.00 | 0.40 |
| 95th pct | 0.40 | 0.70 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.20 | 0.40 | 13.60 | – |
| high | 0.20 | 0.40 | 12.60 | – |
| low | 0.20 | 0.50 | 10.80 | – |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 1,936 | 1,930 | 66.3% | 85.7% |
| Donchian20 break | m5 | 10,281 | 10,239 | 88.4% | 93.6% |
| Fractal(2) | m5 | 22,145 | 22,162 | 78.8% | 86.9% |
| EMA20/50 cross | m15 | 598 | 610 | 77.1% | 94.5% |
| Donchian20 break | m15 | 3,350 | 3,327 | 91.0% | 94.2% |
| Fractal(2) | m15 | 7,750 | 7,820 | 84.7% | 91.3% |
| EMA20/50 cross | h1 | 156 | 152 | 80.1% | 97.4% |
| Donchian20 break | h1 | 832 | 826 | 96.0% | 97.4% |
| Fractal(2) | h1 | 2,035 | 2,042 | 88.6% | 94.4% |
