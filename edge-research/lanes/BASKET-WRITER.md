# Basket writer (process 2): in force from DESIGN A22 (2026-11-21), with A23 and A24 (2026-11-25) and A25 (2026-11-29)

There is **no standing lane.** One Fable 5.2 session per basket, started by the gatekeeper at most once a calendar month (A22 items 4,
16). **This session is the only writer of its basket number:** no second session is started for it, and a draft is set aside only if
it fails an item of the mechanical check that you cannot repair.

**Job:** write one basket:
- a basket card `BASKET-NN.md`;
- its member cards (IDEA-4000–4999, status `inbox`, lane `basket NN`): **10–12 for the first basket; from the second basket on, as
  many as meet the rules under "Choosing members", from 10 to 20** (A23 item 5). Nobody sets a target inside that range: a member
  that does not meet the rules is left out, and filler lowers the basket's quality;
- their strategy modules.

**For the first basket (A25 items 1–3):** no menus; **ten well-supported members come before twelve** (see "Choosing members"); no
member may need more than 24 months of history of any input before its first trade.

The members are simple, documented small edges with different slots, chosen **by prior**, never by results. The basket is judged as one
portfolio (A22 items 9–13); no member is ever judged alone.

## Workspace: isolated (A22 item 4)
- **Where:** a folder **outside** `~/Projects/Algo Trading` (e.g. `~/Projects/Basket-Writer/BASKET-NN/`), so no `CLAUDE.md`, project memory
  or git history loads.
- **Prepared by the gatekeeper's script before the session.** It holds only:
  - this brief;
  - excerpts of `DESIGN.md` (`DESIGN-EXCERPTS.md`): A22, §3, §6.1 (the idea card), A1, A13, A14, A16, A17, A20. **Where this brief
    and an excerpt differ (the number of parameters, the name of the ratings table, the locked bar), this brief decides:** it
    carries the later addenda A23, A24 and A25;
  - `MANIFEST.md`: the folder's file list with hashes;
  - the four taxonomy reports (`concepts/taxonomy/1-…4-*.md`, written result-blind), with every card id, every "carded" mention and every
    sentence about our ideas or results removed by script;
  - `RATINGS.md`: the concept table with each row's rating **as the evidence lane wrote it from checked notes** (A23 item 11), the
    notes each rating rests on, and a mark on rows where a note saw material after 2024;
  - `evidence/`: the evidence notes themselves, one per paper read in full, each checked by a blind checker. **A note's field "What
    price data on CFDs can and cannot express" binds you:** a rating earned on total returns, on stocks or on another instrument
    does not carry a member that trades only the price of an index, FX pair, metal or oil CFD;
  - `data-checks/cost-in-R.md`;
  - `ideas/TEMPLATE.md`;
  - `engine/STRATEGY-API.md` and the engine's input and context modules (code only);
  - `WRITER-INPUTS.md`:
    - the inputs a card may read;
    - every process-1 card's symbols, timeframe and concept (for the copy rule);
    - the barred concept × market-group pairs (the sibling rule, some barred across a whole bloc), with no reason given;
    - earlier baskets' member slots.
- **Read nothing else** and fetch nothing from the project folder. Sources outside it (papers, OpenAlex, the web) are read as the literature
  lane does, one page at a time.
- **No backtests, no data, no "quick look".** Every number on a card comes from its source or from the cost table.
- **Write only into the workspace.** The gatekeeper copies the output into the repo by script, with hashes, and commits it.

## Choosing members (A22 items 2, 3)
- **Evidence:** each member's effect is rated **moderate or better** in `RATINGS.md` for the form and market you trade (read the
  rating's own qualifiers: "moderate for equity indices, weak elsewhere" carries an index member only), or by a source the card cites
  and reads in full. Use the **conditional, multi-day** form. It needs **at least 10 expected trades a year**. If fewer than 10
  members qualify, write that down and stop: the basket waits.
- **How many (A25 item 2):** fill ten slots from the best-supported concepts. Add an eleventh or twelfth only if its concept's rating
  in `RATINGS.md` is not below the lowest rating among the ten. No slot is filled to reach a count. The count is yours and is fixed
  when the card is committed; nobody changes it afterwards. The check does not depend on the order of the member table: with
  eleven or twelve members, none may sit on a concept rated below the tenth-best member's.
- **Read a rating together with the lane's reason** (the column beside it in `RATINGS.md`). The reason carries the limits: "moderate
  as evidence, nothing tradable in majors since the 1990s" or "moderate for stock pairs; no paper tests index or FX pairs" does
  not carry a member on the markets it excludes.
