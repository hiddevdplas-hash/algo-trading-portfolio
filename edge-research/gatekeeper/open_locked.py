"""Locked-period open (2025-01-01 ->): the gatekeeper's tool, once per candidate, with the user's go (CLAUDE.md, lanes/GATEKEEPER.md).

  ~/.venvs/fastbt/bin/python gatekeeper/open_locked.py IDEA-NNNN <route> [--mode M3]

DESIGN A11.4 guard, applied first: the candidate's stored G1 (the latest results/g1.jsonl row of that idea and route) must still
clear the luck bar at the k in the ledger TODAY (count_k over every real row so far), with the same sigma (the stored unseen years
and VR). Modes that no longer clear are dropped; if none is left the open is refused and recorded in gatekeeper/locked-checks.jsonl
as a luck-bar fail at open time ("refused: luck bar"); the locked period stays closed for it.

The open itself (running the candidate on 2025-01-01 ->) is not built yet for a process-1 idea: it comes with the first candidate.

BASKETS (process 2; DESIGN A22 item 13, A23 item 7, A25 items 6-11):

  ~/.venvs/fastbt/bin/python gatekeeper/open_locked.py BASKET-NN --open-date YYYY-MM-DD --root <folder outside the project>
      --inputs <folder> --sceptic gatekeeper/sceptic/<report>.md --user-go "<the user's words>" [--dry-check]

One open per basket. In order: the checks that read no data after 2024 (a standing judged row that passed, G2 complete and passed,
the A11.4 re-check, the A8.8 answers, the pinned sealing key, the committed sceptic report, the user's go, no earlier open); the
opening line with a fresh token in gatekeeper/OPENS.md, committed; the locked store built from the raw exports (2023-01 -> the
open date) on the root; the rate and news files copied in; engine.portfolio.locked_open (which checks everything again and runs
the members in its own process); the result line, committed; the store sealed to the user's key. A change to this script is read
by the sceptic before any open (A25 item 11).
"""
import argparse
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from engine import ideas as I, pipeline as P  # noqa: E402
from engine.hash import engine_hash  # noqa: E402

CHECKS = os.path.join(REPO, "gatekeeper", "locked-checks.jsonl")


def mined_recheck(stored, modes=None, k_path=None):
    """DESIGN A15 §4, §10.2: a mined candidate's bar at the open uses the FROZEN mining k (mining/K-FROZEN.json), never a recount,
    the same window (2014-11-01) and its stored VR and z*."""
    from engine import mining as MI
    k = MI.frozen_k(k_path)
    if stored["k"]["k"] != k:
        raise ValueError(f"{stored['rule_id']}: judged at k {stored['k']['k']}, the frozen mining k is {k}")
    out = {"k_then": stored["k"]["k"], "k_now": k, "modes": {}, "clears": [], "frozen_k": True}
    for m, g in stored["g1"].items():
        if (modes and m not in modes) or m not in P.eligible_modes(stored["g1"], allow_near_miss=False):
            continue
        L = g["luck"]
        bar = P.luck_bar(k, MI.FROM_MS, L["vr"])
        if abs(bar["sigma"] - L["sigma"]) > 1e-4:
            raise ValueError(f"{stored['rule_id']}/{m}: sigma {bar['sigma']} differs from the stored {L['sigma']}")
        b = max(bar["bar"], round(L["sigma"] * L["zstar"], 4)) if L.get("zstar") else bar["bar"]
        ok = g["daily_sharpe"] is not None and g["daily_sharpe"] >= b
        out["modes"][m] = {"sharpe": g["daily_sharpe"], "bar_then": L["bar"], "bar_now": b, "sigma": L["sigma"], "ok": ok}
        if ok:
            out["clears"].append(m)
    return out


