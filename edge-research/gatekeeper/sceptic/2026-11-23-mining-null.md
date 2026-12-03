# Sceptic report: the A15 mining sweep's null, before any real verdict (2026-11-23)

Gate: DESIGN A15 §5.4. Agent: `oos-sceptic`, started cold by the gatekeeper at about 19:20 Amsterdam, reported at about 19:33. The text
below is the agent's report as returned, unedited.

---

**VERDICT: PASS WITH CONDITIONS.** The null is a faithful implementation of A15 §5 / §10.3 and SPEC §9, z* = 3.311 is right, and the bar stays at the formula's z_k (4.7486 at k = 50,094; 1.5068 Sharpe at VR 1). I do not block. Three things must be done before the first real verdict (conditions 1–3); none changes a number.

I recomputed everything myself. I looked at no real (unflipped) result, read nothing after 2024-12-31, nothing under `~/cAlgo/Exports/`, and wrote only to my scratchpad. No heavy run overlapped 20:10–20:45 (mine ended 19:31 Amsterdam time).

## What I reproduced

| check | result |
|---|---|
| Pin's own `null_rule` re-run over all 50,000 files × 60 replicates | equals `NULL-SWEEP1.json` on all 60 (max and count) |
| My own implementation, written from the A15 / SPEC / A10–A11 text (own loader, flip, Amsterdam day, screen, bars, daily Sharpe, Newey-West VR) | 0 eligibility disagreements over 3,000,000 rule-replicates; largest z difference 0.0019 (the code rounds Sharpe to 3 and σ to 4 decimals); z* = 3.311 |
| Sign tables | mine equal the pin's `sign_tables` for all 60 × 39 × 3,716 entries; one sign per (bound symbol, Amsterdam entry day), same table for every mode and rule |
| Costs | unflipped (net = flipped mid − (mid − net)) |
| Eligibility | green on M0 at FTMO costs, then trades ≥ 200, PF ≥ 1.15, ≥ 6 of 10 year blocks positive, hold-time bar, in at least one of M1–M3; best standardized Sharpe over those modes |
| Standardization | same `g1`, `variance_ratio` and σ (0.3173, 10.168 years from 2014-11) that `judge()` uses |
| Seed and count | 2028128550524854714 reproduces from its public string; bound in `BOUND.json` on 17 Nov 15:57, before the first job (16:08); exactly 60 replicates, numbered 0–59 |
| Inputs | 50,000 rows, 50,000 distinct rule ids equal to the bound list, every `def_hash` matches, all lane `mining`, stage `screen`, engine `c62d07775e5d`, period 2014-11 → 2024-12, four modes, no `supersedes`, sequence 1…50,000 unbroken; the file's `ids_sha256` equals SHA-256 of the sorted test ids; no entry outside the window |
| Code that ran | pin clean at 0f6e916, engine hash recomputed `c62d07775e5d`; `engine/` identical to the bound merge 76a85fd; null code committed 17 Nov 15:54, before any result |
| Nothing judged yet | no `mining/K-FROZEN.json`, no `runs/mining/g1.jsonl`, no `mining/REPORT.md`; `runs/mining/` holds only the 50,000 `compact.npz` |

## Does the distribution look like a correct null? Yes.

- **Counts:** 291 eligible null rules in 60 replicates, mean 4.85, variance 4.71 (Poisson-like), range 0–11. Screen-green null rules: 8.0 a replicate (2–15).
- **No rule passes mechanically:** 267 distinct rules make up the 291; the most any one rule is eligible is 3 of 60. So no rule is carried by unflipped positive swap.
- **Standardization is right, about 4% conservative.** Without costs and without bars, the flipped standardized Sharpe over 46,302 rules has mean 0.00–0.04 and sd 0.96 (3 replicates). The 0.96 is explained: √252 against 261 weekdays a year, and σ0 0.3173 against 1/√10.168 = 0.3136, together 0.971. Tails are thinner than normal (|z| > 3: 0.19% against 0.27%).
- **Why z* sits far below z_k:** costs.
  - Without costs the null's best rule is 3.59 / 3.96 / 4.07 in three replicates (an independent normal maximum would be about 4.17), still below 4.75.
  - With costs the mean standardized net Sharpe is −9.1 and only 2% of null rules are positive.
  - The eligible ones are the cheap, low-count rules: median 311 trades and 0.048 R cost a trade, against 2,342 trades and 0.127 R for all rules.