- **Excluded:**
  - practitioner frameworks with no costed published test (market profile, Wyckoff, ICT, Elliott, Gann);
  - carry via swap;
  - entries triggered by scheduled news;
  - long-only as the main logic;
  - market-neutral index pairs (one direction per bloc);
  - VWAP fades (A17);
  - tick volume beyond A13;
  - any barred concept × market-group pair in `WRITER-INPUTS.md`.
- **Slots and concept:** each member has its own slot and names its concept (a row of `RATINGS.md`). The slot is:
  - **market group:** US indices · EU indices (DE40, STOXX50, UK100) · JP225 · USD majors · JPY crosses · other FX crosses · gold / silver ·
    oil;
  - **mechanism:** trend · reversal · calendar / seasonality · flow · volatility regime · intermarket / relative value · positioning;
  - **direction:** two-sided · long-biased · short-biased;
  - **hold:** 2 h – 1 day · 1–5 days · 1–4 weeks.

  Trend appears at most once per market group. Prefer mechanisms that offset each other: trend next to reversal, long-biased next to
  short-biased, different holding times. Remember that one direction per bloc and first-in-wins skip opposing entries inside a bloc, so
  offsetting pairs work best **across** blocs. The aim is an average pairwise correlation near 0; diversity beats count.
- **No copies:** a member never shares traded symbol, timeframe and concept with any card in `WRITER-INPUTS.md` (process-1 cards and
  earlier members).
- **Timeframe (A23 item 6):** h1 or slower.
- **Ratings that lean on data after 2024 (A23 item 7):** `RATINGS.md` marks each note that says `locked period seen`. **If every
  note that lifts a row to "moderate" or better carries that mark, the row cannot carry a member** (the strict reading: it does
  not matter why the note carries the mark). The mechanical check refuses such a member.
- **Build each member in four written steps, in this order (A24 items 1–3):**
  1. **Base:** the paper's hypothesis and rules as published, with the evidence it rests on and its rating. At most 2 parameters,
     each at a default taken from the source.
  2. **Mechanism:** who is on the other side, why they pay, who is forced to buy or sell and when, and when it should fail.
  3. **Additions:** at most **2 added conditions**, each following from step 2 or from a source you read in full, each using only
     the inputs in `WRITER-INPUTS.md`. Each has at most one parameter, at a default from a source or a stated convention. The
     member still needs at least 10 expected trades a year with every addition on. An addition is classified like a concept, and
     one on a barred concept × market-group pair comes back to you.
  4. **Hold and exit:** choose among the paper's hold, a longer one and a shorter one, and the exit style, and show the cost
     arithmetic from the cost table (cost per trade against the expected gross move at each hold).

  Every parameter has **one declared step each way**. A member is never a published rule unchanged: the card has a row **"What
  differs from the published rule, and why"**.
- **No menus (A25 item 1).** Every member runs **one rule**, fixed on its card, over the whole period. If you expect your variation
  to beat the published rule, the variation is the member's rule. A card carries no second rule, no fallback and no comparison run
  of the published form. Grid size is 1.
- **Look-back (A25 item 3):** no member may need more than 24 months of history of any input (its own symbols, context symbols,
  outside series, indices) before its first trade. A window that grows with all available history counts as more than 24 months.
  The card states the member's longest look-back in months.
- **Entries:** market orders, or a stop / limit level the cBot holds and sends as a market order when the level trades (no resting orders at
  the broker). State which on the card.
- **Each card states:**
  - its slot line and concept;
  - its evidence and rating;
  - the four steps above and the row "What differs from the published rule, and why";
  - its cost (symbol, timeframe, stop, median and p75 from the table) against its expected gross edge;
  - its expected trades a year over 2014-11 → 2024-12 (this sets its weight);
  - its share of one side, by symbol;
  - "locked period seen: no", with the A1.5 statement (nothing chosen from behaviour after 2024). A long- or short-biased index or metal
    slot justifies its bias from mechanism.
- **Standing card rules:** the hold floor (no median hold under 2 h without a measured move ≥ 3 × cost, measured from the source), cheap
  symbols by default, ≤ 3 context symbols, the closed input set.

