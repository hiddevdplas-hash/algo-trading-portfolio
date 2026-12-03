# Look-ahead review: IDEA-2002 (strategies/idea_2002_month_end_fix_equity_hedge_flow.py @ 8bd5a56, card v5)

Reviewer: lookahead-reviewer agent, 2026-11-22 ~20:30 Amsterdam, synthetic bars only (no market data, ledger or runs read).

**VERDICT: PASS.** No look-ahead, no repaint, no unstated parameter. Not an anchored average (A17.3): R is a close-to-close return
between two dated cash closes. No tick volume.

- Context: only closes with close_ms <= bar i's close and local day <= L-1; perturbing all context after the L-1 cash closes left side
  and stop unchanged on 11 synthetic month-ends. `np.unique` in `_cash_closes` holds later closes but they are filtered per entry; a run
  truncated at each entry bar gave identical output.
- h1 ATR: whole UTC hours ended at or before bar i's close only (stricter than "closed m15 bars"); matched an independent Wilder
  reference; invariant to doubled future highs.
- Rules match the card: defaults lead 60, r 0, k 1.5; entry at the bar closing 15:00 / 14:00 / 13:00 London; R > 0 -> long pair; sign
  checked by hand and flips when US500 end close is scaled. EURUSD -> STOXX50, GBPUSD -> UK100; USDJPY refused. Exit flags at 16:00
  London; hold_ms = lead. Staleness: 6-day-old end close -> no trade; 5-day-old start trades, 6-day-old doesn't. NaN / zero context -> no trade.
- US-only DST weeks (29 Mar 2019, 31 Oct 2019): entry still 15:00 London, cash closes at 16:00 New York.

Notes for the gatekeeper (not fails):
1. R uses log returns; the card says "return". Matters only at the r = 0.02 margin (~0.0002 for a 2% move).
2. A missing L-1 cash-close bar (data hole) falls back to the previous cash close within 5 days and still trades; the card's "last cash
   close the index actually printed counts" covers it, while "a NaN context value means no trade" is read as "no usable close within 5 days".
3. "Last Monday-Friday of the month" makes Good Friday the trade day (30 Mar 2018, 29 Mar 2024), as the card states.
4. Only real bars could settle: index CFD bars printed at the cash-close minute on exchange holidays / early closes; whether the traded
   pair always has an m15 bar closing at the index cash-close times (else a silent one-day fallback); entries falling in engine blocks.
