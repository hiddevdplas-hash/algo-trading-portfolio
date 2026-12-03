# IDEA-0004: a US cash-session equity shock carried into USDJPY's Tokyo and London hours

| field | value |
|---|---|
| status | dead (red at the screen, T20261203-024907; DESIGN A30 item 2: zone from engine.ideas.screen_result) |
| lane | your ideas |
| source (OPERATIONS §4) | the user's pilot (2026-12-03, `gatekeeper/PILOT-PLAN-2026-12-03.md` H4, approved by the user the same day "Use H2 and H4 as the first pilot"; DESIGN A30); drafted by the gatekeeper from its own reasoning; sceptic W05 ruling: DISTINCT |
| family | intermarket / session transmission (US equities → yen, executed in Asian and European hours) |
| seen family (DESIGN §3.7) | no |
| seen family, why | none: not VWAP-derived; not a repair of a RoboQuant template |
| locked period seen (DESIGN A1) | no: no source with results after 2024. Hindsight mark: written by Opus 5.5 (knowledge into 2025–26) and by a gatekeeper that has seen all 94 results (including 1018, 1039 and 2004 on yen hours and safe havens); no symbol, direction or parameter was picked from 2025–26 markets |
| data-mined | no |
| data-mined, why | rule, symbols, clocks and threshold were set in the pilot plan of 2026-12-03. **Changes from the plan, all made on this card before any run:** stop 1.5 × h4 ATR → **0.75 × d1 ATR**; exit 17:00 Amsterdam (London close) → **08:00 New York** (13:00 / 14:00 Amsterdam, before US data); session start 15:30 → **the 09:00 New York bar close** (15:00 Amsterdam; h1 bars have no 09:30 close). The user froze these rules on 2026-12-03 (DESIGN A30 item 1). Nothing read but clocks (`gatekeeper/pilot-2026-12/h4_dst_check.py`, no market data) and synthetic bars; no price or return seen. A15 §6.4 backstop: no (below) |
| A15 §6.4 backstop | no: no mined rule that reached judging shares USDJPY and h1 (`gatekeeper/pilot_import.py` `judged_mined_rules`, 10 rules, 2026-12-03; no metric read) |
| source overlap (DESIGN A11.3) | yes |
| source overlap, why | the card rests on own reasoning plus our evidence notes for rows 17 and 28, whose samples the card can't state month by month, so yes (k = all real rows at G1). Defaults from a source: no |
| context symbols | US500, USTEC |
| outside series | none |
| grid size | 3 |
| class (DESIGN-CONSTRAINTS §0) | A (intraday: in 10:00 Tokyo, out 08:00 New York, inside one FX day; no rollover) |
| two-sided | yes: equities up → long USDJPY, equities down → short USDJPY |
| slot | USD majors · intermarket / relative value · two-sided · 2 h – 1 day |
| card version | v1 |

## Why should this exist
1. **Who is on the other side, who pays:**
   - **The trigger:** a large US cash-session equity move (09:30–16:00 New York) changes global risk appetite.
   - **Who acts late:** much of the yen's real-money response comes from Japanese institutions, which can't act in the US
     afternoon:
     - life insurers and pension funds adjusting hedge ratios on foreign assets;
     - investment trusts;
     - exporters and importers at the 09:55 Tokyo fix;
     - foreign investors hedging Japanese equity exposure once the JP225 cash session opens at 09:00 Tokyo.
   - **The gap:** between the US close (16:00 New York = 05:00/06:00 Tokyo) and the Tokyo morning, USDJPY trades thinly through the
     17:00 New York rollover. Those desks act in their own hours, from about 09:00 Tokyo, and European real money follows in the
     London morning.
   - **Who is paid:** we follow that late execution. The counterparty is the market-maker or fader who treats the delayed real-money
     orders as noise.
2. **Why it should persist, and when it should end:**
   - **Persist:** it is a matter of hours and institutional calendars, not information: a committee or hedge desk can't trade before
     it opens.
   - **End:** the response should be done by the time US participants and new US information return. The exit is **08:00 New
     York**, before the 08:30 releases and the 09:30 cash open. From then on, the new day's US news dominates, and the previous
     session's shock is no longer the main driver.
