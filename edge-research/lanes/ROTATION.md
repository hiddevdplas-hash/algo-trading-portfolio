# Concept rotation for process 1 (in force from Mon 23 Nov 2026; user, 2026-11-21: "Agree with all"; two concepts a week, user 2026-11-23: "Let's do this"; concepts 2 and 3 from Tue 24 Nov, user 2026-11-23: "Yes, start now")

> **ENDED 2026-11-25 (DESIGN A23 item 1; user: "Commit A23").** The rotation is over: no design of W02–W06 is carded or screened, by any lane, "your ideas" included. The text below is the record of how it ran from 23 to 24 Nov. The dossiers stay in `concepts/dossiers/` as a record; they go into neither the basket writer's nor the evidence lane's folder.


**What it is:** the literature lane and Claude's ideas work on **the week's concepts, together** (one concept at the start, **two at a time from
Tue 24 Nov**), each from a dossier written before its week starts, instead of each sweeping broadly. It changes no bar, no k rule and no DESIGN text. It decides only what these two lanes card.
- **Why:** 83 cards cluster in a few families, and broad runs keep returning to the same ideas. The taxonomy (`concepts/TAXONOMY.md`,
  result-blind) says what survives in the literature is conditional and multi-day, and names six concepts with documented conditional
  leads. Depth lets both lanes build the best-backed designs of one concept instead of first drafts of many.
- **Pace change (user, 2026-11-23): two concepts a week, and concepts 2 and 3 start on Tue 24 Nov** ("Yes, start now": concept 1's
  list of 4 designs was used up on its first day, 1 card and 3 declined on cost, so both lanes would have sat idle until 30 Nov; the
  later concepts each move a week forward with it). Reason: card supply (5, 6, 0, 1, 0 new cards a day on
  18–22 Nov), recommended on Sun 22 Nov before any rotation card had a result. Unchanged: the order of the concepts, each dossier,
  the cap of 6 cards per concept, 2 cards a run, and every bar. `W<NN>` stays the concept's number in the order below, not a calendar
  week.
- **What depth must not become:** trying variant after variant of one concept until one passes. Every card counts in k. The dossier
  fixes the designs and their order **before** any result in the concept, and the list never changes because of a result.
- **Process 2:** no concept is held back for baskets, and none is chosen for them (A22 v6 item 3, sceptic condition 4). Process 1 stays
  the main route; a green or amber result here bars that concept for baskets, as A22 says.
- **Not in the rotation:** public scripts and your ideas (unchanged; public scripts are reviewed with the other lanes on Fri 27 Nov).

## The concepts and their weeks (Mon 00:00 → Sun 24:00 Amsterdam)
The order is TAXONOMY §4's list of concepts with documented conditional leads, in its own order, fixed now. It is never changed because of a
result inside a cycle; a change between cycles needs a non-result reason, logged.

| concept (dossier) | its week starts | concept (TAXONOMY §1 row, rating) | family cards to differ from (`lanes/FAMILIES.md`) |
|---|---|---|---|
| 1 (W01) | Mon 23 Nov | **short-term index reversal, conditional on stress (VIX)**: Nagel's liquidity-provision form (moderate; gross Sharpe about 0.6 pooled over 20 indices) | 1027, 2008, 2011, 2013 |
| 2 (W02) | Tue 24 Nov (was Mon 30 Nov), to Sun 29 Nov | **month-end / pension rebalancing, conditional on the month's stock-versus-bond returns** (moderate) | 1011, 2005, 2012, 1044 |
| 3 (W03) | Tue 24 Nov, or the day its dossier is on main if later (was 7 Dec), to Sun 29 Nov | **trend with a turning-point state (fast + slow blend) and sibling-index confirmation** (moderate) | 2009, 1014, 1040 |
| 4 (W04) | Mon 30 Nov (was 14 Dec) | **index relative strength** (cross-sectional index momentum; moderate, thin at about 7 indices) | none; pairs: 1017, 1028 |
| 5 (W05) | Mon 30 Nov (was 21 Dec) | **safe-haven rebound (JPY, CHF) conditional on VIX** (moderate same-time, weak as a lead) | 1039 |
| 6 (W06) | Mon 7 Dec (was 28 Dec) | **overnight drift after closing sell pressure** (conditional form only; the unconditional drift is negative after spread in its own paper) | 1041, 2007 |

