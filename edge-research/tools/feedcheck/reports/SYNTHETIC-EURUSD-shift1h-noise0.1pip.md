# Feed comparison: EURUSD (A: EURUSD_m5_20180101) vs EURUSD (B: B_EURUSD)

- overlap: 2023-07-02 → 2023-09-29
- B's clock shift to match A: **-1 h**
- m5 bars: A 18,709, B 18,709, both 18,709 (A only 0, B only 0)

| spread (pips / points) | A | B |
|---|---|---|
| median | 0.20 (fixed: m1-bar export) | 0.55 |
| 95th pct | 0.20 | 1.01 |

| m5 price difference A − B | median abs (pips) | 95th pct | max | median abs ÷ median spread |
|---|---|---|---|---|
| close | 0.10 | 0.20 | 0.60 | 0.40 |
| high | 0.10 | 0.20 | 0.50 | 0.40 |
| low | 0.10 | 0.20 | 0.50 | 0.40 |

| signal probe | tf | signals A | signals B | same bar | within ±1 bar |
|---|---|---|---|---|---|
| EMA20/50 cross | m5 | 378 | 384 | 81.4% | 97.4% |
| Donchian20 break | m5 | 2,316 | 2,351 | 91.3% | 95.1% |
| Fractal(2) | m5 | 4,407 | 4,516 | 80.8% | 87.7% |
| EMA20/50 cross | m15 | 135 | 135 | 97.1% | 100.0% |
| Donchian20 break | m15 | 743 | 750 | 96.2% | 97.7% |
| Fractal(2) | m15 | 1,547 | 1,590 | 89.4% | 92.3% |
| EMA20/50 cross | h1 | 29 | 27 | 86.7% | 93.1% |
| Donchian20 break | h1 | 186 | 189 | 97.4% | 97.4% |
| Fractal(2) | h1 | 407 | 404 | 97.3% | 98.8% |
