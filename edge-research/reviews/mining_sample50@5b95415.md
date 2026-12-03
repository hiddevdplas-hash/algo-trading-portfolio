# Look-ahead review: 50-rule seeded sample of the bound mining list (DESIGN A15 §1.4), commit 5b95415, 2026-11-17

**Verdict: PASS. All 50 rules clean.** (lookahead-reviewer agent; summary of its report.)
- Binding: `engine.mining.bound()` passes; list SHA-256 673997552fa1…, 50,000 rules, every def_hash recomputes; spec a68f4cf6…,
  composer 9753dcca…, sampler 0dff26c7…, numpy 2.0.2, engine c62d07775e5d match BOUND.json; composer unchanged since 1a58596.
- Sample: seed 9375309906280918020 (SPEC §10.1) reproduces exactly the 50 ids, in order; defs and hashes equal the bound list.
- Per rule: grammar checked against SPEC with an independent checker (also run over all 50,000 defs: no violations); `job_for` /
  `check_job` accept and every tampered field is refused; compiled on synthetic bars (stale / NaN context, COT catch-up and ties):
  lengths, stops, window, no use of `vol`, prefix-cut test (no look-ahead), exact mirror; `side` equals an independent loop
  implementation of SPEC §2–3 on every bar for all 50 (sabotage tests confirmed the comparison catches errors).
- Coverage note: OSC and TOD thin in the sample; 4 extra OSC-revert and 3 TOD-h1 rules from the list checked the same way: clean.
- Hardening for later (not this pinned sweep): `engine/mining.py` `derived()` drops a non-menu filter key silently instead of raising;
  the bound list has none.
Scripts: the reviewer's scratchpad (`review_sample_check.py`, `extra*.py`).
