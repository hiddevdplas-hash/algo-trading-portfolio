# Mining jobs (DESIGN A15; engine owner, for the mining session)

The mining session writes `mining/SPEC.md`, the sampler and the composer. The engine runs drawn rules like any job, with these
differences (`engine/mining.py`, `engine/runner.py`).

## The bound list (before the first mining job, A15 §1.2, SPEC §8)
- `mining/rules-sweep1.jsonl` (or `.jsonl.gz`): one line per drawn rule, `{"rule_id", "def_hash", "def"}`, where
  `def_hash = engine.mining.def_hash(def)` (SHA-256 of the canonical JSON: sorted keys, no spaces).
- `mining/BOUND.json`, committed with the list:

  ```json
  {"n_rules": 50000, "list_file": "mining/rules-sweep1.jsonl", "list_sha256": "<sha256 of the uncompressed bytes>",
   "sampler_sha256": "<...>", "composer_sha256": "<...>", "seed": <draw seed>, "null_seed": <null seed>,
   "strategy": "mining/composer.py:intents", "spec_sha256": "<sha256 of mining/SPEC.md>", "numpy_version": "<numpy.__version__>",
   "engine_hash": "<the pinned engine's hash>", "engine_commit": "<the pinned commit>", "null_symbols": [<the null's symbols>]}
  ```

- The runner refuses a mining job when:
  - BOUND.json is missing;
  - the list's SHA-256 differs;
  - a line's def_hash isn't the hash of its def;
  - the count isn't `n_rules`;
  - the job's `rule_id` is not on the list;
  - `def_hash(params)` differs from the list's;
  - **any job field differs from what the def gives** (`engine.mining.derived`): symbols, timeframe, class, context, series,
    engine filters (session / vol / regime only), period 2014-11 → 2024-12, all four modes, the strategy in BOUND.json;
  - the def's symbols / context / series lists aren't sorted;
  - **the stress or noise differs from the stage's fixed one** (`engine.mining.expected_stress`, SPEC §12; sceptic v2 condition 1):
    `g2-cost` ×1.5 spread (+ swap ×1.5 for class B / C); `g2-cost2x` per symbol (`stress.by_symbol`): ×2 outside the symbol's cash
    session for the x2-route symbols (`mining.CASH`), unchanged for none / G3 symbols, refused if the rule has no x2 symbol;
    `g2-swap0` zero positive swap (class B / C only); `g2-noise` the main noise (seed 7, jitter 1 spread, shift 1 bar); every other
    stage: no stress, no noise;
  - once `spec_sha256`, `numpy_version` and `engine_hash` are in BOUND.json: SPEC.md, numpy or the engine differ from them.
- The null's sign tables use BOUND.json's `null_symbols`, never the store's listing (sceptic v2 condition 3).
- Build every job with `engine.mining.job_for(rule_id, def, stage=...)`.

## The job
```json
{"idea_id": "M00001", "card": "mining/SPEC.md", "lane": "mining", "stage": "screen", "rule_id": "M00001", "def_hash": "...",
 "strategy": "mining/composer.py:intents", "params": <def>, "symbols": [...], "timeframe": "h1", "class": "B",
 "context": [], "series": [], "filters": {<session / vol / regime only>}, "period": ["2014-11", "2024-12"],
 "modes": ["M0", "M1", "M2", "M3"]}
```
- **Period:** always 2014-11 → 2024-12.
- **Modes:** all four in one row.
- **Inputs:** context symbols and outside series (A14) are allowed and are part of the rule's hash. No card row is needed for
  mining jobs.
- **Stages:**
  - `screen`: each drawn rule, once;
  - `judge-full` with `"full_trades": true`: rerun of a rule that reaches judging, for its full trade folders; same rule id and hash;
  - the cost test of A15 §10.4 for x2-route symbols: stage `g2-cost2x`; `job_for` fills the per-symbol stress from the def.
  - G2 rows `g2-noise` (with `noise`), `g2-cost`, `g2-cost2x`, `g2-swap0`, `g2-neighbour`, `g2-feed`: these carry
    `"parent_rule_id"` (on the list) and their own `rule_id`. A `g2-neighbour` def changes exactly one ordered parameter
    (n, t, p, H, m, fast, slow, w, T, stop_atr, r, b) from the parent's; every other G2 stage keeps the parent's def.
- **Not allowed:** a synthetic edge. Lane `mining-null` has no jobs (the null re-scores stored arrays).

## What the runner writes
- Rows go to `ledger-mining/<day>.jsonl` (git-ignored), with test ids `M<yyyymmdd>-<n>`. A row carries `rule_id`, `def_hash`,
  `parent_rule_id` and `full_trades`. A mining row is never written to `ledger/`, and a main row never to `ledger-mining/`.
- `runs/mining/<day>/<test_id>/compact.npz` holds, per news mode, `entry_t, exit_t, symbol (index into symbols), side, r_mid,
  r_net (FTMO)`; read it with `engine.mining.load_compact`. Per-symbol trade files are written only with `"full_trades": true`.
- The real-symbol zero-intent guard doesn't apply (sceptic item 4): a rule with no entry on a symbol still writes its row (zero
  trades, red), with the symbol in `zero_trade_symbols`, so every drawn rule has a row.

## Running
- **The sweep's runner is the pinned checkout** (A15 §10.6): a git worktree at one commit, run as

  ```
  EDGE_DATA_REPO="<main Edge Research folder>" ~/.venvs/fastbt/bin/python -m engine.runner --mining run
  ```

  Code (engine, composer) comes from the pinned checkout; queue, ledgers and runs from the main folder. Each row records the
  pinned engine hash.
- **Real jobs always first:** the mining runner claims nothing while any non-mining job is pending or running. It claims at most
  500 mining jobs at a time and stops at 10,000 mining rows a UTC day. The main runner never claims mining jobs.
- **Queueing:** `engine.runner submit` from the pinned checkout, with the same `EDGE_DATA_REPO`.

## After the draw
- `mining.count_k_mining`, then `mining.freeze_k` (once, at the null's review) → `mining/K-FROZEN.json`.
- `mining.null_run(paths, null_seed, 60)` → z\*.
- `mining.judge_row(row, frozen k, z*)` → `mining.record` (`runs/mining/g1.jsonl`).
- `mining.g2(...)` for G2 (year blocks from 2014-11, the mined side rule, fx2015 without the quarantine trades).
- `gatekeeper/open_locked.py <rule_id> mined` re-checks at the frozen k.
- `mining.ledger_hashes` daily, `mining.audit_hashes` to verify.
