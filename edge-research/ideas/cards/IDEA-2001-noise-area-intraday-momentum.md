# IDEA-2001: noise-area intraday momentum on US index CFDs

| field | value |
|---|---|
| status | inbox |
| lane | literature |
| source (OPERATIONS §4) | websites + whitepapers (Concretum Group research; Swiss Finance Institute working paper) |
| family | intraday momentum (volatility-band breakout from the open) |
| seen family (DESIGN §3.7) | no |
| seen family, why | none (not a repair of a RoboQuant template; no VWAP in the rules) |
| locked period seen (DESIGN A1) | **yes**: Concretum "Beat the Market" PDF, version of 22 Sep 2025, shows Jan–Aug 2025 (unseen remainder from Sep 2025) |
| data-mined | no |
| data-mined, why | no |
| source overlap | yes |
| source overlap, why | Zarattini-Aziz-Barbon, sample May 2007 - Apr 2024 (covers the whole window to 2024-04), 2025 version also shows Jan-Aug 2025; defaults from source: yes (N 14, m 1.0, grid) (gatekeeper, DESIGN A11.3, 2026-11-15) |
| grid size | 27 |
| class (DESIGN-CONSTRAINTS §0) | A intraday |
| two-sided | yes (paper trades both sides) |
| card version | v3 (2026-11-11: `locked period seen` field added per DESIGN A1; v2 (2026-11-11: evidence verified against the paper; rules unchanged, expectations cut)) |