def luck_recheck(stored, rows, modes=None, rho_fn=P.route_rho):
    """Re-applies the luck bar to a stored route G1 at today's k. Returns {k_now, modes: {mode: {sharpe, bar_then, bar_now, ok}},
    clears: [modes still clearing]}. The modes considered are the eligible ones when judged (pipeline.eligible_modes: M1-M3 passing
    or near miss; a near miss is never on the luck bar, a safety bar). Sceptic re-check 2026-11-15 (B): near misses were dropped."""
    kc = P.count_k(rows, stored["idea_id"], rho_fn=rho_fn)
    out = {"k_then": stored["k"]["k"], "k_now": kc["k"], "modes": {}, "clears": []}
    eligible = P.eligible_modes(stored["g1"])
    for m, g in stored["g1"].items():
        if (modes and m not in modes) or m not in eligible:
            continue
        if not g.get("luck"):
            raise ValueError(f"{stored['idea_id']}/{m}: the stored G1 has no luck bar")
        L = g["luck"]
        bar = P.luck_bar(kc["k"], stored.get("from_ms"), L["vr"])
        if abs(bar["sigma"] - L["sigma"]) > 1e-4:
            raise ValueError(f"{stored['idea_id']}/{m}: sigma {bar['sigma']} differs from the stored {L['sigma']}")
        s = L.get("sharpe", g["daily_sharpe"])                 # A18: an exit route's bar reads the drift-adjusted Sharpe (= daily_sharpe otherwise)
        ok = s is not None and s >= bar["bar"]
        out["modes"][m] = {"sharpe": s, "bar_then": L["bar"], "bar_now": bar["bar"], "sigma": L["sigma"], "ok": ok}
        if ok:
            out["clears"].append(m)
    return out


def guard(idea_id, route, modes=None, rows=None, g1_rows=None, checks=CHECKS, rho_fn=P.route_rho, mined=False, k_path=None):
    if mined:                                              # A15: the rule's judgement from runs/mining/g1.jsonl, frozen k
        if g1_rows is None:
            p = os.path.join(REPO, "runs", "mining", "g1.jsonl")
            g1_rows = [json.loads(x) for x in open(p) if x.strip()] if os.path.isfile(p) else []
        route = "mined"
    else:
        rows = P.read_ledger() if rows is None else rows
        g1_rows = I.read_g1() if g1_rows is None else g1_rows
    mine = [g for g in g1_rows if g["idea_id"] == idea_id and g["route"] == route]
    if not mine:
        raise SystemExit(f"{idea_id}/{route}: no stored G1 in {'runs/mining/g1.jsonl' if mined else 'results/g1.jsonl'}")
    stored = mine[-1]
    chk = mined_recheck(stored, modes, k_path) if mined else luck_recheck(stored, rows, modes, rho_fn)
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "idea_id": idea_id, "route": route, "engine_hash": engine_hash(),
           "g1_ts": stored["ts"], **chk,
           "result": "refused: luck bar" if not chk["clears"] else "guard passed"}
    with open(checks, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    return rec


# ====================================================================== baskets (DESIGN A22 item 13, A23 item 7, A25 items 6-11)
OPENS = os.path.join(REPO, "gatekeeper", "OPENS.md")
FX_PAIRS_28 = [a + b for i, a in enumerate(("EUR", "GBP", "AUD", "NZD", "USD", "CAD", "CHF", "JPY"))
               for b in ("EUR", "GBP", "AUD", "NZD", "USD", "CAD", "CHF", "JPY")[i + 1:]]
ATTRIBUTION = "Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>"


def _git(*args):
    import subprocess
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True)


def _committed(rel):
    return _git("ls-files", "--error-unmatch", rel).returncode == 0 and _git("diff", "--quiet", "HEAD", "--", rel).returncode == 0


def opening_lines(basket_id, text):
    """This basket's lines in the opens log: (opening lines, result lines)."""
    mine = [l for l in text.split("\n") if l.startswith("|") and f"| {basket_id} |" in l]
    return [l for l in mine if "| opening |" in l], [l for l in mine if "| result |" in l]


