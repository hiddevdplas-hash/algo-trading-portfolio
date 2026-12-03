# Edge Research Pipeline: how it works (overview, 2026-11-29)

> **Portfolio copy** (2026-11-29): the basket route in plain words, as written for me. The own-money figure is neutralised; nothing else is edited. Since then the basket route has stalled: the evidence lane found no member that the reviewer accepted as clean (see the README).

A plain-words summary for the user. **`DESIGN.md` is the law** (addenda A22, A23, A24); where this file and DESIGN.md differ,
DESIGN.md wins. Where things stand today: `STATUS.md`.

**The goal:** a basket of 10–12 small, unrelated edges, judged as one portfolio, aiming at a portfolio Sharpe of 1 to 1.5, run on
CFD prop-firm accounts. Later baskets may hold up to 20 members.

## From A to Z, in plain terms

### Finding and reading
- Claude searches for papers on each trading concept and reads every one it can open, in full.
- Papers on sites that block Claude go on a wanted list (`concepts/PAPERS-WANTED.md`). **The user** downloads those in Safari into
  `papers-inbox/`; the papers helper session says which, and what to name them.
- For each paper Claude writes one note: what the effect is, who is on the other side, how big it is after costs, whether others
  confirmed it, and what speaks against it.
- A second, fresh Claude that sees only the note checks whether the rating fits. Notes that fail are sent back.
- The ratings per concept come only from checked notes (`concepts/RATINGS-EVIDENCE.md`).

### Designing: where Claude makes it unique
- A separate Claude, the basket writer, gets only the checked notes. It never sees a backtest.
- For each member it starts from the paper's rule as published, writes down why the edge should exist, and may add up to two
  conditions of its own (a filter, a different exit), each with a reason. It records what differs from the published rule and why.
- **Several versions can exist before any data is seen.** The writer may list a small menu for a member, for example the paper's rule
  and Claude's variation, or two or three stop distances. All versions are fixed on the card before anything runs.
- It picks ten well-supported members that should not move together, and fixes their weights. Ten well-supported members are
  preferred over twelve padded with weak ones (user, 2026-11-27).

### Checking before the run
- The gatekeeper checks the card mechanically, a reviewer checks each member's code for use of future data, and the sceptic reads
  the card. Then it is committed and frozen.

### The run
- The engine runs all members together on 2014–2024, once, under the prop firms' rules.
- Where a member has a menu, a walk-forward picks the version using only earlier data, never by anyone looking at results.
- Each member's results are sealed with the user's key. Only the basket's total and pass or fail are shown.
- The basket must beat a luck bar and survive stress tests.
- At most one basket is run per calendar month. Each basket tried raises the bar for the next.

### Proof and live
- The sceptic reads it, then the basket runs once on 2025 onward: data nothing was fitted to.
- If it holds: **the user** unseals the results, **the user** builds the cBot in cTrader, it runs a week on a free trial, and
  **the user** buys the first evaluation.
- No second account or bigger size until live results clear a statistical bar.

### What never happens
Looking at results and then changing a rule, adding a filter, or picking the better version. The simulations showed that this alone
lets an empty basket pass.

## The same steps as keywords

| | step | who |
|---|---|---|
| A | Find papers per concept row, legal copies only | evidence lane |
| B | Read in full, one note per paper | evidence lane |
| C | Blind check of each note | fresh checker session |
| D | Ratings table from checked notes | gatekeeper's script |
| E | Basket writer, isolated, sees evidence only | writer session |
| F | Member design: paper's rule, mechanism, at most two added conditions, exit with cost arithmetic; at most four parameters | writer |
| G | Optional menu, picked by walk-forward | writer, engine |
| H | Basket card: ten members, one per concept slot, weights fixed | writer |
| I | Mechanical check, look-ahead review, sceptic, commit | gatekeeper, reviewer, sceptic |
| J | Mechanics check: every member runs and trades; no results shown | engine |
| K | Luck check for this card; the bar can only rise | engine |
| L | Judged run 2014–2024, once | engine |
| M | Member results sealed to the user's key | engine |
| N | Bars: beat luck, enough positive years, no single member or year carrying it, every news mode | engine |
| O | Stress tests: noise, higher costs, zero swap income, neighbouring parameters, best trades and best symbol removed | engine |
| P | Sceptic before the locked period | sceptic |
| Q | Locked open, once, on 2025 onward | gatekeeper |
| R | Result: "not failed" or failed; a fail closes the basket | gatekeeper |
| S | Unseal member trade lists | **user** |
| T | One multi-symbol cBot | cBot session; **user** builds |
| U | Check on the firm's own prices | gatekeeper |
| V | One week on a free trial account | **user** |
| W | Sceptic before any money | sceptic |
| X | First evaluation: one 100k ticket, at most one a month, a fixed own-money cap | **user** |
| Y | Scale gate: no step-up until live results clear the bar | gatekeeper |
| Z | Review: kill rule, payouts fund further tickets, next basket | user, gatekeeper |

## What the user is needed for
1. A word to start each new session (the app starts sessions only on the user's own message).
2. Papers from sites that block Claude.
3. Unsealing results with the private key after a basket passes. The private key and its passphrase never enter the project.
4. Everything involving money or cTrader.

## Still to do before the research side is complete (2026-11-29)
| # | what | who |
|---|---|---|
| 1 | Sceptic's reading of the engine work, and fixes | sceptic, engine owner |
| 2 | The menu test, then menus wired into the basket run | engine owner |
| 3 | Ratings table from the checked notes | gatekeeper (first version made 29 Nov) |
| 4 | The basket writer's folder and brief | gatekeeper |
| 5 | Script that bars added conditions the old lanes already tested | gatekeeper |
| 6 | Script that turns a card into the engine's input files, with key and thresholds pinned | gatekeeper |
| 7 | The gatekeeper's half of the locked open | gatekeeper |
| 8 | The multi-symbol cBot | cBot session, user |
