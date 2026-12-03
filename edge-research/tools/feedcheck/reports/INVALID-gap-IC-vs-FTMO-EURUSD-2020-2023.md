# Feed comparison: EURUSD (A: EURUSD_m5_20180101) vs EURUSD (B: EURUSD_h1_20200401)

- overlap: 2020-04-01 → 2023-12-29
- B's clock shift to match A: **+0 h**
- m5 bars: A 279,860, B 93,285, both 93,140 (A only 186,720, B only 145)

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
| EMA20/50 cross | m5 | 5,562 | 1,831 | 26.8% | 30.8% |
| Donchian20 break | m5 | 32,935 | 10,748 | 30.6% | 31.6% |
| Fractal(2) | m5 | 67,593 | 22,495 | 28.6% | 30.5% |
| EMA20/50 cross | m15 | 1,774 | 543 | 27.2% | 29.6% |
| Donchian20 break | m15 | 10,657 | 3,418 | 30.6% | 31.1% |
| Fractal(2) | m15 | 23,506 | 7,858 | 30.3% | 31.8% |
| EMA20/50 cross | h1 | 452 | 144 | 27.6% | 31.0% |
| Donchian20 break | h1 | 2,638 | 864 | 32.0% | 32.3% |
| Fractal(2) | h1 | 6,068 | 2,036 | 31.1% | 32.5% |
