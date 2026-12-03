# Noise test: EURUSD, spread 0.2 pips, 3 runs per cell

| probe | tf | noise (× spread) | same bar | within ±1 bar |
|---|---|---|---|---|
| EMA20/50 cross | m5 | 0.25 | 95.2% | 99.5% |
| EMA20/50 cross | m5 | 0.5 | 89.9% | 98.7% |
| EMA20/50 cross | m5 | 1 | 81.3% | 97.3% |
| Donchian20 break | m5 | 0.25 | 95.2% | 96.0% |
| Donchian20 break | m5 | 0.5 | 92.0% | 94.3% |
| Donchian20 break | m5 | 1 | 84.9% | 91.4% |
| Fractal(2) | m5 | 0.25 | 87.5% | 89.5% |
| Fractal(2) | m5 | 0.5 | 81.1% | 87.3% |
| Fractal(2) | m5 | 1 | 69.7% | 83.3% |
| EMA20/50 cross | m15 | 0.25 | 95.4% | 99.0% |
| EMA20/50 cross | m15 | 0.5 | 92.6% | 98.1% |
| EMA20/50 cross | m15 | 1 | 85.6% | 96.8% |
| Donchian20 break | m15 | 0.25 | 97.4% | 97.7% |
| Donchian20 break | m15 | 0.5 | 95.6% | 97.0% |
| Donchian20 break | m15 | 1 | 91.8% | 95.1% |
| Fractal(2) | m15 | 0.25 | 92.5% | 93.7% |
| Fractal(2) | m15 | 0.5 | 88.1% | 92.2% |
| Fractal(2) | m15 | 1 | 80.4% | 89.4% |
| EMA20/50 cross | h1 | 0.25 | 98.9% | 100.0% |
| EMA20/50 cross | h1 | 0.5 | 96.6% | 100.0% |
| EMA20/50 cross | h1 | 1 | 95.5% | 100.0% |
| Donchian20 break | h1 | 0.25 | 99.4% | 99.4% |
| Donchian20 break | h1 | 0.5 | 98.5% | 98.8% |
| Donchian20 break | h1 | 1 | 96.7% | 98.1% |
| Fractal(2) | h1 | 0.25 | 97.6% | 98.0% |
| Fractal(2) | h1 | 0.5 | 95.2% | 97.3% |
| Fractal(2) | h1 | 1 | 91.2% | 95.9% |
