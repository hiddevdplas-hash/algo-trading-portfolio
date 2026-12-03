VERDICT: PASS

# Look-ahead review: IDEA-1002 (vol-control rebalance into the close)

- Module: `strategies/idea_1002_vol_control_rebalance_into_close.py` (last changed in 7221bd3; the same at 73bd17c, which contains 6de3acc)
- Card: `ideas/cards/IDEA-1002-vol-control-rebalance-into-close.md` (v1, status inbox, no results)
- Interface: `engine/STRATEGY-API.md`
- Method: I read the code. I also ran a truncation test on synthetic m15 random-walk bars (no market data): 25 random cut points x 3 parameter
  sets (defaults; h1.25/N5/lead120; h1.5/N1/lead30) x 2 symbols. The intents on the truncated bars matched the full-run intents in every
  case (`side`, `sl_dist`, `hold_ms`), with 0 mismatches. Every emitted order had a finite stop.

## Per area
1. **Bar timing: clean.** For day d, the decision (lines 58-68) uses only `states`, `dh` and `prices` from earlier days. Day d's close-clock
   price, state and last-hour return are added after the decision (lines 69-85). The entry is at the close of the bar ending `lead` min
   before the close clock (`idx[(d, tc - lead)]`, keyed on local `close_ms`), so it goes live on the next tick. There is no shift(-k),
   no centred window and no `[-1]` over the full period. `states[-N:]` covers days t-1 ... t-N, which matches "lasts N trading days from
   the day it is last triggered, computed at t-1's close".
2. **Full-period statistics: clean.** RV5 and RV20 are trailing (`xs[-5:]`, `xs[-20:]`). D is the trailing mean over the previous 20 days
   (`dh[-20:]`). Nothing is normalised over the whole sample.
3. **Higher timeframes: clean.** The daily series is built from the m15 bar closing exactly at the close clock (US500 16:00 New York,
   STOXX50 17:30 Amsterdam). The clock conversion uses real zones (`engine.timeutil.local_ms`), and the series is used only from the next
   day. The broker's daily bar is not used, so nothing can repaint.
4. **Calendar and news: clean.** The news calendar is never read. Exchange holidays and half days are computed from the published rules
   with stdlib `datetime` (no file access) and only block trades. I checked them against the NYSE lists for 2018 and 2021-2023 (including
   Bush 2018-12-05, Saturday New Year not moved, Juneteenth from 2022) and against the Easter dates 2016, 2019 and 2024. Eurex: Jan 1,
   Good Friday, Easter Monday, May 1, Dec 24/25/26/31.
5. **Data range: clean.** Only the passed bars are read. No paths and no dates. `datetime` / `zoneinfo` are used only for clock and holiday
   arithmetic. Decisions are gated on `oms[ie] >= ctx["first_ms"]`.
6. **Card match: clean, with one minor point.** Card values match the code: h 1.5, N 3, lead 60; RV windows 5/20; stop 2 x D x price;
   D = 20-day mean of the |60-min last-hour return| (fixed at 60 min across the lead grid, as the card defines it); hold = lead (time exit
   at the close clock); US500 Mon-Thu, STOXX50 Mon-Fri; one trade a day. There are no hidden tuned constants. `D_WIN = 60`, `D_DAYS = 20`
   and `STOP_D = 2` are all on the card. The grid values are accepted as passed.
   - Minor, `...py:9-10, 49-55`: holidays **and half days** are also dropped from the daily return series, not only from trading. The card
     says only "no trade on half days or exchange holidays". Leaving holidays out follows from "trading days". Leaving out the ~3 US half
     days a year is a choice the card does not state. Days with no bar at the close clock (data holes) are also skipped silently: the next
     x then spans two days. Neither effect leaks, and both are small. Smallest fix: one clarifying line on the card ("holidays and half days
     are left out of the daily series; a missing close-clock bar skips that day"), committed before the first run. No result exists yet, so
     this is allowed.
   - Negligible, `...py:67`: `sl_dist` is scaled by `c[ie]` (the bid at the decision bar) instead of the fill price. The difference is
     spread x 2D, and the value is known at the decision. No fix needed.
7. **Prop rules: clean.** Every order has a stop (orders are emitted only when D > 0). There is one entry a day per symbol, held for at most
   120 min. No grid, no martingale, no overnight holds. US500 has no Friday entries. Holidays and half days are skipped, so there are no
   entries on early-close days that the engine would drop. The entry times are 20:00-21:30 Amsterdam for US500 (a 21:00 close, 21:00 in
   the DST-gap weeks) and 15:30-17:00 for STOXX50. These are outside 22:45-00:15. The 2-h pre-close block only applies if the CFD's daily
   break is 2 h or more; IC's US500 break is about 1 h, which I did not check against the data. The dropped-signal count in the first run
   will confirm it.

## The ~90 % long on random walks: it follows from the card's rules, not from a module defect
The card sets symmetric multiplicative thresholds (q >= h for short, q <= 1/h for long) on a ratio that is bounded and skewed:
- RV20^2 >= (5/20) x RV5^2, so **q <= 2 always**. q = 2 needs the other 15 returns to be exactly zero.
- With iid returns, q^2 is a transform of an F(5,15) variable, which is right-skewed. The low tail (q <= 1/h) is therefore far more
  likely than the high tail (q >= h).

Independent simulation of the card's rules on iid daily returns (200k days; trigger rate = share of days; in-state = share of days with
a state, after the N = 3 carry-over):

| returns | h | long trigger | short trigger | in-state long | in-state short | long share of trades |
|---|---|---|---|---|---|---|
| Gaussian | 1.25 | 28.0 % | 15.2 % | 42.4 % | 23.4 % | 0.64 |
| Gaussian | 1.5 | 14.3 % | 1.9 % | 24.9 % | 3.6 % | **0.87** |
| Gaussian | 2.0 | 4.3 % | 0.0 % | 8.7 % | 0.0 % | **1.00** |
| t(4) | 1.5 | 24.0 % | 6.6 % | 36.8 % | 9.8 % | 0.79 |
| t(4) | 2.0 | 10.3 % | 0.0 % | 18.0 % | 0.0 % | 1.00 |

On the synthetic m15 random walk, the module itself gave long shares of 0.85 (US500) and 0.79 (STOXX50) at the defaults. That agrees with
the table, so the code implements the card's rules faithfully.

**This is a card problem the lane and the gatekeeper should see before the first run:**
- The grid point **h = 2.0 is long-only by construction**: the short side can never fire.
- At the default h = 1.5 the strategy is about 85-90 % long under the null.
- The card's "two-sided: yes" and its Prop-fit note ("long side ... about a third of days at most ... two-sided by construction",
  DESIGN-CONSTRAINTS §10) are not supported by its own rules.
- The expectation "a state on roughly 30-45 % of days ... both tails" is also off: about 28 % of days at h = 1.5, nearly all of it long.
- In practice, the strategy at the defaults is mostly "long the last hour on calm-after-vol days". A positive result could come from a
  plain long-into-the-close drift rather than the vol-control flow.

Any change to the thresholds, such as a symmetric threshold on log q, separate high and low thresholds, or a trailing-percentile threshold,
is a card change. It must be written and committed before any run. Under the review rules it is not a module defect and does not fail this
module.

## Verdict
PASS. I found no look-ahead, no repainting and no data-range issues. The code matches the card. The one minor card-silent choice (half
days left out of the series) has a one-line card fix. The long bias comes from the card's design (h = 2.0 is long-only, and h = 1.5 is
about 87 % long under the null), and it should be raised with the lane and the gatekeeper before the first run.
