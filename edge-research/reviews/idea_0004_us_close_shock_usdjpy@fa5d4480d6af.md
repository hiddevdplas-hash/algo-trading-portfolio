**PASS**

Module `strategies/idea_0004_us_close_shock_usdjpy.py` at `fa5d448` (identical to the working tree; `engine/dailybars.py`, `engine/sessions.py`, `engine/timeutil.py`, `engine/inputs.py` also unchanged against that commit), judged against card `ideas/cards/IDEA-0004-us-close-shock-usdjpy.md` v1 at the same commit.

Anchored average: **none.** The signal is a ratio of two closes (09:00 and 16:00 New York) divided by a trailing 60-session SD. No average of prices since an anchor, so no A17.6 hold.

No market data was loaded; everything below is from reading the code and from synthetic random-walk bars. No project file was written.

## Findings (none is a fail)

1. **Lines 90, 126, 131 — guards not on the card.** `cc > 0`, `cref > 0` and `sd > 0 else NaN` are not stated on the card. Each can only turn a non-positive price or a zero SD into "no value", never into a trade. No fix needed; a one-line mention on the card at its next version would close it.
2. **Line 137 — dead conditional.** `if len(zs) == 2` is always true (a NaN is appended for an invalid index). Behaviour is right: one invalid index gives s = NaN and no trade, which is the card's "s = (z_US500 + z_USTEC) ÷ 2". Cosmetic.
3. **Line 144 — unreachable test.** `sv == 0` cannot matter for the grid (k ≥ 0.75). Cosmetic.
4. **Lines 97–98 against the card's wording on short sessions.** The card says US holidays and short sessions "give no move or a small one". The code measures 09:00 → 16:00 New York whenever both context bars exist, so an early-close day on which the CFD trades to 16:00 gives an ordinary move. The rule is the same; only the card's expectation is loose. No code change.
5. **Line 109 — first days of the ATR.** The Wilder ATR is seeded on the first 14 New York days of the bars handed in, and day 0 may be partial. That depends on the history start only, never on later bars, and has decayed long before `first_ms` given the 60-session warm-up. Note only.

## Notes for the gatekeeper (only real bars can settle; left unanswered)

- **Sessions lost to the exact-close rule (line 90).** How many are dropped because the US500 / USTEC h1 bar does not close exactly at the USDJPY bar's 09:00 or 16:00 New York close (grid offsets, data holes, holidays)? This drives the trade count (card: about 58 a year).
- **Pre-close entry block.** Do any entries (20:00 / 21:00 New York, Monday–Thursday) fall within 2 hours before a USDJPY close of 2 hours or more around holidays (24 and 31 December)? The engine would drop and count them. None is possible on a normal week.

## Synthetic test

39,972 h1 bars, 2016–2022, FX week, with:
- 0.4% of traded bars missing;
- context on an index schedule with no 17:00–18:00 New York bar;
- 52 synthetic US holidays without a 16:00 bar;
- 0.3% of context bars missing and two 4-day holes per index;
- context aligned with a verbatim copy of `engine.inputs.align`.

Results:
- **Independent re-implementation** (python datetimes and zoneinfo, raw unaligned context bars looked up by their own close time, own daily ATR): 0 side and 0 stop mismatches at each k.

  | k | entries |
  |---|---|
  | 0.75 | 330 |
  | 1.0 | 186 |
  | 1.25 | 92 |

  The grid is nested.
- **Truncation:** 1,297 cuts (400 random, every bar of 12 Mar – 2 Apr 2021 and 25 Oct – 8 Nov 2019, each of the first 150 entry bars and the bar after): 0 mismatches in side, stop and exit flags.
- **Future perturbation:** all traded and context prices after bar m scrambled, 90 points: 0 mismatches up to m.
- **Entry clocks:**

  | clock | entry closes at |
  |---|---|
  | Tokyo | 10:00 only, Tuesday–Friday |
  | New York | 20:00 / 21:00, Monday–Thursday |
  | Amsterdam | 02:00 / 03:00 |

  0 entries inside 22:45 → 00:15 Amsterdam; at most 1 entry a day.
- **US-only DST weeks:** 13 entries, all 10:00 Tokyo = 01:00 UTC = 02:00 Amsterdam. The module's 09:00 / 16:00 New York masks match zoneinfo on 3,335 of 3,335 anchor bars, 0 on a wrong clock.
- **Exit:** flag set on every bar closing 08:00 New York and on no other; `exit_long` equals `exit_short`. Entry to next exit bar is 11 h (117 entries) or 12 h (68); one 36 h case where the synthetic 08:00 bar was missing, which the class-A flat covers as the card says.

## Per area

1. **Bar timing: clean.** No negative shift, no `.iloc[-1]`, no centred window. The reference close, session close, z-score and stop all sit at or before bar i. Scaling every traded bar after the last 17:00 New York, or every context bar after the 16:00 close, leaves the entry unchanged.
2. **Full-period statistics: clean.** The SD is over the previous 60 valid moves of that index, read before the current move is appended (lines 128–134). A +10% change to one session's close changes nothing before that session's own entry.
3. **Higher timeframes / daily bars: clean.** The ATR index is `dailybars.aligned` `d_index`: only days whose 17:00 New York end is at or before the bar's close, 3–4 hours before every entry. The Wilder recursion uses days 0..j only.
4. **Calendar and news: clean.** No calendar or series is read.
5. **Data range: clean.** No file, network or loader access; imports are numpy and the three engine helpers.
6. **Card match: clean.** k default 1.0; fixed 0.75 × ATR(14), 60 sessions, 12 hours, 10:00 Tokyo, 08:00 New York, the 09:00 reference bar, once per session, Monday skipped by freshness, USDJPY and h1 enforced. Nothing on the card is missing; findings 1–4 are the only differences.
7. **Prop rules and blocked windows: clean.** Every entry has a finite positive stop, market orders only, at most one a day, no grid or martingale. No entry can fall in the nightly block. The pre-close block is the second gatekeeper note.
8. **Tick volume: clean.** The module never reads `bars["vol"]`; output is identical with the key removed or scrambled (`dailybars` sums it into a field the module doesn't use).
8a. **Anchored averages: clean.** None present. Session clocks come from `engine.sessions` (cash open floored to the hour, cash close), not hard-coded.
9. **Context symbols: clean.**
   - Declared list: only US500 and USTEC, by name, matching the card's row; never traded or used as a price, stop, grid axis or parameter.
   - Alignment: values are taken only where the context `close_ms` equals the traded bar's `close_ms`, so each close is labelled by its own close time.
   - Staleness: as the card states (exact close, age 0); with every US500 value made 1 hour stale there are 0 entries.
   - NaN: with USTEC all NaN there are 0 entries; no entry follows a synthetic holiday or a session lacking either anchor bar. NaN leads to `continue`, never to the other side.
   - Outside series: none, matching the card.
10. **Currency-strength indices: clean.** Not used; the card has no such row.

Test script: `<scratchpad>`, run with `~/.venvs/fastbt/bin/python` on a copy of the module taken from `git show fa5d448`.