3. **When it should fail:**
   - **Already priced.** FX is a 24-hour bank market, and the same-time co-movement of USDJPY with US equities is strong. Banks and
     high-frequency traders may price the full response in the US afternoon, leaving no lead (concept row 28: co-movement strong,
     lead **weak**).
   - **Regimes** where USDJPY moves on rate differentials rather than risk appetite: 2022–23, BoJ yield-curve-control episodes.
     There the equity → yen sign weakens or flips.
   - **BoJ days.** Statements fall around 11:30–13:00 Tokyo, inside the hold.
   - **Monday mornings** follow a weekend, so the card skips them.
4. **Evidence before testing:**
   - **Own reasoning** on the institutional calendar.
   - **Our evidence notes, as a challenge:**
     - row 17 (safe haven, JPY / CHF) is **weak**, and one note there classifies the yen as a carry-funding currency rather than a
       safe haven once carry is controlled;
     - row 28 (cross-market lead-lag) is **weak**.
   - **Evidence against, read** (`concepts/evidence/17-Ranaldo-2010.md`; the W05 dossier's notes): Ranaldo & Söderlind (*Review
     of Finance* 2010; 5-minute quotes, 1993–2006).
     - The same-time relation is documented; the lag is not continuation. JPY/USD moves with the same day's S&P (0.04 per 1%,
       t 2.8). Lagged S&P coefficients are about zero at 3, 6 and 12 hours, and at one day they have the **opposite** sign: a partial
       reversal.
     - **No continuation into the next session is documented** in anything the project has read.
   - **Size check:** this card needs about **5 bp of delayed USDJPY move per trade** for green (8 bp for G1). The whole same-day
     response in that sample is about 5–6 bp on a typical qualifying day. So the delayed part would have to be as large as the whole
     same-day response was in 1993–2006. Prior: low, about 1% green.
   - **Our own results (seen):**
     - 1018 (unconditional home-hours currency weakness, EURUSD / USDJPY) is red: −0.037 R net, +0.005 R before costs;
     - 2004 (Tokyo-fix gotobi, USDJPY) is red: −0.029 R net;
     - **1039 (safe-haven bid fade, USDCHF / XAUUSD) is amber, and this card is its sibling.** It has the same trigger family (a US
       equity extreme at the US cash close, US500 as context), on the one haven 1039 left out on purpose ("Not USDJPY"), with the
       opposite side and a shorter hold. 1039's own card expected yen continuation, so the side here is not picked from 1039's result.
     
     This card is conditional on a US equity shock and trades its continuation through Tokyo and London. It is not a fixed-hour
     drift, not the fix, and not a fade.
   - **W05 ruling: DISTINCT** (sceptic, 2026-12-03, `gatekeeper/sceptic/2026-12-03-pilot-cards-0003-0004.md` Q1). The barred W05
     dossier (safe-haven rebound conditional on the VIX) fades or expects a rebound in a safe-haven currency's own move when the VIX is
     high. This card follows the yen's response to a US equity session move, with no VIX input. **Condition: no amber variation of
     this card adds a VIX or stress gate, flips to a fade, or moves to yen crosses**; any of those would be a W05 / 1039 design.
   - **On the project's own stop list:** rows 17 and 28 × USD majors are closed to paper-backed literature-pilot cards
     (`gatekeeper/literature-pilot/EXCLUDED-PAIRS.md`). That list binds the pilot only; this own-reasoning card is not bound by it.
     The user sees it anyway.
   - **Clock check** (`gatekeeper/pilot-2026-12/h4_dst_check.py`, no market data):
     - 352 weekdays in every US and EU clock-change week of 2014–2024;
     - every anchor (09:00 and 16:00 New York, 10:00 Tokyo, 08:00 New York) falls on the h1 grid and matches `engine.sessions`
       (US500 open 09:30, close 16:00);
     - in Amsterdam time: entry at 02:00 or 03:00, exit at 13:00 or 14:00; hold 11–12 hours; never inside the 22:45–00:15 block.
   - **Cost first** (`data-checks/cost-in-R.md`, FTMO venue): USDJPY h4 1-ATR is 0.043 R median (p75 0.063); h1 1-ATR 0.081 (0.108).
     - At this stop (0.75 × d1 ATR ≈ 0.67 yen, about 58 bp) the round trip is about **0.021 R** (p75 0.031).
     - USDJPY has no Asia-session cost premium in the session table (ratio under 1.5).
     - No swap: the hold never crosses 17:00 New York.
     - All-in about **0.02–0.03 R a trade**.
   - **Trade count and the edge it needs:**
     - about 590 trades in 2014-11 → 2024-12 (about 195 eligible Tokyo mornings a year × about 30% with abs(s) ≥ 1, the two index
       z-scores being highly correlated); **distinct signal dates = trades**, one symbol;
     - green needs net ≥ max(+0.05, 2 × 0.8 ÷ √590 = 0.066) = **+0.066 R**, so about **+0.09 R gross**, about 5 bp a trade;
     - G1's luck bar needs about +0.12 R net, about 8 bp;
     - **cost share** at the green gross: about ¼.