- **What it means:**
  - Under this null about 0.0001–0.001 rules clear z_k per sweep (tail fits above 2.0–2.5), against the nominal 0.05.
  - The null alone would put a 5% bar near z = 3.0 (Sharpe 0.96); the bar in force is 1.5068.
  - That gap is the price of "no route to a lower bar" (A15 §4) and is not an argument to lower it. The per-(symbol, day) flip was accepted on 17 Nov only as a raise-only check.
  - Zero finalists is the most likely outcome, and it would be the design working.
  - If a real rule does clear 1.507, luck as this null measures it is not the explanation. The open questions are then what a sign flip cannot see: drift on indices and gold, fill artefacts in the engine, and cost-model gaps. G2, the 25% side rule, the cost routes and the candidate review must carry those.

**Can the null make the bar too low? No.**
- `judge()` replaces the bar only when z* > z_k.
- k is at least 50,000.
- A VR below 1 does not lower σ.
- The statistic and the bar share one function.

## Conditions, most serious first

**1. The A15 §2 hash record was never kept. A committed rule was broken; it must be recorded before any verdict.**
- **Evidence:** `mining/LEDGER-HASHES.md` does not exist on main or in the pin. A15 §2 requires one line per file per day; `ledger-mining/` is outside git, so this was its only tamper evidence across 17–23 Nov.
- **How much it matters:** no number in the null depends on it. I checked integrity another way:
  - every `compact.npz` was written within 1 s before its ledger row and none was modified later (last 23 Nov 09:50:06);
  - each ledger file's modification time equals its last row's timestamp;
  - row timestamps rise with test ids.
- **What it cannot do:** the gap cannot be filled backwards. Whether to accept it is the user's call.
- **Do now, before `freeze_k`:** run `mining.ledger_hashes`, log the missed days plainly, commit. My values, for comparison:

| file | bytes | SHA-256 |
|---|---|---|
| 2026-11-17.jsonl | 14,646,219 | `37577f460f656fe073455234c68bf0b8dd22889337eccc8e7a97833126c88698` |
| 2026-11-18.jsonl | 28,033,092 | `bed35dc64ef6a4f197700cd18c2c7db49380889e0ffbbfaea4e65747183855eb` |
| 2026-11-19.jsonl | 70,943,950 | `78a8d5e25db547a7977f7610db35b54d606a1e03d46c1fdb29bc9d4845944e4a` |
| 2026-11-20.jsonl | 70,846,939 | `8827c277c5a5c236f2e031f8607696939eb44554323165b4897ab0db32746d85` |
| 2026-11-21.jsonl | 70,906,503 | `02ba365fad009ccb336b3a93e4bf724500dc19df9c9df009ab0d656d43658d99` |
| 2026-11-22.jsonl | 70,905,187 | `0dd29e1895235fe6b7a81171accd3e5524924bfbf1f3fd631d4fd566185fa6e5` |
| 2026-11-23.jsonl | 28,130,029 | `f7d4a955dda4aa06f9ac7b40ac0c2e43f7282ebc6e05cfc210581f8c13483b2d` |

- **Also pin the arrays the null read.** 50,000 files, 28,161,193,157 bytes; SHA-256 of the manifest (lines `<test_id> <sha256 of compact.npz>`, sorted, newline-joined) = `4622d6eeeb3d23759ffff424954b32c168d356e8877599eec13bf9a6cf013d12`. Judging should verify it reads the same arrays.
- **What would change my mind:** nothing needed beyond the record and the user's acceptance.

**2. There is no committed judging driver, and `judge_row` does not apply the screen.**
- **Evidence:**
  - `engine/mining.py:350-357` judges whatever row it is given in all four modes and returns `eligible` from M1–M3; it never calls `is_green` on M0.
  - The runner writes mining rows with `zone: None` (pin `engine/runner.py:489`), so no screen verdict is stored anywhere.
  - The null requires M0 green first (`null_statistic`, line 415).
