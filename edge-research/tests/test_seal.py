"""Unit tests of sealing (engine/seal.py; DESIGN A22 item 10). A throwaway RSA key made in the test's own temporary folder; the
sealed folder is a temporary one too. Nothing here touches runs/sealed/ or any real key.

  ~/.venvs/fastbt/bin/python -m pytest tests/test_seal.py -q
"""
import os
import subprocess

import numpy as np
import pytest

from engine import basket as B, seal as S


@pytest.fixture(scope="module")
def keys(tmp_path_factory):
    d = tmp_path_factory.mktemp("throwaway-key")
    prv, pub = str(d / "test-private.pem"), str(d / "test-public.pem")
    subprocess.run([S.OPENSSL, "genrsa", "-out", prv, "3072"], check=True, capture_output=True)
    subprocess.run([S.OPENSSL, "rsa", "-in", prv, "-pubout", "-out", pub], check=True, capture_output=True)
    return prv, pub


@pytest.fixture
def box(tmp_path, monkeypatch):
    """A stand-in project folder; engine.seal's sealed folder is <box>/runs/sealed."""
    monkeypatch.setattr(S, "SEALED", str(tmp_path / "runs" / "sealed"))
    return tmp_path


def files(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs)


def log(n=500, seed=1):
    rng = np.random.default_rng(seed)
    return {"entry_t": np.sort(rng.integers(0, 10 ** 12, n)), "side": rng.choice([-1, 1], n), "r_net_ftmo": rng.normal(0, 1, n),
            "symbol": np.array(["EURUSD", "XAUUSD"])[rng.integers(0, 2, n)], "taken": rng.random(n) < 0.8}


def test_round_trip_with_the_test_key(box, keys):
    prv, pub = keys
    data = S.pack(log())
    rec = S.seal("BASKET-00-M0", "member-01", data, pub)
    assert files(box) == ["runs/sealed/BASKET-00-M0/member-01.enc", "runs/sealed/BASKET-00-M0/member-01.key"]
    assert rec["file"] == "runs/sealed/BASKET-00-M0/member-01.enc" and rec["plain_sha256"] == S.sha256(data)
    back = S.unseal(box / rec["file"], box / rec["key_file"], prv)
    assert back == data
    got, want = S.unpack(back), log()
    assert set(got) == set(want) | {"_salt"} and all((got[k] == want[k]).all() for k in want)
    assert S.verify(rec, base=str(box))


def test_what_is_on_disk_is_not_the_data(box, keys):
    data = S.pack(log())
    assert b"_salt.npy" in data and b"entry_t.npy" in data            # zip entry names are plain text in the payload
    rec = S.seal("g", "a", data, keys[1])
    enc, key = (box / rec["file"]).read_bytes(), (box / rec["key_file"]).read_bytes()
    assert b".npy" not in enc and data[:32] not in enc and enc.startswith(b"Salted__") and len(key) == 384
    rec2 = S.seal("g", "b", data, keys[1])                             # the same bytes again: a fresh secret, another file
    assert rec2["sha256"] != rec["sha256"] and rec2["key_sha256"] != rec["key_sha256"] and rec2["plain_sha256"] == rec["plain_sha256"]


def test_equal_or_empty_member_data_gives_different_hashes_and_equal_sizes(box, keys):
    """The row must hold no per-member fact: a member without trades cannot be told from its plain hash, and file sizes move
    only in 64 KiB steps."""
    empty = {"entry_t": np.zeros(0, np.int64), "r_net_ftmo": np.zeros(0), "taken": np.zeros(0, bool)}
    recs = S.seal_members("g", {"m1": empty, "m2": empty, "m3": log(40), "m4": log(900)}, keys[1])
    assert len({r["plain_sha256"] for r in recs.values()}) == 4 and recs["m1"]["plain_sha256"] != recs["m2"]["plain_sha256"]
    assert recs["m1"]["bytes"] == recs["m2"]["bytes"] == recs["m3"]["bytes"] == recs["m4"]["bytes"]      # all under one block
    assert len(S.pack(empty)) == S.BLOCK and len(S.pack(log(20_000))) % S.BLOCK == 0 and len(S.pack(log(20_000))) > S.BLOCK
    back = S.unpack(S.unseal(box / recs["m1"]["file"], box / recs["m1"]["key_file"], keys[0]))
    assert len(back["_salt"]) == 32 and len(back["entry_t"]) == 0
    with pytest.raises(ValueError):
        S.pack({"_salt": np.zeros(3)})
    with pytest.raises(ValueError, match="pack"):
        S.seal("g", "raw", b"not padded", keys[1])


