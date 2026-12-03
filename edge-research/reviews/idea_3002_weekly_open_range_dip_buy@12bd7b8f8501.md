VERDICT: PASS

# Look-ahead re-review: IDEA-3002 weekly open range dip buy
- Module: `strategies/idea_3002_weekly_open_range_dip_buy.py`, commit 12bd7b8 (unchanged since; HEAD bb96db8). Card v2. Interface `engine/STRATEGY-API.md`; pending-order path `engine/kernel.py` 125-170 and entry blocks in `engine/rules.py` build_parts checked. Earlier FAIL: `reviews/idea_3002_weekly_open_range_dip_buy@d686d3a820d8.md`.

## Earlier findings
- F1 (blocking, week-long limit cancelled at the nightly block): fixed. Lines 95-107 arm one limit at L on the 09:30 bar (closing 10:00 NY) of the anchor session and each later valid session that week; expiry 16:00 NY, before the nightly block. Arming stops once a closed bar in the armed window has low <= L (card v2 rule). The touch check on day d only affects later days; the order on day d depends only on the anchor-day open and D20. No leak.
- F2 (holidays / short sessions): fixed. Closure and early-close rule stated on the card and computed by rule (lines 113-169), no file or calendar access. Helpers checked against the published NYSE schedule 2014-2024: all closures and early closes match. Invalid days do not anchor, arm or count in D20 (line 81).
- F3 (cosmetic): unchanged; expiry measured from bar close vs go-live tick, milliseconds. No change needed.

## This round (none blocking)
- A1 (advisory): Friday orders' 16:00 NY expiry runs past the Friday pre-close entry block (~15:00 NY), so an armed untouched Friday ends as `cancelled_block` instead of `expired`; same when a news window starts during an armed day in M1-M3. The card states both; read Friday cancelled_block counts as expected. Not recommended to change (would encode an engine rule in the strategy).
- A2 (advisory): no dip check during the 09:30-10:00 bar; the card says so; if price is already under L at 10:00 the engine refuses the order.

## Per area
1. Bar timing: clean (anchor open + D20 from earlier complete sessions; range appended after the decision, line 109).
2. Full-period statistics: clean (trailing 20-session mean).
3. Higher timeframes: clean (m30 only; week start Monday correct).
4. Calendar and news: clean (holiday set by published rule, only blocks days).
5. Data range: clean (no file/network; orders only when open_ms >= first_ms; only literal date 2018-12-05).
6. Card match: clean (k, t, s = 0.5, 0.5, 1.0; grid 27 via params; all fixed constants on the card; long only).
7. Prop rules: clean apart from A1 (stop s x D20 and target t x D20 on every order; one armed limit a day, at most one trade a week per symbol).
8. Tick volume: clean.

Results from module version d686d3a stay void. This PASS covers commit 12bd7b8 and card v2 only.