- **Engine needs, told to the engine owner the week before:** concept 4 (from Mon 30 Nov) may need the hedge-conflict helper for
  multi-pair index cards (an engine item "built when first needed"); concept 5 (from Mon 30 Nov) holds JPY and CHF pairs for days, so
  the CAD / CHF / NZD / JPY policy-rate check comes first. Both told to the engine owner on 2026-11-23. **A card whose module needs
  the helper, or whose swap cost rests on a rate not yet checked, is written and committed in its week but screened only once the
  engine has it** (Stage A keeps the engine's priority); the wait changes nothing on the card.
- **After the cycle (it ends Sun 13 Dec):** the cycle review (the "week-6 review", moved from Wed 6 Jan 2027 to **about Wed 16 Dec
  2026**; user 2026-11-23) sets the next cycle with the user. Candidates: the other moderate families (VIX /
  VRP timing, COT hedging pressure in commodities, the spot part of dollar carry, FX home-hours drift, stop clustering at levels), then
  the fresh hypotheses with a stated placebo (multi-day market profile, Wyckoff springs of multi-week ranges, swing structure).

## The dossier (one per concept, written before its week)
- **Who:** one Fable 5.2 subagent per dossier in the gatekeeper chat, by the Sunday evening before its concept's week (earlier is
  fine: it is result-blind). Due: W03 as soon as written (in work 23 Nov), W04 and W05 by Sun 29 Nov (in work 23 Nov), W06 by Sun 6 Dec. The gatekeeper commits it **as written**: never reorders,
  adds or drops a design. A factual or rule error goes back to the same writer with the reason, logged.
- **Where:** `concepts/dossiers/W<NN>-<slug>.md`.
- **From W03 on, the writer reads cleaned copies** made by `gatekeeper/basket_prep.py dossier-inputs --out <scratchpad folder>
  --family <the week's family card numbers>`. That folder holds the files below with every sentence that joins one of our cards (or
  "our") to a zone word or a measured result removed or its parenthesis cut, plus `INPUTS.md` (STATUS's closed input list) in place of
  `lanes/MARKET-LOGIC.md`'s list and `FAMILY-CUTS.md` (gatekeeper 2026-11-22: the W02 writer met result sentences in TAXONOMY.md and
  MARKET-LOGIC.md, both allowed by the raw list; it disclosed them and used none). The command ends with a check that must show 0
  result sentences left. Card ids stay: the writer must differ from the family cards.
- **The writer reads only:**
  - `concepts/TAXONOMY.md` and the four reports in `concepts/taxonomy/`;
  - the family's cards, their "Why should this exist" and "Rules" sections only (no status rows, reviews, batches or results);
  - `lanes/FAMILIES.md`, `engine/STRATEGY-API.md`, `data-checks/cost-in-R.md`, the input list in `lanes/MARKET-LOGIC.md`;
  - this file, and `DESIGN.md` §3, A1, A13, A14, A16, A17 and A20.1;
  - sources it reads in full, as the literature lane does (one page at a time; OpenAlex allowed; no new venues, source expansion is
    closed until the cycle review, about 16 Dec 2026).

  Never the ledger, `ledger-mining/`, `runs/`, `gatekeeper/`, `reviews/`, STATUS, LOG, DIGEST or `~/cAlgo/Exports/`. No backtest and no
  market data.
- **It contains:**
  - the concept's definitions, each tool as a formula on closed bars, with the engine input it uses;
  - the mechanism: who is on the other side, why it should persist, when it should fail;
  - the evidence read in full, with samples, effect sizes and costs; `locked period seen` (A1) for any source showing 2025+ data, with
    no numbers;
  - what our data can and cannot express;
  - the family's existing cards, one line each from their rules, and how every new design differs from each;
  - **3–6 candidate designs, ranked, with the reason for the rank.** Each design states:
    - its lane: **literature** (a design taken from a paper, which the lane reads in full before carding) or **Claude's ideas** (a
      mechanism design);
    - symbols, timeframe, entry, exit and hold; at most the parameters its source supports, each with its source;
    - every condition and threshold **from a source**, never from our results; a design that is an existing card plus a condition says
      so and names the condition's source;
    - its cost from `data-checks/cost-in-R.md` (symbol, timeframe, stop, median and p75) against the expected gross move (≤ ⅓ aimed for);
    - its expected trades a year over 2014-11 → 2024-12, and the net edge it would need for green (about 2 × sd ÷ √trades);
    - for a design without literature, the placebo it has to beat.