def test_the_users_kind_of_key_opens_a_sealed_file(box, tmp_path):
    """An RSA-4096 pair with a passphrase-protected private half, as the user made on 2026-11-23 (this one is a throwaway)."""
    prv, pub = str(tmp_path / "t4096.pem"), str(tmp_path / "t4096-public.pem")
    subprocess.run([S.OPENSSL, "genrsa", "-aes256", "-passout", "pass:throwaway-test", "-out", prv, "4096"], check=True, capture_output=True)
    subprocess.run([S.OPENSSL, "rsa", "-in", prv, "-passin", "pass:throwaway-test", "-pubout", "-out", pub], check=True, capture_output=True)
    data = S.pack(log())
    rec = S.seal("g", "a", data, pub)
    assert (box / rec["key_file"]).stat().st_size == 512
    assert S.unseal(box / rec["file"], box / rec["key_file"], prv, passin="pass:throwaway-test") == data


def test_nothing_is_written_outside_the_sealed_folder(box, keys, tmp_path_factory):
    data = S.pack(log())
    other = tmp_path_factory.mktemp("elsewhere")
    for group, name in (("..", "x"), ("../..", "x"), ("g", "../x"), ("g", "sub/x"), (str(other), "x"), ("g/../..", "x")):
        with pytest.raises(ValueError):
            S.seal(group, name, data, keys[1])
    with pytest.raises(ValueError, match="only to runs/sealed"):
        S.seal("g", "x", data, keys[1], root=str(other))
    assert files(box) == [] and files(other) == []
    os.makedirs(S.SEALED)
    os.symlink(str(other), os.path.join(S.SEALED, "link"))             # a link out of the sealed folder is refused too
    with pytest.raises(ValueError):
        S.seal("link", "x", data, keys[1])
    assert files(other) == []


def test_a_sealed_file_is_never_overwritten_and_a_key_is_required(box, keys):
    data = S.pack(log())
    S.seal("g", "a", data, keys[1])
    before = {f: (box / f).read_bytes() for f in files(box)}
    with pytest.raises(FileExistsError):
        S.seal("g", "a", S.pack(log(seed=2)), keys[1])
    assert {f: (box / f).read_bytes() for f in files(box)} == before
    with pytest.raises(FileNotFoundError):
        S.seal("g", "b", data, str(box / "no-such-key.pem"))
    with pytest.raises(ValueError):
        S.seal("g", "c", b"", keys[1])
    with pytest.raises(ValueError):
        S.pack({"bad": np.array([object()], dtype=object)})
    assert files(box) == sorted(before)


def test_the_wrong_key_opens_nothing_and_a_changed_file_fails_the_hash(box, keys, tmp_path):
    rec = S.seal("g", "a", S.pack(log()), keys[1])
    other = str(tmp_path / "other.pem")
    subprocess.run([S.OPENSSL, "genrsa", "-out", other, "3072"], check=True, capture_output=True)
    with pytest.raises(subprocess.CalledProcessError):
        S.unseal(box / rec["file"], box / rec["key_file"], other)
    p = box / rec["file"]
    p.write_bytes(p.read_bytes()[:-1] + b"\x00")
    assert not S.verify(rec, base=str(box))
    assert not S.verify(dict(rec, file="runs/sealed/g/none.enc"), base=str(box))


def test_bars_are_computed_before_anything_is_written(box, keys):
    """The order item 10 asks for: judge in memory (report = basket totals only), then seal the members' data. The report and the
    seal records hold hashes and totals, never a member's figures."""
    import json
    import test_basket as TB                                           # its synthetic bars and members
    logs, members = TB.basket({s: TB.make_bars(10 + i) for i, s in enumerate(TB.SYMS)})
    report, private = B.judge(members)
    assert files(box) == []                                            # judged: nothing on disk yet
    payload = {f"member-{i + 1:02d}": dict(lg, taken=private["taken"][i]) for i, lg in enumerate(logs)}
    recs = S.seal_members("BASKET-00-M0", payload, keys[1])
    assert len(files(box)) == 2 * len(logs) and all(f.startswith("runs/sealed/BASKET-00-M0/") for f in files(box))
    row = json.dumps({"report": report, "sealed": recs})
    assert "r_net" not in row and "EURGBP" not in row and all(S.verify(r, base=str(box)) for r in recs.values())
    assert "bytes" in recs["member-01"]
    got = S.unpack(S.unseal(box / recs["member-01"]["file"], box / recs["member-01"]["key_file"], keys[0]))
    assert (got["taken"] == private["taken"][0]).all() and (got["r_net_ftmo"] == logs[0]["r_net_ftmo"]).all()


def test_seal_members_writes_nothing_if_one_payload_cannot_be_packed(box, keys):
    with pytest.raises(Exception):
        S.seal_members("g", {"a": log(), "b": {"bad": np.array([object()], dtype=object)}}, keys[1])
    assert files(box) == []