def restart_allowed(basket_id, text, has_row, has_sealed, crash_note):
    """A25 item 9. Returns None for a first open, "restart" for the one allowed re-start, or raises with the reason.
    A re-start needs a crash note, exactly one earlier opening line, no row and no sealed file; a second crash goes to the user
    and the sceptic."""
    opens, results = opening_lines(basket_id, text)
    if results or has_row:
        raise ValueError(f"{basket_id}: already opened; a basket has one open (A22 item 13)")
    if has_sealed:
        raise ValueError(f"{basket_id}: sealed files exist without a row; this goes to the user and the sceptic, not to a re-start")
    if not opens:
        if crash_note:
            raise ValueError(f"{basket_id}: a crash note was given but no earlier opening line exists")
        return None
    if len(opens) > 1:
        raise ValueError(f"{basket_id}: a second crash; this goes to the user and the sceptic (A25 item 9)")
    if not crash_note:
        raise ValueError(f"{basket_id}: an opening line exists without a result; a re-start needs --restart-after-crash '<note>'")
    return "restart"


def symbols_needed(basket):
    """Every symbol the locked store must hold: traded and context symbols, and all 28 FX pairs if a member reads a currency index."""
    out = set()
    for m in basket["members"]:
        out |= set(m["symbols"]) | set(m.get("context") or [])
        if m.get("fx_index"):
            out |= set(FX_PAIRS_28)
    return sorted(out)


def export_folder(symbol, raw_root):
    """The raw export folder of a symbol, by folder name or by its meta.json (names only: no price is read here)."""
    p = os.path.join(raw_root, symbol)
    if os.path.isfile(os.path.join(p, "meta.json")):
        return p
    for d in sorted(os.listdir(raw_root)) if os.path.isdir(raw_root) else []:
        mp = os.path.join(raw_root, d, "meta.json")
        if os.path.isfile(mp) and json.load(open(mp, encoding="utf-8-sig")).get("symbol") == symbol:
            return os.path.join(raw_root, d)
    return None


def _one_line(text):
    """A cell of the opens log: one line, no pipe (a line break would split the opening line the engine's guard reads)."""
    return " ".join(str(text or "").replace("|", "/").split())


def _append_opens(line, message):
    """Append one line to the opens log and commit only that file. If the commit fails (another session holds the git lock),
    the line is taken out again, so nothing is left half-written, and the caller is told."""
    before = open(OPENS, encoding="utf-8").read()
    with open(OPENS, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    r = _git("commit", "-q", "-m", message + "\n\n" + ATTRIBUTION, "--", "gatekeeper/OPENS.md")
    if r.returncode != 0:
        open(OPENS, "w", encoding="utf-8").write(before)
        raise RuntimeError("could not commit gatekeeper/OPENS.md (" + (r.stderr.strip().splitlines() or ["no message"])[-1] + ")")


def _commit_row(test_id, message):
    """Commit the one ledger-portfolio file that holds the row, and nothing else there."""
    from engine import portfolio as PF
    hit = [f for f in PF.files() if test_id and test_id in open(f, encoding="utf-8").read()]
    if len(hit) != 1:
        raise RuntimeError(f"the ledger-portfolio file of row {test_id} was not found")
    rel = os.path.relpath(hit[0], REPO)
    if _git("add", "--", rel).returncode != 0 or \
            _git("commit", "-q", "-m", message + "\n\n" + ATTRIBUTION, "--", rel).returncode != 0:
        raise RuntimeError(f"could not commit {rel}")


def seal_store(root, basket_id, public_key):
    """A25 item 10: after the open the locked store is sealed to the user's key. Writes <root>/../<basket>-locked-store.tar.enc and
    its wrapped key; the plain folder is then the USER's to move out of reach (this project never deletes)."""
    import secrets as _s, subprocess
    out = os.path.join(os.path.dirname(root.rstrip("/")), f"{basket_id}-locked-store.tar.enc")
    key = _s.token_hex(32)
    tar = subprocess.Popen(["tar", "-cf", "-", "-C", root, "."], stdout=subprocess.PIPE)
    # the key goes to openssl on its own pipe (fd 3), the tar stream on stdin; nothing is written to disk in the clear
    r, w = os.pipe()
    os.write(w, key.encode()); os.close(w)
    p = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", f"fd:{r}", "-out", out],
                       stdin=tar.stdout, pass_fds=(r,))
    os.close(r)
    tar.wait()
    if p.returncode != 0 or tar.returncode != 0:
        raise SystemExit("sealing the locked store failed; it stays as it is: tell the user and the sceptic")
    k = subprocess.run(["openssl", "rsautl", "-encrypt", "-oaep", "-pubin", "-inkey", public_key, "-out", out + ".key"],
                       input=key.encode())
    if k.returncode != 0:
        raise SystemExit("wrapping the store key failed; tell the user and the sceptic")
    return out


