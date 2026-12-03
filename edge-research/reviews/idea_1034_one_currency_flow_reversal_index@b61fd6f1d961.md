VERDICT: PASS

Module strategies/idea_1034_one_currency_flow_reversal_index.py against card ideas/cards/IDEA-1034-one-currency-flow-reversal-index.md, both at b61fd6f, working tree clean.

No look-ahead, no repaint; code matches the card's formulas, defaults and grid. One card statement is contradicted by the data (finding 1): not a leak; the reviewer would correct the card text before the screen job.

## How checked
- Read the module, card, engine/STRATEGY-API.md, DESIGN A16 §1, engine/fxindex.py, engine/timeutil.py.
- Synthetic random-walk indices (no market data, no backtest): prefix test on 8 truncated lengths, 0 mismatches; brute-force recompute of all 142 entries across 7 pairs agrees (X, thresholds, direction); 0 entries / exit flags on any bar whose 42-level lookback holds a NaN or crosses segment_start, first valid bar = segment_start + 480 + L; every entry has a stop and hold_ms 4 h; at most 1 entry per bar; minimum gap between entries 5 bars.
- Compared h1 bar timestamps of the 7 traded pairs through the engine loader up to 2024-12 (timestamps only).

## Findings
1. Card claim "all seven pairs see the same history" is not true on the real bars (card lines 100-103; module lines 45-50, 63-66, 113-115). Not a leak.
   - Indices are aligned to each pair's own h1 bars; lags (i-L, i-24d, the 4-bar block) count in that pair's own bar index.
   - Each of the other six pairs lacks 39-50 bars that EURUSD has (of ≈ 68,200). On 1.7% (GBPUSD, USDJPY) to 4.9% (NZDUSD) of common bars, "bar i-484" is a different timestamp than EURUSD's, so s_c, sometimes m_c and the block history can differ between the seven modules. A card signal on a bar a pair lacks does not block that pair.
   - "At most one entry per bar" and "two positions never overlap / no currency long and short at once" hold only approximately (USD in every pair → an overlap is a USD conflict).
   - Smallest fix (card text only, before the first run): state that bar positions are counted on each traded pair's own h1 bars, so the seven modules can disagree on a few percent of bars, and that the no-overlap claim is approximate and measured by the gatekeeper's A16 §1.5 opposite-position share. An exact fix needs a common bar grid from the engine owner.
2. Subset flag (A16 §1.4), as the card expects: declared `all`; the seven traded pairs together cover all 8 currencies. Per pair the signal uses all 8 indices (six crosses per currency, USD-quiet filter, cross-currency argmax), so not own-price in substance. The gatekeeper decides.
3. A16 lookback form (first index card; lines 63-68): the usual move uses lagged differences level[i-24d] - level[i-24d-L], each the difference of two allowed differences with j ≤ 480 + L; the card states the lookback as 480 + L, and line 62 guards the whole span against segment_start for every currency. Read as within A16 §1.1; a stricter reading would be a rule decision.
4. Minor: tie rule for largest |z| is first in CCYS order (line 102), not on the card (measure zero); parameter validation k > 0, L >= 1 (line 85) not on the card; "same hour on the previous 20 trading days" is by bar position (24 bars), as the card says.

## Per area
1. Bar timing: clean (index ≤ i only; _lag shifts backwards only).
2. Full-period statistics: clean (trailing 20-sample RMS over d = 1..20, current move excluded; ATR trailing 24-bar mean).
3. Higher timeframes: none (h1 enforced, line 83).
4. Calendar and news: clean.
5. Data range: clean (only bars and ctx["fx_index"]).
6. Card match: clean apart from finding 1. Defaults k 2.0, L 4; grid 3 × 3 = 9; fixed constants on the card (20 days, 24-bar step, |z_USD| < 1.0, 4-bar block, 4 h hold, 1.5 × ATR(24), 03:00-12:00 NY Mon-Fri by bar close); entry direction, z-exit signs and no target match; blocked / engine-dropped signals still block the next 4 bars, as the card states.
7. Prop rules: clean.
8. Tick volume: clean.
9. Context / outside series: none declared, none read.
10. Currency indices: declared only (all 8, matching `all`); lookback clean (finding 3); no nan-skipping; NaN → no entry; conflict rule and volatility-ranking note on the card (lines 92-103), its supporting claim needs finding 1's correction; subset flag raised (finding 2).