## How the two lanes work in a rotation week
- **Cards come only from the week's dossiers,** in each dossier's order within each lane. In a two-concept week a run takes the next
  open design of each concept, the lower concept number first; when one concept has none left for the lane, both cards may come from
  the other. A design not on the list cannot become a card that week.
- **At most 6 cards per concept per week,** both lanes together; **at most 2 a run** in either lane. Variants go into one card's grid, not
  separate cards. Amber variations follow §6.4 as usual (at most 3, on the card before they run).
- **Each design belongs to one lane** (the dossier says which), so the two lanes never card the same design. The card names it in the row
  `| rotation | W<NN> · design <n> |`; the dossier itself is not edited by the lanes.
- **When the list or the cap is used up,** or no design can be backed by a source read in full, the run writes `no card: rotation` in its
  run log and stops. It does not card outside the week's concepts.
- **Replaced for these two lanes during the rotation:** families first, new data first, the open-slot share, the institutional-schedule
  theme and the literature backlog walk (the literature lane searches its usual venues by the week's topic instead, and still reads 3–5
  full texts before "no card"). **Unchanged:** every card rule (template, slot line, flags, hold floor, cheap symbols, cost from the
  table, carry-only, no news entries, no long-only main logic, A13, A17), the look-ahead review and the screen.
- **A design that is an existing card plus a condition, an outside input or other symbols is that card's variation** (DESIGN A14 §1.3, A16.4 pattern; gatekeeper chat 2026-11-21): on an amber card with budget left it is written as one of that card's variations; on a red card (or an amber card with no budget left) it is a new card that **counts as seen**: `seen family | yes`, with "variation of red IDEA-NNNN (A14 §1.3)" as the reason, so it faces k = all real rows. Week 1: designs 1 (IDEA-2013's rule on US indices plus the VIX gate) and 3 (IDEA-2011 plus the VIX gate) are such variations of red cards. Week 2: designs 1 (IDEA-1011's trade plus the bond leg and the source's rule) and 2 (IDEA-1044's source, mechanism and market with the paper's level signal in place of breach events; gatekeeper 2026-11-22, the writer's cautious reading confirmed) are such variations of red cards. Concept 3 (gatekeeper 2026-11-23): designs 1 (IDEA-2009's 12-month rule plus the fast-signal condition, on a partly different symbol list) and 2 (IDEA-2009's rule plus a US500 context symbol and a condition; also a context-symbol variation of design 1) are such variations of a red card; the writer's own labels. Concept 4 (2026-11-23): its dossier has **0 cardable designs** (the concept is a long index against a short index; DESIGN §10 allows one direction in the equities bloc, and A16 item 5 leaves nothing to judge), so both lanes log `no card: rotation` for concept 4 and the hedge-conflict helper is not built for it. Concept 5 (2026-11-23): **1 cardable design**, for the literature lane; it is no existing card plus a condition, so the lane sets its flags as usual. The dossier's second design only ever buys (the Claude's-ideas brief excludes long-only main logic) and is listed there as not cardable, so that lane logs `no card: rotation` for concept 5. Concept 6 (2026-11-23): **1 cardable design**, for the literature lane; its long leg is IDEA-1041's long leg re-specified (the writer's own label), so it is such a variation of a red card and counts as seen. No Claude's-ideas design. Concept 2 has no Claude's-ideas design; until Sun 29 Nov that lane cards only the designs concept 3's dossier assigns to it.
- **Flags:** a popular concept is widely published, so `source overlap` is usually **yes** when a tested sample is cited; `seen family`
  stays as §3.7 defines it (the VWAP and RoboQuant projects only).
- **Results inside the week change nothing in the week:** a red design is final; the next design on the list goes ahead whatever came
  before it.