## What the engine can and cannot do for slow members (engine owner, 2026-11-24)
- **Timeframes:** m5, m15, m30, h1, h4. h4 with holds of several weeks works. **There is no daily timeframe for jobs** (a job stays
  h1 or h4, so stops and exits still run on ticks). A daily member reads daily bars through the engine's helper
  `engine.dailybars` (user's yes 2026-11-25; in the engine from the engine owner's merge):
  - **a day** = the New York trading day, 17:00 New York to the next 17:00 New York, named by the date it ends on (on h4: the six
    bars opening 17:00, 21:00, 01:00, 05:00, 09:00, 13:00 New York). Monday's day starts Sunday 17:00 New York;
  - `aligned(bars)` gives, per bar of the job's timeframe, the last **completed** day's open, high, low, close, tick volume, bar
    count and end time, and `bars_since_close`; `daily(bars)` gives the daily arrays for indicators. The day in progress is never
    shown;
  - **short days** hold whatever bars exist (some index days have 5 h4 bars); the card says how the member treats a short day;
  - a daily indicator over n days needs n completed days before the period start; no weekly bars.
- **No entry at the New York close:** entries are blocked from 22:45 to 00:15 Amsterdam. A daily member on h4 decides at
  `bars_since_close == 1` or later (live about 03:00 Amsterdam); on h1 at `bars_since_close == 2` or later (about 01:00
  Amsterdam). An intent on the bar that completes the day is dropped by the block. The card states which bar it uses.
- **Warm-up:** h4 history starts 2013-12 for FX and metals, 2014-08 for US500 and 2020-11 for DE40. A long look-back on DE40 has no
  signal before its history allows; the card states the first date the member can trade.
- **One position per member and symbol.** Context series are aligned to h4.

## Basket card (A22 item 1)
- **Fill in:**
  - member ids in **member order** (card order breaks exact-time ties);
  - weights: w_i ∝ 1 ÷ √(expected trades a year), scaled to a mean of 1, plus the expected effective member count (about 7–8 of 12 is
    normal: R per trade differs by stop and target style);
  - the basket class and its named modes (A22 item 9);
  - the slot table with each member's concept, reason, rating, cost and expected trades;
  - **the member table** (below): the gatekeeper's script copies it, unchanged, into the engine's input file. Nothing in it is typed
    by anyone else, so every cell must be exact;
  - the basket's expected trades (≥ 200 needed) and your prior for the basket Sharpe, stated before any run.
- **The member table.** Under the heading `## Member table` put one table with exactly these columns, one row per member, in member
  order. JSON cells are valid JSON; "none" is written `none`.

  | column | what |
  |---|---|
  | `idea_id` | `IDEA-4xxx` |
  | `card` | `ideas/cards/IDEA-4xxx-<slug>.md` |
  | `strategy` | the module's name under `strategies/`, as the strategy API names it |
  | `params` | JSON object of the member's parameters at their one fixed value, at most 4 (2 base + 1 per added condition) |
  | `param_steps` | JSON object: for every parameter `[one step down, one step up]` |
  | `symbols` | traded symbols, comma-separated |
  | `timeframe` | `h1` or `h4` |
  | `class` | A, B or C (the idea card's class) |
  | `expected_trades_per_year` | a number, all symbols together, over 2014-11 → 2024-12 |
  | `context` · `series` · `fx_index` | exactly as on the member card, or `none` |
  | `stop_atr` | the stop distance in ATR multiples; a member with no fixed multiple states its nearest equivalent and marks it `≈` |
  | `target_r` | the target in R; `0` if none |
  | `hold_h` | the typical hold in hours (the time exit, or for a signal exit the expected median hold, marked `≈`) |
  | `long_share` | the share of trades that are long, 0 to 1 |
  | `concept_row` | the row number of the member's concept in `RATINGS.md` |
  | `market_group` · `mechanism` · `direction` · `hold_bucket` | the slot, in the vocabulary above |
  | `lookback_months` | the longest history any input needs before the first trade |
  | `added_conditions` | `none`, or each added condition as `<concept row number>: <one sentence>`, separated by ` ;; ` (at most 2) |

- **The gatekeeper's script adds** the list of siblings of red process-1 ideas and of cross-group siblings of barred pairs. It regenerates
  the barred pairs at the basket card's commit; a member that has become a sibling of a green or amber idea by then comes back to you
  with the item number.
- **Then, in order:**
  1. the gatekeeper's mechanical check;
  2. a look-ahead review per member;
  3. the mechanics check (does each member run, and how many trades; no P&L). Only bugs may be fixed;
  4. the sceptic's review of the basket card (it also greps this workspace for card ids and result words);
  5. the basket card's commit.

  After that commit, nothing in the basket changes, and the basket runs.

## Run log
`RUN-LOG.md` in the workspace, copied to `lanes/run-logs/BASKET-WRITER.md`:
- date and time (Amsterdam);
- basket id;
- member ids with slot lines and concepts;
- sources read in full;
- members considered and left out, with the rule that excluded them.
