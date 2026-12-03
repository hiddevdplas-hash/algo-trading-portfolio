# Effect families: what is carded, what is still open (from 2026-11-18, user's five-part plan)

For every idea lane, first of all Claude's ideas: a map of documented effect families on our symbols (indices, FX, gold / silver, oil),
with the cards that already cover each one. **Before writing a card, find its family here.** A family marked *carded* needs a genuinely
new mechanism, not another trigger on the same one (red is final, §6.3; a re-skin is held). The *open* families have no card yet; they
are leads, not approved ideas: the card still needs its mechanism, evidence, the cost-first estimate and the usual flags. The gatekeeper
updates this file when cards land. Inputs a card may use: the lane briefs' input list (A13, A14, A16, A17 when in force).

**Literature pilot (DESIGN A27, 2026-12-01):** the pilot's card workers do not use this file. Their stop rule is the concept-row ×
market-group list `gatekeeper/literature-pilot/EXCLUDED-PAIRS.md`, which is coarser: a family listed below as *open* can sit on a
closed pair (for example volatility-managed exposure on US and EU indices, row 13) and is then closed to the pilot. The gatekeeper moves a
family up here when a pilot card lands, as for any card.

## Carded (check the cards before going near these)
| family | cards |
|---|---|
| fixes and auctions (London 4 pm, ECB, Tokyo 9:55, LBMA, oil settlement, PBoC) | 1000, 1001, 1022, 2002, 2004, 2006 |
| session drifts and home-hours effects | 1008, 1015, 1018, 2007, 3015 |
| opening ranges and cash-open breaks | 0002, 1004, 2015, 3001, 3003, 3013 |
| index opening-gap fill (fade the overnight gap into the cash session) | 3016 |
| intraday momentum (last half hour, noise area, first hour) | 1009, 1019, 2000, 2001 |
| short-term reversal on indices (RSI(2), IBS, MAC(5), key reversal; VIX-gated MAC(5), 2017) | 1027, 2008, 2011, 2013, 2017 |
| month / quarter-end and turn-of-month flows | 1011, 2005, 2012; 1044 (tolerance-band rebalancing form; ruled distinct from 1011, gatekeeper chat 2026-11-21); 2002 (month-end FX hedge rebalancing at the London fix, also in the fixes row); 2018 (Calendar stock-vs-bond drift signal in the month's last week, a variation of 1011) |
| option expiry and dealer gamma | 1006, 1007, 1021 |
| volatility control, VRP, VIX day signals | 1002, 1033, 1035 |
| positioning (CFTC): crowded-level unwind (1031); hedgers' liquidity premium on one-week position changes (1043); TFF asset managers' 4-week change followed (0003, pilot A30) | 1031, 1043, 0003 |
| market profile / TPO / value areas | 1024, 1026, 1036, 1038, 3005 |
| stop runs, round levels, equal highs / lows | 1010, 3011, 3014 |
| intermarket and relative value (gold / silver, AUD / NZD, sterling / UK100, safe havens; US cash-session shock → USDJPY in Tokyo / London hours, 0004, pilot A30) | 1017, 1028, 1029, 1037, 1039, 0004 |
| currency strength (A16) | 1034, 1040 |
| rate moves → FX drift (US 2-year yield and pinned-rate pairs; `dgs:`) | 1032 |
| time-series momentum, monthly | 2009 |
| weekend effects (FX gap, gold hedge, oil Friday) | 1005, 1020, 2014 |
| oil inventory and trend-follower flow | 1014, 1016, 1023, 2016 |
| volatility breakouts and regime switches | 1025, 3006, 3008, 3009, 3000 |
| VIX term-structure slope as equity timing (VIX / VIX3M inversion → index rebound) | 3017 |
| real-yield and dollar pressure on gold (weekly change in `fred:DFII10` and `fred:DTWEXBGS` → XAUUSD Tuesday → Friday) | 3018 |
| overnight vs intraday split (dealer inventory premium, close → European open; Boyarchenko, Larsen & Whelan) | 1041 |
| classical chart patterns (head-and-shoulders neckline break on FX majors; open slot, data-mined) | 1042 |
| VWAP / TWAP / anchored-average fades, and anything from the old VWAP project | **closed for good** (DESIGN A17.5–6); other anchored-average ideas only when independently sourced, as TWAP (A17.3) |

## Open (no card yet; leads only)
| family | where it could live | documented in (examples to look up, not verified here) |
|---|---|---|
| pre-holiday drift | US500, DE40, UK100, JP225 | Ariel 1990; Kim & Park 1994 |
| carry with the rate series (A14 / A16 `rates:`, `dgs:`) | FX majors and crosses, weekly holds | Lustig & Verdelhan; Menkhoff et al. 2012 (carry and volatility) |
| volatility-managed exposure, two-sided (scale or flip on realised variance) | indices, gold | Moreira & Muir 2017 (long-only there: a two-sided version is needed) |
| oil-to-CAD and oil-to-NOK lead-lag (context symbol) | USDCAD with XTIUSD as context | Ferraro, Rogoff & Rossi 2015 |
| gold / silver ratio mean reversion, weekly (1028, the intraday fade, is red: a card must say why a weekly ratio differs) | XAUUSD, XAGUSD | practitioner; cointegration studies of the ratio |
| quarterly triple-witching week (`calendar:quarterly_expiry`) | US500, USTEC | Stoll & Whaley; studies of expiration-week returns (1007 covers monthly only) |

When a lane cards an open family, it moves the row up to *carded* with the card id in the same commit.