- **How much it matters:** a driver that calls `judge_row` on all 50,000 rows would judge a wider population than A15 §3.2 allows and than the null covered. At z = z_k the bar is unchanged, but a rule not green on M0 could then become a "finalist" against the rule.
- **Fix before judging:**
  - commit the driver before it runs;
  - M0 `is_green(r_net_ftmo)` first, the same function the null used;
  - a unit test that a rule that is not green on M0 is never eligible.
- **Two wiring facts for that driver:**
  - Row `run_path` values are relative to the pin (`../../Edge Research/runs/mining/...`). From main, `judge_row` needs `data_repo=<pin path>`, or it fails with file-not-found (loud, not a wrong number).
  - The functions judging uses (`g1`, `luck_bar`, `variance_ratio`, `year_blocks`, `is_green`, `daily_sharpe`, `daily_series`) have the same logic in the pin (`c62d07775e5d`) and main (`c7cb3bc3e995`). I diffed both: main adds only an optional `lag` argument, the A18 / A20 blocks, and threshold blocks `a18` / `a20`. State in the log which checkout judges.

**3. `freeze_k` must be called from main, with the count made reproducible.**
- **Evidence:** the pin's `count_k_mining` predates A20 item 4 (it counts every `is_real` row); main's uses `k_rows`. Today both give 94 main real rows (0 stress rows are out of k), so **k = 50,094, z_k = 4.7486, bar 1.5068**. I recomputed this from `ledger/` (80 screen, 9 tune, 5 amber rows).
- **How much it matters:** nothing today. A real row from tonight's 20:15 screen run would make k 50,095 with the same z_k to four decimals.
- **Fix:** freeze at this review; put the main ledger's last test id (now T20261123-021986) and the time in `freeze_k`'s `note`.

**4. The null's driver script is not in the repo (low).**
- **Evidence:** nothing in main or the pin contains `ids_sha256` or calls `null_run`, yet `NULL-SWEEP1.json` carries those provenance fields.
- **How much it matters:** the output reproduces from the committed functions, so this is a record gap only.
- **Fix:** commit the driver or put the exact command in `mining/LOG.md`.

**5. Clock label (trivial).** `LOG.md` gives the go at 19:16 and the run as 19:14–19:19. The commit carrying the go is 19:13:31 and the run started 19:14:14, so the order is right and the label is wrong.

## Clean
- **Leakage:** null code, seed, replicate count and symbol list were fixed before the draw; nothing changed after a result; no real verdict exists.
- **Multiplicity:** k counts all 50,000 drawn rules plus the 94 main real rows; the null adds no rows and nothing to k.
- **z* rule:** highest null value 3.301 (replicate 57) + 0.01 = 3.311; z = max(4.7486, 3.311) = 4.7486.
- **SNB-type flipped gaps:** no outlier; the top 8 null values come from 8 different rules across 6 replicates.

## What would make me BLOCK (none occurred)
- a replicate not reproducing;
- a sign that differs across modes or rules, or is not per (symbol, entry day);
- flipped costs;
- null eligibility or standardization that differs from `judge()`;
- inputs that are not the sweep's 50,000 bound rows at one engine hash;
- a replicate count or seed other than the bound ones;
- any real verdict computed before this review;
- any use of z* or this report to lower the bar.

## Not checked
- I did not re-run any rule through the engine, so I cannot say the compact arrays equal what the engine would produce today.
- I did not read any real metric or the unflipped performance of any rule.
- I did not review the G2 code or the composer.
- I did not run the pytest suite. The unit tests do not test `null_statistic`'s eligibility; my reimplementation covered it.

## Files
- <repo>/mining/NULL-SWEEP1.json
- <repo>/engine/mining.py (null 369–461, k 273–297, judging 306–357)
- <repo>/engine/pipeline.py (100–103, 230–310)
- <repo>/mining/BOUND.json and <repo>/mining/PIN.json
- <projects>/.pins/edge-mining-sweep1 (the pinned checkout)
- My scripts and outputs (scratch, nothing in the project):
  - <scratchpad>
  - <scratchpad>
  - <scratchpad>
  - <scratchpad>
