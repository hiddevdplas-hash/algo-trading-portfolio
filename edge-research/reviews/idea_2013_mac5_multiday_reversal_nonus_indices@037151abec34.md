VERDICT: FAIL

Reviewed: `<repo>/strategies/idea_2013_mac5_multiday_reversal_nonus_indices.py` (on main, last commit fdbba1f) against `<repo>/ideas/cards/IDEA-2013-mac5-multiday-reversal-nonus-indices.md` (v1), `engine/STRATEGY-API.md` and `engine/kernel.py`. The ledger has no IDEA-2013 rows yet, so no results are voided.

## The one finding (card match)
**strategies/idea_2013_mac5_multiday_reversal_nonus_indices.py:89.** The card's signal rules say "No signal before 64 counted days exist." The code is `for j in range(_SIG_N, m):` with `_SIG_N = 60`. The first z is at mark index 60, which is the 61st counted day. So signals start 3 counted days earlier than the card allows.
- **Does it matter?** STOXX50's store data starts in 2014-12, inside the period (research start 2014-11-01). Its first 3 eligible marks can trade, which the card forbids. UK100 and JP225 have data from 2014-09-21, so the warm-up may or may not cover the gap.
- **Size:** only a few trades in total. Still, the code doesn't do what the card declares.
- **Smallest fix:** change the loop start to `range(_SIG_N + 3, m)` (first signal at mark index 63, the 64th counted day). Add a comment that names the card rule. The alternative is a card amendment to 61 before any run, but the card is the spec, so fix the code.

## Other areas
- **Bar timing:** clean. The mark is the close of the m15 bar that ends at the cash close. r, S and sigma use marks up to the current one only (window r[j-59..j], S from r[j-3..j]). The stop uses sigma and C at the mark close. Entries are gated on `open_ms >= first_ms`. There is no shift(-k), no centred window and no `.iloc[-1]`. The time-zone offset is looked up per UTC hour, which is correct because London and Berlin change clocks at 01:00 UTC and Tokyo has no DST. The JP225 switch to 15:30 from 2024-11-05 is keyed on the local close date.
- **Exit and re-entry on the same mark:** clean. In the kernel, the old trade's exit flag at bar i fires on the first tick at or after bar i's close. `free_from = ex` lets the new intent go live on that same tick. The new trade's bar-close scan starts at the first bar whose close is after the fill, so the entry bar's own exit flag doesn't close the new trade. This matches the card: the old trade exits, the new one enters on the same bar, same-direction signals re-enter.
- **Full-period statistics:** clean. sigma is a trailing 60-mark sample SD (ddof=1), as the card states, not the paper's full-sample sigma.
- **Higher timeframes:** clean. There are none. The daily marks are built from closed m15 bars.
- **Calendar and news:** clean. No calendar is read.
- **Data range:** clean. There is no file, network or Exports access, and no date past 2024-12-31 (the only hard-coded date is 2024-11-05).
- **Card match (everything else):**
  - Symbols, clocks, the same-local-date rule and the 24/31 Dec skip for UK100 and STOXX50 only match the card.
  - Weights 4/3/2/1, sqrt(30), 60-return sigma including r_d, stop 3.0 x sigma x C, no target, exit at every counted mark and the 6-day backstop all match.
  - Parameters z_min (default 0.5) and long_only (default 0) match. The grid {0.5, 1.0, 1.5} x {0, 1} is the job's job. Every fixed constant is declared on the card as fixed.
- **Prop rules:** clean. Every entry has `sl_dist > 0` (requires sigma > 0 and finite z). One position per symbol: an exit at each mark comes before any new entry. No grid or martingale. Marks fall at 16:30 London, 17:30 Berlin and 15:00/15:30 Tokyo, so none are inside the rollover or Friday-close windows. Class C, news and entry blocks are left to the engine.
- **Tick volume:** clean. `bars["vol"]` is never read.

A FAIL means no result of this module counts until a fixed version passes review.