def preflight(a):
    """Every check that can be made before the opening line. Nothing here reads a price after 2024: it reads the ledger, the
    registry, git state, file names, the exports' meta files (dates only) and the rate and news files' rows (public calendar data;
    sceptic 2026-11-29: these may be fetched and checked before the line, market series only after it). Raises SystemExit with
    REFUSED on the first problem. Returns what the open needs."""
    from datetime import datetime, timezone
    from engine import portfolio as PF, locked as LK, store as ST, seal as SL, runner as R, costs as C, news as NW
    bid = a.basket
    rel = f"baskets/{bid}.json"
    if not os.path.isfile(os.path.join(REPO, rel)):
        raise SystemExit(f"REFUSED: {rel} does not exist")
    try:
        PF.check_folders()                                   # the repo's own ledger and sealed folder only (A25 item 10)
        b = PF.load_basket(os.path.join(REPO, rel))
        rows = PF.read()
        base = next((r for r in PF.basket_rows(rows, bid) if r.get("pass")), None)
        if base is None:
            raise ValueError(f"{bid} has no standing judged row that passed item 9")
        g2 = PF.g2_verdict(base["test_id"], rows, cot=any(PF.reads_cot(m) for m in b["members"]))
        if not g2["complete"] or not g2["pass"]:
            raise ValueError(f"{bid}'s G2 is {'not complete' if not g2['complete'] else 'failed'}: {g2['tests']}")
        PF.refuse_before_open(base)                          # A11.4 and A8.8 (A25 item 7)
        PF.check_key(bid)
        now = R.engine_hash()                                # A25 item 8: the judged row's engine, or an identical replay
        if now != base["engine_hash"]:
            rep = PF.replay_row(base["test_id"], now, rows)
            if rep is None:
                raise ValueError(f"the engine ({now}) is not the judged row's ({base['engine_hash']}); run the replay first, as "
                                 f"its own step: open_locked.py {bid} --replay")
            if rep.get("identical") is not True:
                raise ValueError(f"the replay on engine {now} is not identical to the judged row; the correction path, not the open")
        # A25 item 6: members and files exactly as the judged run used them (the members validated as the runner does)
        j = R.validate({"lane": PF.LANE, "stage": PF.STAGE_MECHANICS, "basket_file": rel}, True)
        if j["basket_file_sha256"] != base["basket_file_sha256"]:
            raise ValueError("the basket file is not the one the judged run used")
        PF.check_members_unchanged(j, base.get("basket_file_commit"), R)
        j.update(base_basket_file_commit=base.get("basket_file_commit"), base_null_commit=base.get("null_commit"))
        PF.check_same_files(j, R)
    except ValueError as e:
        raise SystemExit(f"REFUSED: {e}")
    a.sceptic, a.user_go = _one_line(a.sceptic), _one_line(a.user_go)
    a.restart_after_crash = _one_line(a.restart_after_crash) or None
    for name, relp in (("sceptic report", a.sceptic), ("basket file", rel), ("registry", "baskets/REGISTRY.json"),
                       ("this script", "gatekeeper/open_locked.py"), ("opens log", "gatekeeper/OPENS.md")):
        if not relp or not _committed(relp):
            raise SystemExit(f"REFUSED: the {name} ({relp}) is not committed or has uncommitted changes")
    if len(a.user_go) < 2:
        raise SystemExit("REFUSED: the user's go for this open, in their own words, is required (--user-go)")
    try:
        open_day = datetime.strptime(a.open_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        raise SystemExit("REFUSED: --open-date is YYYY-MM-DD")
    if a.open_date < "2025-01-02" or open_day > datetime.now(timezone.utc):
        raise SystemExit("REFUSED: the open date lies in the locked period and not in the future")
    root = os.path.realpath(os.path.expanduser(a.root))
    inp = os.path.realpath(os.path.expanduser(a.inputs))
    projects = os.path.realpath(os.path.dirname(REPO))
    for name, p in (("locked root", root), ("--inputs", inp)):
        for parent in (projects, os.path.realpath(ST.RESEARCH_STORE_ROOT)):
            if os.path.commonpath([parent, p]) == parent:
                raise SystemExit(f"REFUSED: the {name} lies inside the project folder or the research store")
    sealed_dir = os.path.join(SL.SEALED, PF.locked_group(bid))
    has_sealed = os.path.isdir(sealed_dir) and bool(os.listdir(sealed_dir))
    has_row = any(r.get("basket_id") == bid and r.get("stage") == PF.STAGE_LOCKED for r in rows)
    try:
        mode = restart_allowed(bid, open(OPENS, encoding="utf-8").read(), has_row, has_sealed, a.restart_after_crash)
    except ValueError as e:
        raise SystemExit(f"REFUSED: {e}")
    if mode is None and os.path.isdir(os.path.join(root, "store")) and os.listdir(os.path.join(root, "store")):
        raise SystemExit("REFUSED: a locked store already exists under the root; it is built at the open, not earlier (A25 item 10)")
    need = symbols_needed(b)
    folders = {s: export_folder(s, ST.RAW_ROOT) for s in need}
    missing = [s for s, f in folders.items() if not f]
    if missing:
        raise SystemExit(f"REFUSED: no export folder for {missing}; nothing was opened")
    end_ms = int(open_day.timestamp() * 1000) + 86_400_000 - 1
    short = [s for s, f in folders.items()                   # the exports' own meta: dates only, no price
             if int(json.load(open(os.path.join(f, "meta.json"), encoding="utf-8-sig")).get("last_tick_ms") or 0) < end_ms - 3 * 86_400_000]
    if short:
        raise SystemExit(f"REFUSED: the exports of {short} stop before the open date; refresh the exports first")
    rates, news_dir = os.path.join(inp, "policy_rates_locked.json"), os.path.join(inp, "news", "dates")
    if not os.path.isfile(rates) or not os.path.isdir(news_dir):
        raise SystemExit("REFUSED: policy_rates_locked.json or news/dates/ not found under --inputs (fetched at the open, with the "
                         "user's approval of 2026-11-29)")
    try:
        LK.check_rates(rates, C.RATES_COMMITTED)             # the pre-2025 part must equal the committed files
        LK.check_news(news_dir, NW.tracked(os.path.join("dates", "*.csv")))
    except ValueError as e:
        raise SystemExit(f"REFUSED: {e}")
    declared = sorted({str(x) for m in b["members"] for x in (m.get("series") or [])})
    if declared and not os.path.isdir(os.path.join(inp, "series")):
        raise SystemExit(f"REFUSED: members declare outside series {declared}, and --inputs has no series/ folder")
    return {"bid": bid, "rel": rel, "basket": b, "base": base, "root": root, "inputs": inp, "open_day": open_day, "mode": mode,
            "need": need, "folders": folders, "declared_series": declared}


def _result_and_seal(bid, row, root, inputs):
    """The result line, the row's commit and the sealing of the locked store: also what --finish does from an existing row."""
    from engine import seal as SL
    verdict = "not failed" if row.get("pass") else "failed"
    _append_opens(f"| {time.strftime('%Y-%m-%d %H:%M')} | {bid} | result | {verdict}; ledger test id {row.get('test_id')}; "
                  f"engine {row.get('engine_hash')} |", f"Locked open {bid}: result ({verdict})")
    _commit_row(row.get("test_id"), f"Locked open {bid}: ledger-portfolio row")
    archive = seal_store(root, bid, SL.PUBLIC_KEY)
    print(json.dumps({k: v for k, v in row.items() if k != "sealed"}, indent=1, sort_keys=True))
    print(f"{bid}: locked open done: {verdict}. The locked store is sealed to the user's key at {archive}.")
    print(f"THE USER now moves these two plain folders out of every session's reach (A25 item 10); this script deletes nothing:\n"
          f"  {root}\n  {inputs}")
    return row


def basket_open(a):
    """The one locked open of a basket. Order (A25): the pre-flight; the opening line with a fresh token, committed; only then
    the locked store is built and the open runs; the result line, committed; the store sealed. Any failure after the opening
    line is recorded as an 'aborted' line, the store is sealed, and no figure is shown."""
    import secrets, shutil
    from datetime import datetime, timedelta, timezone
    from engine import portfolio as PF, locked as LK, store as ST, seal as SL
    if a.replay:                                             # its own earlier step (A25 item 8); a research process, no 2025 data
        try:
            row = PF.replay(f"baskets/{a.basket}.json")
        except ValueError as e:
            raise SystemExit(f"REFUSED: {e}")
        print(f"{a.basket}: replay on engine {row.get('engine_hash')}: identical: {'yes' if row.get('identical') is True else 'no'}")
        return row
    if a.finish:                                             # the row exists but the script died before the result line
        rows = PF.read()
        row = next((r for r in rows if r.get("basket_id") == a.basket and r.get("stage") == PF.STAGE_LOCKED), None)
        opens, results = opening_lines(a.basket, open(OPENS, encoding="utf-8").read())
        if row is None or not opens or results:
            raise SystemExit("REFUSED: --finish needs a locked row, an opening line and no result line yet")
        return _result_and_seal(a.basket, row, os.path.realpath(os.path.expanduser(a.root)),
                                os.path.realpath(os.path.expanduser(a.inputs)))
    pf = preflight(a)
    bid, rel, base, root, inp = pf["bid"], pf["rel"], pf["base"], pf["root"], pf["inputs"]
    if a.dry_check:
        print(json.dumps({"basket": bid, "judged row": base["test_id"], "g2": "passed", "symbols": pf["need"],
                          "open date": a.open_date, "root": root, "mode": pf["mode"] or "first open"}, indent=1))
        print("dry check passed: nothing was written, and no price after 2024 was read")
        return pf
    now = time.strftime("%Y-%m-%d %H:%M")
    try:
        if pf["mode"] == "restart":
            _append_opens(f"| {now} | {bid} | crash note | {a.restart_after_crash} |", f"Locked open {bid}: note before the re-start")
        token = secrets.token_hex(16)
        _append_opens(f"| {now} | {bid} | opening | open date {a.open_date}; judged row {base['test_id']}; sceptic {a.sceptic}; "
                      f"user go: \"{a.user_go}\"; token {token} |", f"Locked open {bid}: opening line")
    except RuntimeError as e:
        raise SystemExit(f"NOTHING OPENED: {e}. No line is left in the opens log and no data after 2024 was read.")
    try:
        os.makedirs(os.path.join(root, "store"), exist_ok=True)
        start_ms = int(datetime.strptime(LK.WARM_FROM + "-01", "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
        cutoff_ms = int((pf["open_day"] + timedelta(days=1)).timestamp() * 1000)
        for s in pf["need"]:                                 # the store is built now, never earlier; nothing is printed from it
            ST.convert_symbol(pf["folders"][s], store_root=os.path.join(root, "store"), start_ms=start_ms, cutoff_ms=cutoff_ms,
                              log=lambda *x, **k: None, basket_id=bid, token=token)
        shutil.copy(os.path.join(inp, "policy_rates_locked.json"), os.path.join(root, "policy_rates_locked.json"))
        shutil.copytree(os.path.join(inp, "news", "dates"), os.path.join(root, "news", "dates"), dirs_exist_ok=True)
        if os.path.isdir(os.path.join(inp, "series")):
            shutil.copytree(os.path.join(inp, "series"), os.path.join(root, "series"), dirs_exist_ok=True)
        else:
            os.makedirs(os.path.join(root, "series"), exist_ok=True)
        row = PF.locked_open(rel, root, a.open_date, token)  # the engine checks everything again, then runs in its own process
    except BaseException as e:                               # no figure is shown; the abort leaves a committed trace
        kind = type(e).__name__
        row_exists = any(r.get("basket_id") == bid and r.get("stage") == PF.STAGE_LOCKED for r in PF.read())
        try:
            _append_opens(f"| {time.strftime('%Y-%m-%d %H:%M')} | {bid} | aborted | {kind} after the opening line; "
                          f"row written: {'yes' if row_exists else 'no'} |", f"Locked open {bid}: aborted ({kind})")
        except RuntimeError:
            pass
        try:
            archive = seal_store(root, bid, SL.PUBLIC_KEY)
        except SystemExit:
            archive = None
        print(f"ABORTED: {bid}: {kind} after the opening line. Nothing about the result is shown here.")
        print("A row was written: finish with --finish." if row_exists else
              "No row was written. This counts as the crash of A25 item 9: one re-start, with --restart-after-crash '<note>', "
              "and only if no sealed member file exists; a second one goes to the user and the sceptic.")
        print(f"THE USER now moves these plain folders out of every session's reach{' (sealed copy: ' + archive + ')' if archive else ''}:"
              f"\n  {root}\n  {inp}")
        raise SystemExit(2)
    return _result_and_seal(bid, row, root, inp)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0].startswith("BASKET-"):
        ap = argparse.ArgumentParser(description="The one locked open of a basket (A22 item 13, A23 item 7, A25 items 6-11)")
        ap.add_argument("basket")
        ap.add_argument("--replay", action="store_true", help="only replay the research run on the current engine (A25 item 8)")
        ap.add_argument("--finish", action="store_true", help="the row exists but the result line does not: write it and seal")
        ap.add_argument("--open-date", help="YYYY-MM-DD, the last day of data used")
        ap.add_argument("--root", help="the gatekeeper-only folder for the locked store, outside ~/Projects")
        ap.add_argument("--inputs", help="folder with policy_rates_locked.json, news/dates/ and series/, outside ~/Projects")
        ap.add_argument("--sceptic", help="the committed gate-2 sceptic report, repo-relative")
        ap.add_argument("--user-go", help="the user's go for this open, in their own words")
        ap.add_argument("--restart-after-crash", help="the note (time, what happened); one re-start only")
        ap.add_argument("--dry-check", action="store_true", help="run the pre-flight, then stop")
        a = ap.parse_args(argv)
        need = [] if a.replay else ["root", "inputs"] if a.finish else ["open_date", "root", "inputs", "sceptic", "user_go"]
        lack = [n for n in need if not getattr(a, n)]
        if lack:
            ap.error("missing: " + ", ".join("--" + n.replace("_", "-") for n in lack))
        return basket_open(a)
    ap = argparse.ArgumentParser()
    ap.add_argument("idea")
    ap.add_argument("route", choices=P.ROUTES + ("mined",))
    ap.add_argument("--mode", action="append", choices=("M1", "M2", "M3"))
    a = ap.parse_args(argv)
    rec = guard(a.idea, a.route, a.mode, mined=a.route == "mined")
    print(json.dumps(rec, indent=1))
    if rec["result"] != "guard passed":
        raise SystemExit(f"REFUSED: {a.idea}/{a.route} no longer clears the luck bar at k = {rec['k_now']}; the locked period stays closed")
    raise SystemExit("guard passed; the locked-period run itself is not built yet (engine owner, with the gatekeeper's go)")


if __name__ == "__main__":
    main()