> **Verified 2026-11-11 against:** Zarattini, Aziz, Barbon, "Beat the Market", full text, version of 22 Sep 2025 (first version
> 10 May 2024), from the Concretum page (https://concretumgroup.com/wp-content/uploads/2026/02/Beat-the-Market.pdf), and the
> RePEc record of SFI Research Paper 24-97 (https://ideas.repec.org/p/chf/rpseri/rp2497.html; SSRN 4824172 blocks automated access).
> Rules rebuilt from the description, no code copied. Strategy module: `strategies/idea_2001_noise_area_intraday_momentum.py`.
> The paper uses VWAP in its trailing stop; this card deliberately drops VWAP (band-only exit) to stay outside the VWAP seen family.
> **That choice removes the variant behind the headline numbers** (see Evidence).
> **Locked-period note for the gatekeeper:** the 2025 version of the paper's FAQ (Q24) prints monthly returns of the strategy for
> Jan–Aug 2025, inside our locked period. This lane has seen that table; it is deliberately **not** copied onto this card.

## Why should this exist
1. **Who pays:** when price leaves the range that the usual intraday noise explains at that time of day, it signals an order-flow
   imbalance (institutional execution spread over the day, hedgers, stop cascades). Those flows are price-insensitive and keep pushing;
   the counterparties are liquidity providers and mean-reversion traders who fade the break.
2. **Why it persists:** the edge is a low hit-rate trend payoff (many small losses, a few large wins): uncomfortable to hold, capacity
   limited intraday, and its returns cluster in volatile periods (2008, 2020, 2022), so it looks dead for years between them.
3. **When it should fail:** calm, range-bound years (2017, much of 2019 and 2021): many false breaks, each costing spread. Days dominated
   by one scheduled release where the move reverses.
4. **Evidence before testing:**
   - Zarattini, Aziz, Barbon (2024), "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)", Swiss Finance
     Institute Research Paper 24-97, SSRN 4824172. https://ideas.repec.org/p/chf/rpseri/rp2497.html ; full text:
     https://concretumgroup.com/wp-content/uploads/2026/02/Beat-the-Market.pdf . Practitioner paper (Concretum is the first author's
     firm), not peer-reviewed.
   - **Sample:** SPY, 1-min IQFeed bars, **May 2007 – Apr 2024**. Noise area as on this card: σ(t) = mean over the last 14 days of
     |close at t / 09:30 open − 1|; bounds from max/min(open, prior close); decisions and stops only at HH:00 / HH:30; all flat at 16:00.
   - **Costs:** included: $0.0035 per share commission plus $0.001 per share slippage, each side (≈ 1.8 bps a side at SPY's
     2007–2024 average price of $247, more in early years). Slippage from the authors' own 1,000-trade live test in April 2024.
     With the Kissell I-Star impact model instead, the headline Sharpe drops from 1.33 to 1.17 (FAQ Q15).
   - **Effect sizes (net of those costs), by exit variant:**
     | variant | sizing | IRR | vol | Sharpe | max DD | trades (17 y) | source |
     |---|---|---|---|---|---|---|---|
     | opposite band as stop (**no VWAP**) | 1× | 6.2% | 10.9% | **0.61** | 21% | 5,494 (1.3/day) | Table 1 |
     | current band + VWAP | 1× | 9.7% | 7.7% | 1.24 | 12% | 7,668 (1.8/day) | Table 2 |
     | current band + VWAP | vol-target, ≤ 4× | **19.6%** | 14.3% | **1.33** | 25% | 7,668 | Table 3 (headline) |
     | SPY buy & hold | 1× | 7.2% | 20.2% | 0.45 | 56% | — | Table 1 |
     The v1 card quoted the headline row (19.6%, 1.33, −25%): **correct numbers, wrong row for this card.** This card exits on the
     current band **without** VWAP, a variant the paper only illustrates (Fig. 5a) and never tabulates. The tabulated no-VWAP version
     has Sharpe 0.61 at 1×, worst day −10.3%, negative skew (−1.24); the VWAP stop is what moves it to 1.24. Expect this card's
     variant between the two, and closer to 0.61 than the v1 card implied.
   - Robustness in the paper: lookback 10 / 14 / 20 days gives Sharpe 1.23 / 1.35 / 1.33 (headline variant, FAQ Q6): flat, so `N` is
     a cheap parameter. Volatility multiplier: best Sharpe "at approximately 1.5" (Fig. 9), **chosen after seeing results**; the paper
     keeps 1.0. Futures (FAQ Q13, Jan 2007 – Sep 2024, headline variant): S&P 500 Sharpe 1.32, **Nasdaq 1.23**; average over 33
     futures 0.60. Profit is higher when SPY's 5-day RSI is low (proxy for dealer short gamma; Section 4.5), and in high-VIX regimes.
     Calendar years (headline variant, FAQ Q24): **2016 −12.8%, 2017 −6.9%**, 2010 +1.3%, 2019 +6.9%: the calm-year failure in point 3
     is real and lasts years.
   - **Out of sample:** no separate holdout in the paper. First version **10 May 2024** (v1 card said Nov 2024: wrong). Post-publication
     inside our research period, May–Dec 2024 (headline variant, FAQ Q24): ≈ +17% compounded. Our locked open (2025 →) is fully
     post-publication.
   - **Decay and costs (redone in R, v2):** the paper's per-trade **net** edge is ≈ 2.1 bps (no-VWAP: 6.8%/yr arithmetic ÷ 323 trades/yr)
     to 2.2 bps (VWAP: 10.0% ÷ 451); adding back its costs (≈ 3.6–5 bps round trip) gives **≈ 6–7 bps gross per trade** (v1 said 4–8
     bps: consistent). Decayed by half: ≈ 3.25 bps. 1 R = s × band width: the paper's example band is 0.30% at 10:30 and 0.60% at 15:30,
     so **1 R ≈ 30–60 bps** (v1 said 40–80). US500 CFD cost ≈ 1.25 bps.
     | 1 R | decayed gross | cost | net (decayed) | net (published size) |
     |---|---|---|---|---|
     | 30 bps | 0.11 R | 0.04 R | **+0.07 R** | +0.18 R |
     | 45 bps | 0.07 R | 0.03 R | **+0.04 R** | +0.12 R |
     | 60 bps | 0.05 R | 0.02 R | **+0.03 R** | +0.09 R |
     These use the per-trade edge of the **VWAP or opposite-band** variants; the no-VWAP Sharpe of 0.61 says this card's variant may
     earn less. Needed for green: ≥ +0.05 R after costs over ≥ 150 trades with t ≥ 2. Verdict: passes only if the effect holds at
     well over half its published size. Costs are not the binding constraint; the decayed edge of the band-only variant is.
   - Our sizing is 1 R per trade, not volatility targeting, so the Sharpe will not match the paper's even if the effect is real.

## Rules (defaults)
- **Symbols:** US500 (the paper's market), USTEC (Concretum's follow-up applies it to QQQ; same session, higher noise). Two symbols,
  one bloc; fewer tests.
- **Decision timeframe:** m15 bars; decisions only on bars closing at :00 and :30 ET, from 10:00 to 15:30 ET (the paper's 30-min grid).
- **Noise band:** for each time of day t (minutes after the 09:30 ET cash open), σ(t) = mean over the previous N trading days of
  |close at t / that day's 09:30 open − 1|. Today's bounds: Upper(t) = max(Open, prior cash close) × (1 + m·σ(t)),
  Lower(t) = min(Open, prior cash close) × (1 − m·σ(t)). Open = first price at or after 09:30 ET. Only closed bars and past days are used.
- **Entry:** at a decision bar close, if flat: close > Upper(t) → long; close < Lower(t) → short (market order).
  Re-entry allowed the same day after an exit; at most 10 trades a day (engine cap).
- **Stop:** broker-side, entry ∓ s × m·σ(t) × Open (the band width at that time, so the stop scales with the day's usual noise).
- **Exit:** at a decision bar close, if a long closes back below Upper(t) (short: above Lower(t)), close it (exit flag). Time exit at
  the close of the m15 bar ending 16:00 ET. If long and the bar closes below Lower(t), reverse (exit + new short in the same rule).
- **Expected trades per year:** the paper has 1.3 (no VWAP) to 1.8 (VWAP) trades a day → ≈ 650–900 for two symbols.
- **Walk-forward:** 24 / 3 (default).

## Parameters (at most 3 tuned)
| parameter | default | reason | allowed values (grid, declared now) |
|---|---|---|---|
| `N` (σ lookback, days) | 14 | the paper's choice; Sharpe flat over 10–20 in the paper | {10, 14, 20} |
| `m` (band multiplier) | 1.0 | the paper's band (1.5 was the paper's best Sharpe in hindsight; in the grid, not the default) | {1.0, 1.25, 1.5} |
| `s` (stop, × band width) | 1.0 | gives back one noise unit before the broker stop; the exit flag usually acts first | {0.75, 1.0, 1.5} |

Grid size 27. Fixed: 30-min decision grid, first decision 10:00 ET, last entry 15:30 ET, exit at the cash close.

## Prop fit
- Class A, flat by 16:00 ET (22:00 Amsterdam). Holds of 30 min to 6 h; median ≥ 15 min by construction (30-min grid).
- Friday entries after 19:50 UTC blocked by the engine (FTMO 2-h rule): loses the last 1–2 decision points in winter.
- News: 10:00 ET releases (ISM, consumer confidence) and FOMC 14:00 ET fall on decision times; the news modes flatten / block as
  designed. The rule never uses the calendar to enter.
- Trades per day ≤ 10 per strategy; one position per symbol.

## Amber budget (only if the quick screen says amber; each line written and committed before it runs)
| # | change | reason (what information it adds) | written (date) |
|---|---|---|---|
| V1 | **Price-only TWAP trailing stop with the current band (the paper's Table 2 exit, TWAP for VWAP).** Exit flag, at each decision bar close (the card's :00 / :30 grid, 10:00–15:30 ET, unchanged): a long closes if the bar closes below max(Upper(t), TWAP(t)); a short closes if it closes above min(Lower(t), TWAP(t)). TWAP(t) = the equal-weight mean of the closes of every closed m15 bar of today's cash session, from the bar opening at the 09:30 ET cash open (`engine.sessions`, never hard-coded) through the decision bar; no volume of any kind (no tick volume: a tick-volume VWAP stays parked, DESIGN A13.4, A17). Everything else as the card: the entry signals (close > Upper(t) / close < Lower(t), subject to the clarification below), Upper / Lower, the broker stop (s × band width), the 16:00 ET time exit, symbols US500 and USTEC, defaults N 14, m 1.0, s 1.0 and the grid of 27, all unchanged. (Wording corrected 2026-11-19, see the note below: the reverse rule and the entry set are not unchanged.) | The source's own exit (Zarattini, Aziz, Barbon, "Beat the Market", Section 3, Table 2: current band + VWAP as trailing stop), a documented mechanism of the cited paper, not a knob turned on our result; the card's base run used the band-only exit (paper Fig. 5a). Adds: whether an exit anchored to the session's average price, as the paper's, cuts the give-back the band exit leaves. **TWAP is not the paper's volume VWAP**, so the paper's Table 2 numbers (Sharpe 1.24 at 1×, and the 1.33 headline) are **not evidence for this variant**. Nothing is taken from the user's "VWAP × Gamma Playbook" PDF (its Oct 2026 examples are locked period). Not VWAP seen family (DESIGN §3.7): from the paper, not from the old VWAP project (gatekeeper chat 2026-11-18 11:58, user: "Yes, pass it on"). **Needs a module change** (TWAP and the combined exit behind a parameter, absent = identical base outputs) and a look-ahead review before it runs. **Clarification (2026-11-19, gatekeeper decision, before any V1 result; mechanical fix decided on synthetic bars only):** with `twap_trail` on, no same-side entry is taken on a bar where V1's exit fires, so a long needs close > Upper(t) and ≥ TWAP(t), and a short needs close < Lower(t) and ≤ TWAP(t). Without this, a long whose bar closes above Upper but below TWAP would be closed and re-opened on the same tick (the kernel runs bar-close exits before new intents): spread paid, never flat, not what the paper's exit means. Applies only with `twap_trail` on; base entries unchanged. Effect on synthetic bars: about 1 in 30–80 entries dropped on random walks, says nothing about the market. Module: param `twap_trail` (absent or False = byte-identical base outputs). **Notes before V1 runs (2026-11-19, from the look-ahead review PASS at 6484ad5, `reviews/idea_2001_noise_area_intraday_momentum@6484ad58e14f.md`; card text only, no code change):** (1) **A17.3:** V1 trades exchange holidays and early closes: `engine.sessions` has no holiday table, a day counts if it has a bar opening at the 09:30 ET anchor, and the TWAP averages whatever session bars exist. The minimum is 2 closed bars since the anchor before any signal (the first decision bar, closing 10:00 ET, averages the 09:30 and 09:45 bars). The TWAP uses the close, not a typical price. (2) **NaN:** a NaN close anywhere in today's window gives no entry **and no exit flag** at every later decision bar that day; an open trade then waits for its broker stop or the 16:00 ET flag (kept as coded; no band-exit fallback). (3) **Wording:** V1's entries are a **subset** of the base entries. The reverse rule changes under the clarification: a long whose bar closes below Lower(t) but above TWAP(t) exits without reversing (the short needs close ≤ TWAP); shorts mirrored. The job passes `twap_trail` as a JSON boolean. | 2026-11-19 (literature lane, interactive), after the screen T20261115-012856 |
| V2 | **DESIGN A18 X2: 1 R trailing stop** behind the best bar close since the fill (A18 item 3 and "A18 definitions" 5: the module's m15 close, the engine's trail side; first tightened at the first bar close after the fill, then only at bar closes, never looser than the initial stop; paused in news windows; the tighter of it and any module trail applies). Job-level engine override on the **base card's** exits, not on V1; no time-exit change; flags, entries, symbols, defaults and grid unchanged. k = all real test rows at the time it runs (A18 item 2: first screened before A18). | A18 item 3 reason, quoted from the card's cited source (the card at its first screen, `card_commit` 5a10ae8, cites it under Evidence): Zarattini, Aziz, Barbon, "Beat the Market", version of 22 Sep 2025, Section 3 "Strategy Description", p. 11: *"By design, the active intraday strategy is vulnerable to sudden market reversals, which can be triggered by news releases or other fundamental catalysts that can provoke dramatic shifts in market character. A trailing stop set at the opposite side of the Noise Area exacerbates this vulnerability, as the portfolio can suffer dramatically on such days."* Next, pp. 11–12: *"This scenario highlights the need for adjustments in our base model to mitigate losses during abrupt market reversals."* (Text from the Concretum PDF cited on the card; "suffer" restored where the extracted text dropped the ff ligature.) Fit, for the gatekeeper's check: the line is about intraday moves reversing before the position's exit; it names the opposite-band stop, while this card already exits on the current band (the paper's first fix, Fig. 5a). Whether that reaches this card's exit is the gatekeeper's call. No result, slice, symbol, period or trade statistic of ours is cited (A18 item 3). | 2026-11-19 (literature lane, interactive) |
| V3 | **none** | V3: none, no pre-result reason (lane pass 2026-11-20 02:30). Checked against the card at its first screen (`card_commit` 5a10ae8) and its cited source: the paper's other levers there are a grid value (m ≈ 1.5, l. 60), other markets (futures, Nasdaq, l. 61), volatility-target sizing (l. 53) and its VWAP exit (already V1): none is a variation under §6.4 / this pass's rules. The one conditioning line, l. 61–62 ("Profit is higher when SPY's 5-day RSI is low … (Section 4.5), and in high-VIX regimes"), is evidence, not a rule: it names no threshold, so any threshold would be set now with the base, V1 and V2 results in view, and it is a volatility-regime filter that coincides with a slice the screens showed (vol), so it cannot add information beyond that slice. Not used. | 2026-11-20 (lane pass) |

**Budget (2026-11-19):** 3 variations in all, never topped up (DESIGN §6.4). Ledger: one IDEA-2001 row (screen T20261115-012856), no
variation run. Written now: V1 (TWAP exit) and V2 (A18 X2). Left: V3. **V1 and V2 are both trailing exits on the base card's entries (V1's entries a subset of them, see V1's clarification): if both
run, they are two tries at the same idea** (a trailing exit that cuts give-back), and each is its own ledger test (k). The gatekeeper
checks V2's quote against `card_commit` 5a10ae8 and records it in `gatekeeper/REVIEW-FIXES.md` before V2 runs; V1 runs only after its
module change passes the look-ahead review.

## Results (ledger test ids only; numbers live in the ledger and the digest)
- quick screen:
- amber variations:
- tuning / walk-forward:
- stress:
- gatekeeper:
