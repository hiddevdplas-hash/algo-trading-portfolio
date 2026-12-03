"""Sealed basket-member results (DESIGN A22 item 10): per-member logs and series are written only to runs/sealed/, encrypted to a
public key whose private half the user holds. No session can read them back.

How a file is sealed (the macOS openssl CLI, LibreSSL; nothing else is needed):
  1. a fresh random 256-bit secret per file (os.urandom), never written to disk in the clear;
  2. the data is piped to `openssl enc -aes-256-cbc -pbkdf2` with that secret (handed over on a pipe, not on the command line);
  3. the secret is wrapped with the public key: `openssl pkeyutl -encrypt -pubin -pkeyopt rsa_padding_mode:oaep`;
  4. two files land in runs/sealed/<group>/: <name>.enc (the data) and <name>.key (the wrapped secret).
The plain data exists only in this process's memory. The caller computes every bar that needs member data BEFORE it calls seal()
(engine.basket.judge does), and stores the returned SHA-256 hashes in its ledger-portfolio row.

What the row can show about a member (gatekeeper, 2026-11-25):
  - the plain-data hash is of a payload that holds 32 fresh random bytes (`_salt`), so equal or empty member data never gives
    equal or guessable hashes; the salt is inside the encrypted file, so the user can still confirm the hash after decrypting;
  - the payload is padded with random bytes (`_pad`) to a whole number of 64 KiB blocks, so a file's size shows only which
    64 KiB step the member's data falls in. That coarse size is the one per-member quantity visible outside the seal. It is
    allowed because it follows the trade count, which the mechanics check (item 15c) shows per member anyway.

Rules in code:
  - nothing is written outside runs/sealed/ (a path that leaves it is refused);
  - an existing sealed file is never overwritten;
  - the public key is engine/seal/public.pem, the public half of the user's RSA-4096 pair (committed 2026-11-29; SHA-256 starts
    1579a7adfa91bcde). Unit tests pass a throwaway test key by path. There is no private key anywhere in the project. The file
    is outside the engine hash; each basket's registry entry pins its SHA-256 and the runner refuses another key
    (engine.portfolio.check_key).

The user opens a file when the seal lifts (a basket that passed its locked open, item 10), in their own terminal. `rsautl` asks
for the private key's passphrase (LibreSSL's `pkeyutl -decrypt` cannot read a passphrase-protected key):
  openssl rsautl -decrypt -oaep -inkey <private.pem> -in <name>.key \\
    | openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass stdin -in <name>.enc -out <name>.npz
unseal() below is that same pair of commands for the unit tests' throwaway keys. No session calls it with the user's key.
"""
import hashlib
import io
import os
import subprocess
import zipfile

import numpy as np

from engine import pipeline as P

