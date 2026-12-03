VERDICT: PASS

Module: <repo>/strategies/idea_1031_cot_crowded_speculator_unwind.py
Card: <repo>/ideas/cards/IDEA-1031-cot-crowded-speculator-unwind.md (v1)
Both are committed and unchanged at 8b4555e (merged in 79e7531). Judged by reading the code only: no backtest, no market data, nothing after 2024-12-31 read.

No leak and no rule the card doesn't state. Four notes follow; none is a fail, and N1 is the only one worth a one-line card fix before the first run.

## Notes (not fails)

**N1. Lines 83-86 against card line 64: warm-up is one report earlier than the card's wording.**
- The card says "only reports released since the bars start".
- At bar 0 the aligned series already holds the last report released before the first bar (the store goes back to 2010), and the module records it as report 1.
- Effect: the first possible entry is one week earlier than the wording implies. No future data is involved.
- Smallest fix: change the card to "the report in force at the first bar and every later one" (no result exists yet), or skip a report whose `release_ms < cms[0] - 3_600_000` in the module.

**N2. Lines 98 and 34: the 14-day limit is measured from release time, not from the as-of date.**
- This matches the module docstring and the card's "(a shutdown gap)", and the gap itself is blocked correctly (no entries from about 4 Jan to 1 Feb 2019).
- During the catch-ups, positions that are 3-5 weeks old by as-of date count as fresh: 1 Feb to 8 Mar 2019, and 24 Feb to 21 Mar 2023 (the ION incident).
- That is point-in-time correct, because it was the latest public report. But the card does not say "age since release", and the percentile in those weeks ranks week-old-plus positions.
- Smallest fix: add "age = time since release" to card line 65. No code change.

**N3. Lines 83-84: the `vl + vs > 0` guard is not on the card.**
- It only prevents a division by zero; a zero-sum report is not recorded and gives no entry (via `rl[i] != last_rel` on line 98).
- It is harmless and cannot occur for these five markets. No fix needed.

**N4. Entries that rely on the engine's blocks (check 7).**
- The 16:00 New York decision is 22:00 Amsterdam (21:00 in the clock-change gap weeks), outside the 22:45-00:15 block, and Fridays are skipped in the module (line 94).
- What remains is the engine's pre-close block (2 h before a close that starts a break of 2 h or more): Monday-to-Thursday signals before holiday or early closes (for example 24 and 31 December, the Thursday before Good Friday) will be dropped by the engine and counted.
- That is a handful a year at most. Reported so the dropped-signal count is read correctly; no fix.

## Per area

1. **Bar timing: clean.**
   - `c[i]`, `h`/`lo[i-23:i+1]` are used only for a market intent at bar i's close.
   - `prev_closes` is taken before the current close is appended (lines 90-91).
   - No `shift(-k)`, negative look-forward, centred window or full-array `.iloc[-1]`.
   - Lists are built in one forward pass.

2. **Full-period statistics: clean.**
   - P (line 101) is `xs[-53:-1] < xs[-1]`: the 52 previously recorded reports, current excluded, strictly below, as the card states.
   - D is the trailing 20 decision-bar ranges, current included.

3. **Higher timeframes: clean.**
   - The "daily close" is the close of the h1 bar whose `close_ms` is 16:00 New York (via `engine.timeutil.local_ms`, DST-aware); no resampling.
   - The weekday formula on line 75 is correct (0 = Monday).

4. **Calendar and news: clean.** No calendar read.

5. **Data range: clean.**
   - No file, network or loader access.
   - `engine/series.py` `align` drops releases at or after 2025-01-01 UTC.

6. **Card match: clean apart from N1-N3.**
   - Defaults q 0.20 and N 10; grid 3 x 3 = 9.
   - Market codes and the USDJPY sign of -1.
   - 52 reports, 14 days, 16:00 New York, Monday-Thursday entries with Friday recorded, 24-bar range over 20 decision bars, 72 h hold, no target, market order: all as on the card.
   - Sign logic checked for USDJPY: crowded long JPY plus a USDJPY close above the N-day high gives a buy of USDJPY, as the card says.

7. **Prop rules: clean.**
   - Every intent has `sl_dist` = D, finite and positive (lines 115-118).
   - One intent per bar, no grid or martingale.
   - See N4 for blocked-window entries.

8. **Tick volume: clean.** `bars["vol"]` is not read.

9. **Outside series: clean.**
   - *Declared list:* only the traded symbol's two declared columns are read, by fixed name through `ctx["series"]`.
   - *Release timing:* a report is recorded at the first bar where long and short share a new `release_ms`, and `align` uses "released strictly before the close". The Friday 15:30 release is first seen at Friday's 16:00 bar (no entry) and first traded on Monday; holiday-shifted and catch-up releases follow their actual dates.
   - *Report sequence:* I checked every in-sample revised week (2014-03, 2014-11, 2015-06 twice, 2017-03, 2017-05, 2017-12, 2018-09, 2019-03, 2019-10) and the 2019 and 2023 catch-ups in `engine/series.py`. Each release time is distinct and precedes the next report's release, so no report is skipped or double-counted by the `rl[i] != last_rel` test.
   - *NaN and staleness:* a NaN value, mismatched release times, `age < 0` or `age > 14 d` all lead to `continue` (line 98), which is no entry, never the other side.
   - *Card requirements:* it fixes Legacy, non-commercial, futures only and the contract mapping, says "current vintage", and uses a 52-report percentile of a level (A14 §2.3b).
   - No context symbols.

10. **Currency-strength indices: not used** (`ctx["fx_index"]` is not read; the card has no index row).