VERDICT: PASS

Reviewed `<repo>/strategies/idea_1024_tpo_excess_tail_defence_eu_asia_index.py` as committed on main, against `<repo>/ideas/cards/IDEA-1024-tpo-excess-tail-defence-eu-asia-index.md` and `<repo>/engine/STRATEGY-API.md`. I found no look-ahead and no difference from the card that would void results.

**1. Bar timing: clean.**
- Session d's profile is built only in `finish()` (l.125–140). That runs at the close of session d's last bar (l.185–186), after that bar's decision step. The tails are held in `pending` and only become armed on the next local date that has session bars (l.147–149).
- At bar i the decision uses `o[i]`, `c[i]` and the running low/high up to and including bar i (l.152–158, 165–169), all known at bar i's close.
- The limit sits at a level fixed from the previous session. `expiry_ms` is NaN, so the order lives until the next bar's close, as the card says.
- There is no `shift(-k)`, no centred window and no `.iloc[-1]` on full arrays.

**2. Full-period statistics: clean.** R20 is the mean of the previous 20 counted ranges. The current session's range is added after its profile is built (l.134–137), so session d is excluded. Trimming the list (l.138–139) keeps at least the last 20 values.

**3. Higher timeframes / TPO profile: clean.**
- The profile uses only the m30 bars of a whole, counted session: the first bar must open at the cash open and the last must close at the cash close (l.129), as the card states.
- It is never built from a session that is still running.
- Session bars: open at or after the cash open, same local date, close at or before the cash close (l.116), with DST handled per zone through `local_ms`.
- Bin size is R20/40, with the low anchor for the POC and buying tail and the high anchor for the selling tail (l.65–88), as on the card.

**4. Calendar and news: clean.** The module never reads the calendar.

**5. Data range: clean.** The module does no file, network or path access and has no hard-coded dates. It decides only on bars with `open_ms >= first_ms` (l.168).

**6. Card match: clean.**
- Defaults are `e = 0.12` and `s = 0.10`.
- The fixed values (20 sessions, 40 bins per R20, no decisions in the last 30 minutes, m30, the three symbols with their cash hours) are all listed on the card as fixed.
- Rules that match the card:
  - Tail qualification: length at least e × R20, the marking bar is neither the first nor the last session bar, and the POC lies beyond TT.
  - The tail dies if the first bar opens through TT or if the session's low/high so far touches TT, with the current bar included.
  - An order needs a close beyond TT and a bar closing at least 30 minutes before the cash close.
  - When both tails would place an order on the same bar, the one nearer the close is used; on a tie, neither.
  - Stop = |TT − extreme| + s × R20(d). Target = |POC − TT|.
  - Exit flags are set on the bar closing at the cash close, plus a `hold_ms` backstop measured from the decision bar to the cash close (the card says "measured from the decision bar").
- The 3 × 3 = 9 grid is declared on the card and is set in the job, not in the module.
- Minor, not a finding: when two POC bins tie and are also equally distant from the middle of the range, `argmin` (l.76) picks the lower bin. The card does not cover that case. It is deterministic and not a parameter.

**7. Prop rules: clean.**
- Every order has `sl_dist > 0` (l.177). There is one order per bar and no grid, martingale or pyramiding; the engine enforces one position.
- No class or news blocks are coded in. Blocked-window entries are left to the engine, as the API requires.
- Note, not a leak: on shortened cash days (for example UK100 half days) no bar closes at the nominal close. That day then gets no exit flag, and `hold_ms` runs to the nominal close. The Class A engine flat still applies.

**8. Tick volume: clean.** `bars["vol"]` is never read. This is a price × time (TPO) card, so the volume-profile rule (A13.2–3) does not apply.