OPENSSL = "/usr/bin/openssl"
SEALED = os.path.join(os.environ.get("EDGE_DATA_REPO") or P.REPO, "runs", "sealed")   # beside the runner's runs/ (engine.runner.RUNS)
PUBLIC_KEY = os.path.join(P.ENGINE, "seal", "public.pem")
ITER = 200_000
BLOCK = 65_536
RESERVED = ("_salt", "_pad")
CIPHER = ("-aes-256-cbc", "-pbkdf2", "-iter", str(ITER))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _zip(arrays, pad):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in list(arrays.items()) + [("_pad", pad)]:
            b = io.BytesIO()
            np.lib.format.write_array(b, v, allow_pickle=False)        # an object array raises here
            z.writestr(zipfile.ZipInfo(k + ".npy"), b.getvalue(), zipfile.ZIP_STORED if k == "_pad" else zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def pack(arrays):
    """A dict of numpy arrays as the bytes of an .npz built in memory (loads without pickle), with 32 random bytes (`_salt`) and
    random padding (`_pad`, stored uncompressed) up to a whole number of 64 KiB blocks."""
    arrays = {k: np.asarray(v) for k, v in arrays.items()}
    if set(arrays) & set(RESERVED):
        raise ValueError(f"seal: the names {RESERVED} are reserved")
    arrays["_salt"] = np.frombuffer(os.urandom(32), np.uint8)
    n = 0
    for _ in range(4):                                                 # the pad's own header can move by a few bytes
        data = _zip(arrays, np.frombuffer(os.urandom(n), np.uint8))
        if len(data) % BLOCK == 0:
            return data
        n += -len(data) % BLOCK
    raise RuntimeError("seal: could not pad the payload to a whole block")


def unpack(data):
    z = np.load(io.BytesIO(data), allow_pickle=False)
    return {k: z[k] for k in z.files if k != "_pad"}


def _inside(path, root):
    root, path = os.path.realpath(root), os.path.realpath(path)
    return os.path.commonpath([root, path]) == root and path != root


def _run(args, data, secret=None):
    """Run openssl with `data` on stdin; the secret, if any, on its own pipe (fd handed over, never in argv or a file)."""
    if secret is None:
        return subprocess.run([OPENSSL] + args, input=data, capture_output=True, check=True).stdout
    r, w = os.pipe()
    try:
        os.write(w, secret + b"\n")
        os.close(w)
        w = None
        return subprocess.run([OPENSSL] + args + ["-pass", f"fd:{r}"], input=data, capture_output=True, check=True, pass_fds=(r,)).stdout
    finally:
        os.close(r)
        if w is not None:
            os.close(w)


def seal(group, name, data, public_key=None, root=None):
    """Encrypt `data` (the bytes of pack(): salted and padded) to runs/sealed/<group>/<name>.enc + .key. Returns the record for the ledger row: relative paths,
    sizes and SHA-256 of both files and of the plain data. Raises before writing anything if the target leaves the sealed folder
    or exists."""
    root = SEALED if root is None else root
    if os.path.realpath(root) != os.path.realpath(SEALED):
        raise ValueError("seal: member results are written only to runs/sealed/")
    public_key = PUBLIC_KEY if public_key is None else public_key
    if not os.path.isfile(public_key):
        raise FileNotFoundError(f"seal: no public key at {public_key}")
    if not isinstance(data, (bytes, bytearray)) or not len(data) or len(data) % BLOCK:
        raise ValueError("seal: data must be the bytes of seal.pack() (salted, padded to whole blocks)")
    folder = os.path.join(root, group)
    enc_path, key_path = os.path.join(folder, name + ".enc"), os.path.join(folder, name + ".key")
    if not (_inside(enc_path, root) and _inside(key_path, root) and os.path.dirname(os.path.realpath(enc_path)) == os.path.realpath(folder)):
        raise ValueError(f"seal: {group}/{name} leaves runs/sealed/")
    if os.path.exists(enc_path) or os.path.exists(key_path):
        raise FileExistsError(f"seal: {group}/{name} exists; a sealed file is never overwritten")
    secret = os.urandom(32).hex().encode()
    enc = _run(["enc", *CIPHER, "-salt"], bytes(data), secret)
    key = _run(["pkeyutl", "-encrypt", "-pubin", "-inkey", public_key, "-pkeyopt", "rsa_padding_mode:oaep"], secret)
    if bytes(data[:64]) in enc or secret in key or not enc.startswith(b"Salted__"):
        raise RuntimeError("seal: openssl did not encrypt")
    os.makedirs(folder, exist_ok=True)
    for p, b in ((enc_path, enc), (key_path, key)):
        with open(p, "xb") as fh:
            fh.write(b)
    rel = lambda p: os.path.relpath(p, os.path.dirname(os.path.dirname(os.path.realpath(root))))   # noqa: E731
    return {"file": rel(enc_path), "key_file": rel(key_path), "bytes": len(enc), "sha256": sha256(enc), "key_sha256": sha256(key),
            "plain_sha256": sha256(bytes(data)), "public_key_sha256": sha256(open(public_key, "rb").read())}


def seal_members(group, members, public_key=None, root=None):
    """Seal one file per member: members = {name: {array name: array}} (its trade log, taken mask, daily series ...). Every
    payload is packed first, so nothing is written if one of them cannot be. Returns {name: record}."""
    packed = {name: pack(arrays) for name, arrays in members.items()}
    return {name: seal(group, name, data, public_key, root) for name, data in packed.items()}


def verify(record, base=None):
    """True if the sealed files of a record are on disk with the recorded hashes (the sceptic's check: hashes, never content)."""
    base = P.REPO if base is None else base
    try:
        return (sha256(open(os.path.join(base, record["file"]), "rb").read()) == record["sha256"]
                and sha256(open(os.path.join(base, record["key_file"]), "rb").read()) == record["key_sha256"])
    except FileNotFoundError:
        return False


def unseal(enc_path, key_path, private_key, passin=None):
    """The bytes of a sealed file. For the unit tests' throwaway keys only: no session opens the user's private key. passin: the
    throwaway key's test passphrase as an openssl -passin argument."""
    secret = _run(["rsautl", "-decrypt", "-oaep", "-inkey", private_key] + (["-passin", passin] if passin else []),
                  open(key_path, "rb").read())
    return _run(["enc", "-d", *CIPHER], open(enc_path, "rb").read(), secret.strip())
