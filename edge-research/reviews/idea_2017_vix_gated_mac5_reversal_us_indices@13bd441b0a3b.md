VERDICT: PASS

# Look-ahead review: IDEA-2017 (card v1, module at 13bd441), synthetic bars only

Probe script: /private/tmp/edge-screen-20261123-1115/review-2017/probe.py (synthetic h1 random walks 2018-2019, 4 seeds, 3 symbols; synthetic VIX released 16:15 NY with a 9-day hole and NaNs; no market data, no backtest).

A17: not an anchored average (no price average since an anchor; day high / low are extremes used only in the true range).

## Findings (none blocking)
1. Cosmetic repaint of one exit flag in warm-up (:72-75): with < 2 counted closes the module returns before setting exit flags; affects only the first counted close, >= 63 counted days before any entry. Optional fix: move lines 74-75 above the `if m < 2` return.
2. Friday 16:00 intents rely on the engine's class B pre-close block (as carded); ~20% of synthetic intents fall on Fridays.
3. Gate lag counted in CFD days (as carded): V_(d-4) on 424 of 439 synthetic entries; 5 VIX days on 9 (early-close VIX print without 16:00 CFD bar); shorter inside a < 5-day hole on 6. Always the last value released strictly before the day d-3 close.
4. Guards not on the card, harmless: sig > 0, atr > 0 (:108); timeframe None accepted (:53).

## Per area
1. Bar timing clean: ~500 truncation cuts per seed identical on common prefix (apart from finding 1); future o/h/l/c and series value/age perturbation leaves earlier outputs unchanged; matches an independent day-by-day reference (4 seeds, 5 param sets); no negative shifts, inputs not mutated.
2. Statistics clean: trailing 60-return SD (ddof 1) incl. r_d; Wilder ATR(14) seeded on first 14 TRs.
3. Higher timeframe clean: cash-day series from the closed 16:00 NY bar via engine.sessions; DST gap weeks correct; holidays / early closes not counted.
4. Calendar / news: none read. 5. Data range: no file or date access.
6. Card match clean: defaults theta 22, z_min 0.5; weights 4/3/2/1, sqrt(30), sigma 60, ATR 14, stop 1.5 ATR, gate lag 3 counted days, staleness 5 d, hold 4 d; first entry counted day 64; sign checked on every entry; exit flags on every counted close only; first_ms respected; wrong symbol / timeframe raises.
7. Prop rules clean: finite positive stop on every entry; no grid / martingale.
8. Tick volume clean: bars["vol"] never read. 8a. Anchored averages clean.
9. Outside series clean: only ctx["series"]["vix:VIX:close"]; values at counted-close index, shifted back 3; no entry on NaN / inf / age -1 / age > 5 d / W < theta; age exactly 5 d and W == theta pass, as carded.
10. Currency indices: none.

## Notes for the gatekeeper (need real bars; unanswered)
- whether every real h1 bar is on the hour so a 16:00 NY close bar exists each session (ZERO-INTENTS guard catches only a total miss);
- how many real days have a 16:00 CFD bar on an exchange holiday or lack one on an early close (finding 3);
- whether the real VIX store has holes > 5 days, and its 16:15 release clock on early-close days;
- real share of Friday intents in the blocked-entry counter.