## Rules (defaults)
- **Symbols:** USDJPY (traded). Context: US500, USTEC (inputs only, never traded).
- **Decision timeframe:** h1; days for the ATR from `engine.dailybars` (New York days).
- **US session move**, New York day D, Monday–Friday:
  - per index, r = close of the bar closing at the cash close (16:00 New York, from `engine.sessions`) ÷ close of the bar closing at
    the last whole hour at or before the cash open (09:00 New York) − 1;
  - on h1 bars the 09:30 open is not a bar close, so the move includes the half hour before the open;
  - both context bars must close exactly at the traded bar's close: a hole or a stale bar gives no move;
  - z = r ÷ the population SD of the previous 60 valid moves of that index; **s = (z_US500 + z_USTEC) ÷ 2**.
  
  US holidays without a 16:00 bar, and short sessions, give no move or a small one. Exchange holidays are not excluded (the session
  table has none). **Japanese holidays are traded like any day:** about 4 of 58 trades a year, with the Tokyo mechanism absent.
- **Entry:** at the close of the h1 bar that closes **10:00 Tokyo** (Tokyo clock, no daylight saving; after the 09:55 fix; a market
  order, live from that close). Conditions:
  - the latest session close was at most 12 hours earlier, so a Monday Tokyo morning after a US Friday is skipped;
  - each session is used once;
  - abs(s) ≥ k.
  
  Side = sign(s).
- **Stop:** 0.75 × ATR(14) of completed New York days (Wilder), broker-side, set at the fill. No target.
- **Exit:** at the close of the first h1 bar that closes **08:00 New York** after the entry (New York clock), 11–12 hours after the
  entry. The class-A 22:45 Amsterdam flat covers any missing bar.
- **Expected trades per year:** about 58.
- **Walk-forward:** 24 / 3.

## Parameters (at most 3 tuned)
| parameter | default | reason | allowed values (grid, declared now) |
|---|---|---|---|
| k | 1.0 | a one-standard-deviation session is a shock worth a delayed response, and leaves about 58 trades a year | 0.75, 1.0, 1.25 |

Fixed (not tuned):
- **60-session window:** about three months of session scale.
- **Stop 0.75 × d1 ATR:** about the typical 11-hour range.
- **Entry 10:00 Tokyo:** desks open, after the fix.
- **Exit 08:00 New York:** before US data and the cash open.
- **12-hour freshness.**

## Prop fit
- Intraday, no rollover, no weekend.
- **News:** inside the hold are Tokyo data at 08:50 (before entry), BoJ statements (about 11:30–13:00 Tokyo), and European data.
  M0 is judged; M1–M3 are reported by the engine.
- Under 1 trade a day.
- **Hours:** entry at 02:00–03:00 Amsterdam is a bot hour; nothing manual.

## Amber budget (only if the quick screen says amber; each line written and committed before it runs)
Standing condition (W05 ruling): no variation adds a VIX or stress gate, flips to a fade, or moves to yen crosses.

| # | change | reason (what information it adds) | written (date) |
|---|---|---|---|
| V1 | | | |
| V2 | | | |
| V3 | | | |

## Results (ledger test ids only; numbers live in the ledger and the digest)
- quick screen: T20261203-024907 (red)
- amber variations:
- tuning / walk-forward:
- stress:
- gatekeeper:
