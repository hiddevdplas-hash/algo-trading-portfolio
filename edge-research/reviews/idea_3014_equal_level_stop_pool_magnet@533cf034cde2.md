# Look-ahead review: IDEA-3014 (strategies/idea_3014_equal_level_stop_pool_magnet.py @ 533cf03), 2026-11-16 evening screen run

Reviewer: lookahead-reviewer agent. Card: ideas/cards/IDEA-3014-equal-level-stop-pool-magnet.md (v1).

**PASS.** No leaks, no repainting; every rule, default and fixed constant in the module is on the card.

Exercised on a synthetic h1 random walk (6,000 bars, price grid so equal levels form), 60 truncations: 0 differences in side, sl_dist,
tp_dist or hold_ms; 120 entries (58 long); every tp_dist > 0; no read of bars["vol"] (the bars dict raised on any "vol" access).

1. Bar timing clean: swing at j confirmed at j+3 using bars <= i; pool join tolerance uses ATR at i; pool dies on first bar through its
   level before the signal (L89-90); age from last swing, dropped when i - j > 240.
2. Full-period statistics clean: trailing simple 14-bar mean true range (L29-36).
3. Higher timeframes clean (h1 only). 4. Calendar / news clean. 5. Data range clean (bars only, ctx first_ms).
6. Card match clean: defaults D 1.0, s 1.0, m 2 (L40-42); fixed constants 3 / 0.15 / 240 / 0.25 / 2 / 0.10 / 12 h; nearest pool with
   count >= m, no fallback if traded; 0.25 <= du <= D (L106); unprotected side (L100, L106; short mirrors L107-109); both sides -> no trade
   (L110, L116); tp = U + 0.1 ATR - close (L113); stop s x ATR; 12 h exit; each pool traded once (L115, L121).
7. Prop rules clean: every entry has sl_dist, one intent per bar.

Minor (not blocking, card text if wanted): (a) a pool counts as traded once an intent is emitted, even if the engine drops the intent;
(b) the code allows an opposite pool at exactly 2 x du (card "within 2 x du"); measure-zero edge case.

VERDICT: PASS
