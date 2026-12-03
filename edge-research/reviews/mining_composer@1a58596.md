# Look-ahead review: mining composer, sampler and SPEC (DESIGN A15 §1.4), main 1a58596, 2026-11-17

**Verdict: PASS.** No look-ahead, no full-period statistic inside the composer, no tick volume, no calendar, no anchored average, no
order without a stop. Long and short are mirror images by construction; NaN never becomes an entry. (lookahead-reviewer agent; report
as returned, condensed only in layout.)

Reviewed: `mining/SPEC.md`, `mining/composer.py`, `mining/sampler.py`, `mining/test_composer.py`, `mining/test_sampler.py`; engine code
they rely on (`engine/inputs.py`, `engine/series.py` `align`, `engine/context.py`, `engine/runner.py` `work`, and `engine/mining.py` /
`MINING-API.md` on branch `engine-a15`). No market data, nothing in `ledger-mining/` or `runs/mining/`. On main: 104 passed, 1 skipped
(`test_sampler.py` needs `engine.mining`, only on `engine-a15`).

## Shared parts
- Indicators (composer.py:38-100): clean (ATR(14), SMA, EMA, RSI, HH/LL use bars ≤ i, NaN in warm-up; HH/LL exclude bar i).
- Events and NaN (`_event`, :230-235): clean (true at i, defined and false at i−1; NaN never an entry).
- Mirror (`signals`, :238-253): clean (short = same function on negated prices / COT net; ATR shared; no side parameter).
- Stop, window, exits (`intents`, :256-278): clean (finite stop > 0 on every order; market entries; tp / time / none as SPEC §5).
- Never read: clean (no `vol`, calendar, VIX, files, network, randomness).

## Per block
- 3.1 BRK, 3.2 PULL (ties count as lowest), 3.3 TOD (Amsterdam close-time hour, H 1–22, m15/h1, no session filter), 3.4 MAX,
  3.5 OSC, 3.6 BAND (rolling, never reset): clean.
- 3.7 CTX (check 9): clean. Note: a stale bar at i−1 counts as "false", so a running breakout fires again on the first fresh context bar
  after a scheduled break; consistent with SPEC §2 / §3.7, one sentence in SPEC would make it explicit.
- 3.8 COT (check 9, A14 §2): clean (Legacy, non-commercial, futures only, current vintage; visible strictly after release; P52 over 52
  distinct releases, NaN with fewer; refuses mismatched release times).
- Engine filters (SPEC §4): clean on timing; regime threshold see 1.

## Findings (none is a FAIL)
1. Regime threshold (engine, DESIGN A4.5): per-symbol median over 2014-11 → 2016-10, inside the in-sample judged window; direction-free,
   disclosed in SPEC §4. Optional: expanding median in the engine, or note it in the judging record.
2. SPEC §10.2 finite-input tests miss PULL, TOD and a COT NaN stretch (test_composer.py:116-145); code is correct in probes. Add them.
3. Undocumented conventions: RSI = 50 with no movement and 100 with no losses (composer.py:81); both-sides-true cancels (composer.py:252).
   Mirror-symmetric; one line each in SPEC before the hash is bound.
4. Sampler report missing (sampler.py:209-218): per-symbol inclusion, family quotas, 50,000 distinct hashes, canonical round-trip.
5. Schema checks use `assert` (sampler.py:153-177), removed under `python -O`: raise ValueError or refuse -O.
6. test_sampler.py:64 seeds with `hash(rid)` (randomised per process): use `zlib.crc32(rid.encode())`.
7. Info: COT and other families leave engine-blocked entries for the engine to drop; expect large dropped counts for COT.
8. Info: SMA from one cumulative sum (composer.py:55-56) — causal; tiny rounding drift vs a cBot's trailing sum at exact ties.

**Before binding:** run `test_sampler.py` on the pinned `engine-a15` checkout, and settle 3 and 4 before the SPEC and sampler hashes go
into BOUND.json.
