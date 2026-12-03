"""A member's menu, chosen by walk-forward and stitched (DESIGN A24 part B, items 5-7, 10).

A member card may declare up to 3 slots: ordered ones (hold, a threshold; 3 options) and unordered ones (on / off, exit
style; 2 options), at most 18 variants with the default. Every variant is run over the research period; per walk-forward window
(pipeline.wf_windows: 24 months of training, 3 months traded unseen, first unseen month 2016-11) the variant with the best
neighbourhood-averaged training score is picked (pipeline.wf_select with the menu's arguments: the average runs along ordered
slots only; the score is the worst of the basket's named modes). The member's stream is its stitched unseen record.

Boundary rule (item 6): a trade open at a window boundary runs to its own exit, and the member takes no new entry on that symbol
meanwhile: an entry of the next pick while the earlier trade is still open is dropped for good (a shadow position). The stitched
record is still not exactly executable, because the new pick's log assumes its own earlier history; stitch() counts the entries
the rule drops and the trades that straddle a change of pick.

Frozen pick (item 10): the variant chosen on the last training window (2023-01 -> 2024-12), for the locked period and live.

Sealing: the picks and every per-variant figure are member data. Nothing here prints or returns them to a row; picks_hash() gives
the one salted hash over all members' picks in member order that a row may carry.
"""
import hashlib

import numpy as np

from engine import pipeline as P

A24 = P.TH["a24"]


def check_shape(shape, ordered):
    """A declared menu: at most 3 slots, 3 options on an ordered slot and 2 on an unordered one (item 5)."""
    if len(shape) != len(ordered) or not 1 <= len(shape) <= A24["max_slots"]:
        raise ValueError(f"menu: {len(shape)} slots; a menu has 1 to {A24['max_slots']}")
    for n, o in zip(shape, ordered):
        # an ordered slot with 2 options would always pick the first-listed one: each is the other's only neighbour, so both
        # get the same average and the tie goes to index 0 (sceptic, 2026-11-29). A 2-option slot is declared unordered.
        want = A24["max_options_ordered"] if o else A24["max_options_unordered"]
        if int(n) != want:
            raise ValueError(f"menu: a slot with {n} options; an ordered slot has {A24['max_options_ordered']}, an unordered "
                             f"one {A24['max_options_unordered']} (declare a 2-option slot as unordered)")
    return int(np.prod(shape))


def select(variant_logs, shape, ordered, default, modes, col="r_net_ftmo"):
    """The pick per walk-forward window. variant_logs: list (flat menu order, C order over the slots) of {mode: log}."""
    if len(variant_logs) != check_shape(shape, ordered):
        raise ValueError(f"menu: {len(variant_logs)} variant logs for a menu of shape {list(shape)}")
    return P.wf_select(variant_logs, list(shape), default=default, modes=list(modes), ordered=list(ordered), col=col)


def frozen_pick(variant_logs, shape, ordered, default, modes, col="r_net_ftmo"):
    """The pick of the last training window (2023-01 -> 2024-12): what the member trades in the locked period and live."""
    check_shape(shape, ordered)
    a, b = A24["frozen_pick_train"]
    use = [m for m in modes if m in variant_logs[0]]
    return P.wf_pick(variant_logs, P.month_ms(a), P.month_ms(b, 1), P.grid_neighbours(list(shape), list(ordered)), use, None,
                     default, col)


def stitch(variant_logs, choices, mode):
    """The member's stitched unseen record in one news mode, with the boundary rule. Returns (log, stats): stats holds counts
    only: trades kept, entries the boundary rule dropped, trades open across a window boundary where the pick changed, and the
    number of pick changes."""
    wins = P.wf_windows()
    if len(choices) != len(wins):
        raise ValueError(f"menu: {len(choices)} picks for {len(wins)} windows")
    parts, busy = [], {}                                    # busy: per symbol, the exit time of the last kept trade
    dropped = straddle = 0
    for k, (_, b, e) in enumerate(wins):
        lg = variant_logs[choices[k]][mode]
        if not P.n_of(lg):
            continue
        et = np.asarray(lg["entry_t"], np.int64)
        idx = np.flatnonzero((et >= b) & (et < e))
        if not len(idx):
            continue
        idx = idx[np.argsort(et[idx], kind="stable")]
        xt = np.asarray(lg["exit_t"], np.int64)
        sym = np.asarray(lg["symbol"]).astype(str)
        keep = np.zeros(len(idx), bool)
        for j, i in enumerate(idx):
            if et[i] >= busy.get(sym[i], -1):               # an exit comes before an entry at an equal timestamp
                keep[j] = True
                busy[sym[i]] = xt[i]
        dropped += int((~keep).sum())
        if k + 1 < len(wins) and choices[k + 1] != choices[k]:
            straddle += int((xt[idx[keep]] > e).sum())
        mask = np.zeros(len(et), bool)
        mask[idx[keep]] = True
        parts.append(P.take(lg, mask))
    log = P.concat(parts) if parts else {"entry_t": np.zeros(0, np.int64)}
    changes = int(sum(1 for k in range(1, len(choices)) if choices[k] != choices[k - 1]))
    return log, {"trades": int(P.n_of(log)), "dropped_at_boundary": dropped, "open_across_a_pick_change": straddle,
                 "pick_changes": changes, "windows": len(wins)}


def picks_hash(all_picks, salt):
    """One salted SHA-256 over every member's picks in member order (per member: its window picks, then its frozen pick). The
    row may carry this hash and nothing else about the picks (item 10); the salt lives in the sealed files."""
    if not isinstance(salt, (bytes, bytearray)) or len(salt) < 16:
        raise ValueError("menu: the picks hash needs a salt of at least 16 random bytes")
    h = hashlib.sha256(bytes(salt))
    for member in all_picks:
        h.update(b"|" + ",".join(str(int(x)) for x in member).encode())
    return h.hexdigest()
