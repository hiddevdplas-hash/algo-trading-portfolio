# Sceptic re-check: A31 DRAFT v2, 2026-12-03

**Verdict: PROCEED WITH FLAGS.** R1–R8 are resolved in substance. One sentence in v2 is now wrong (N1), and five one-line gaps remain (N2–N6); all should be written in before the commit. Option (c) is not a loophole on the false-admission rate, but it needs four more lines (C1–C4) if chosen. **For E5 I recommend (a).**

I read no market data, store, `runs/` or ledger. v2's `synthetic.py` reproduces every new figure (pair 12 / 23 / 31 / 42%; lifecycle 12 · 64 · 24% at zero edge). My own checks are in `<scratchpad>`.

## (a) R1–R8

| | status |
|---|---|
| R1 | Resolved as a choice (E5); see (b). |
| R2 | Resolved. Overrides named, stress rows in k, engine work listed as separate decisions. |
| R3 | Resolved. S* is cut and item 3 says so plainly. |
| R4 | Resolved, and U3 now works on sparse streams (below). It introduced N1. |
| R5 | Resolved (base defined, extension runs, `combine` for both, stored stream). |
| R6 | Resolved, with gaps N2 and N3. |
| R7 | Resolved, with gap C2 for the pair. |
| R8 | Resolved, with gap N4. |

**U3's new form, checked (my simulation, 40 trades a year):**

| share of the addition's losing trades placed on base losing days | U3 passes |
|---|---|
| none (independent) | 97% |
| 30% | 55% |
| 50% | 11% |
| all | 0% |

## New errors and gaps from the fixes

**N1. E2's "With U3, the effective limit is about 0.2" is now false.**
- That was true of v1's U3. With "+15 pp" on streams that move every day, U3 passes 100% at correlation 0.2, 96% at 0.3, 62% at 0.4 and 10% at 0.5.
- An addition with Sharpe 0.5 at correlation 0.3 is now admitted 52% of the time (v1: 23%).
- **Fix:** delete the sentence. E2's in-sample 0.3 is the limit; U3 backs it up from about 0.4 for daily streams and earlier for sparse ones.
- I checked a "2 standard errors" margin instead: it rejects 66% at correlation 0.2, which is too strict. Keep 15 pp.

**N2. Order, pace and skip do not say what waiting is.**
- A version held back by the one-a-quarter pace or the one-third cap: is it "skipped" and closed, or does it wait?
- A version whose stress run the user declines: closed?
- **Fix:** "waiting for pace or the cap is not a skip; a version whose stress run is declined at its turn is closed."

**N3. A G1 candidate "after its own §9 open, then joins through items 2–5".**
- Its portfolio card would then be frozen after its unseen result is seen, and U1–U4 would be computed on seen data.
- **Fix:** "its portfolio card is committed before its §9 open, and U1–U4 are read at that same open."

**N4. Removal: "live trading breaks U3 or U4" is undefined and contradicts "live fills are reported, not judged".**
- **Fix:** "or U3 or U4 fails at a check date on the extended frozen-rule stream."

**N5. E1's "confirmed by a real stress run" has no bar.**
- **Fix:** "profit factor ≥ 1.05 at spread × 1.5 (swap × 1.5 for B and C), in each of M0, M2 and M3."

**N6. The script's docstring still describes v1's U3.** Item 7's table shows correlation 0 only. Add one row at 0.3 (52% admitted at Sharpe 0.5) so the price of N1 is visible.

## (b) Option (c)

**Not a loophole on the rate.**
- A zero-edge pair is admitted 12% of the time (9% if the two are correlated 0.3).
- That is below the existing locked bars for zero edge: A23's basket 50%, §9's G1 bar 9–37%.
- The fixed shortlist order with one joint open leaves no search, provided C1 is written.

**Its real costs, not in the draft (my simulation):**

| pair | admitted together |
|---|---|
| zero edge + zero edge | 12% |
| Sharpe 0.5 + zero edge | 19% |
| Sharpe 0.8 + zero edge | 21% |
| Sharpe 0.5 + Sharpe 0.5 | 31% |

- **A zero-edge partner rides in with a real one about 1 time in 5.**
- **A real Sharpe-0.5 version is closed for good about 4 times in 5 because of its partner.** Against a base it would be admitted 64%.
- The pair then becomes the base for every later addition. That base is unvalidated; a zero-edge addition is admitted 44% of the time over a flat base, against 38% over a base with Sharpe 0.8.

**Required if (c) is chosen:**
- **C1.** One portfolio card and one open for both. If either fails any of U1–U4, both are closed. The next pair is the next two in order.
- **C2.** Weights: 1 ÷ √(expected trades a year), scaled to mean 1 over the two, then both halved (there is no base constant).
- **C3.** The one-third probation cap cannot hold for a pair that is the whole portfolio. Either exempt the pair, or say that no further addition enters until one of the pair is at full weight. I recommend the second.
- **C4.** Put the mixed-pair table above in item 7.

**Why (a):**
- Nothing is on the shortlist today, so waiting costs nothing now.
- (c) spends two versions per test and loses most real edges that draw a bad partner.
- (a) keeps "marginal contribution" meaningful.
- (c) is acceptable with C1–C4 if the user wants a path that does not depend on a basket or G1 candidate existing first. That is a judgment on power, not on safety.
- Under either option the base is only "not failed", never confirmed.

## (c) v2 synthetic additions
- **Computed correctly:** the pair is tested both ways, removal is applied before promotion, and the checks sit at 12 / 24 / 36 / 48 months.
- **Framed fairly:** item 7 states independent daily streams, no costs and a plain t-statistic.
- **Missing:** N6 (the correlation 0.3 row) and, for (c), the mixed pair (C4).
- The zero-edge lifecycle (12% at full weight, 64% removed, 24% still at half weight) is an honest price. It also shows the cost to a real Sharpe-0.5 addition: 29% removed.

## Clean
- Item 8's overrides and work list.
- Accounts bought after admission only.
- The base's unseen figures printed on the card, and the U2 reading when the base's unseen net is ≤ 0.
- The k_P definition.
- The fence around existing verdicts.

## What would change my mind
- N1–N6 written in, plus C1–C4 if (c) is chosen. No re-read is needed for those.
- The first-use scripts and engine changes each get their own read, as item 8 says.
