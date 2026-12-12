"""shib - challenge-response spot check that someone really holds the same file you do, without shipping it (backs
the shibboleth skill).

Judges 12:6: the guards made everyone say "shibboleth"; only the real Gileadites could. Here the verifier picks k
random byte ranges with a fresh nonce; the holder answers sha256(nonce + range bytes) for each from their copy; the
verifier recomputes from its own copy. A holder who has a different, truncated, regenerated or partly fabricated file
fails a range wherever the copies differ; the nonce stops answers being prepared in advance or copied from a
manifest. Escape odds for a copy that differs in a fraction f of equal-size blocks: (1 - f)^k.

    python shib.py challenge big_cache.parquet --k 24 --len 4096 --out ch.json       # verifier (sizes from own copy)
    python shib.py respond ch.json their_copy.parquet --out ans.json                 # holder
    python shib.py check ch.json ans.json big_cache.parquet                           # verifier: PASS k/k or FAIL
    python shib.py k-for 0.01 --power 0.99          # ranges needed to catch a 1% difference with 99% probability
    python shib.py --selftest
"""
from __future__ import annotations

import hashlib
import json
import math
import secrets
import sys
import tempfile
from pathlib import Path


def challenge(size: int, k: int, length: int, seed: int | None = None) -> dict:
    import random
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    length = max(1, min(length, size))
    nblocks = max(1, size // length)
    picks = sorted(rng.sample(range(nblocks), min(k, nblocks)))
    nonce = secrets.token_hex(16) if seed is None else hashlib.sha256(f"seed{seed}".encode()).hexdigest()[:32]
    ranges = [[b * length, length] for b in picks]
    if size % length and len(ranges) < k:                       # the tail block, so truncation is visible
        ranges.append([nblocks * length, size - nblocks * length])
    return {"nonce": nonce, "size": size, "ranges": ranges}


def respond(ch: dict, path: Path) -> dict:
    data = path.read_bytes()
    out = []
    for off, ln in ch["ranges"]:
        out.append(hashlib.sha256(bytes.fromhex(ch["nonce"]) + data[off:off + ln]).hexdigest())
    return {"size": len(data), "answers": out}


def check(ch: dict, ans: dict, path: Path) -> dict:
    mine = respond(ch, path)
    bad = [i for i, (a, b) in enumerate(zip(mine["answers"], ans["answers"])) if a != b]
    if len(ans["answers"]) != len(mine["answers"]):
        bad.append(-1)
    return {"ok": not bad and ans["size"] == mine["size"], "size_match": ans["size"] == mine["size"],
            "bad_ranges": [ch["ranges"][i] for i in bad if i >= 0], "k": len(mine["answers"])}


def escape(f: float, k: int) -> float:
    return (1 - f) ** k


def k_for(f: float, power: float) -> int:
    return math.ceil(math.log(1 - power) / math.log(1 - f))


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        import random
        blob = random.Random(5).randbytes(100_000)
        a = d / "a.bin"
        a.write_bytes(blob)
        same = d / "same.bin"
        same.write_bytes(blob)
        ch = challenge(len(blob), 20, 1000)
        t("identical copy passes all ranges", check(ch, respond(ch, same), a)["ok"])
        bad = bytearray(blob)
        for blk in range(0, 100, 2):                       # half of all 1000-byte blocks altered
            bad[blk * 1000 + 7] ^= 0xFF
        b = d / "b.bin"
        b.write_bytes(bytes(bad))
        r = check(ch, respond(ch, b), a)
        t("copy differing in half the blocks fails", not r["ok"] and len(r["bad_ranges"]) >= 1)
        t("failing ranges are exactly the altered blocks",
          all((off // 1000) % 2 == 0 for off, _ in r["bad_ranges"]))
        trunc = d / "t.bin"
        trunc.write_bytes(blob[:99_500])
        t("truncated copy fails (size and tail)", not check(ch, respond(ch, trunc), a)["ok"])
        head_only = {"nonce": ch["nonce"], "size": len(blob), "ranges": [[0, 1000]]}
        t("size mismatch fails even when no sampled range differs",
          not check(head_only, respond(head_only, trunc), a)["ok"])
        ans = respond(ch, same)
        ch2 = dict(ch, nonce=secrets.token_hex(16))
        t("answers to an old nonce do not pass a new challenge", not check(ch2, ans, a)["ok"])
        t("fixed seed gives the same challenge", challenge(10_000, 5, 100, seed=3) == challenge(10_000, 5, 100, seed=3))
        t("fresh challenges differ", challenge(10_000, 5, 100) != challenge(10_000, 5, 100))
        odd = challenge(10_500, 50, 1000, seed=1)
        t("tail block included when k exceeds whole blocks", [10_000, 500] in odd["ranges"])
        t("escape odds (1-f)^k", abs(escape(0.05, 20) - 0.95 ** 20) < 1e-12)
        t("k-for 1% at 99% power = 459", k_for(0.01, 0.99) == 459)
        sims = 0
        rng = random.Random(9)
        for _ in range(300):
            c = challenge(len(blob), 3, 1000, seed=rng.randrange(10 ** 9))
            sims += check(c, respond(c, b), a)["ok"]
        t("3-range spot checks of a half-altered copy escape ~1/8 of the time",
          abs(sims / 300 - 0.5 ** 3) < 0.06)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    op = argv[0]
    if op == "challenge":
        ch = challenge(Path(argv[1]).stat().st_size, int(opt("--k", 24)), int(opt("--len", 4096)))
        Path(opt("--out")).write_text(json.dumps(ch, indent=1), encoding="utf-8")
        print(f"{len(ch['ranges'])} ranges of {opt('--len', 4096)} bytes; a copy differing in 5% of blocks escapes "
              f"with p = {escape(0.05, len(ch['ranges'])):.3f}")
        return 0
    if op == "respond":
        ans = respond(json.loads(Path(argv[1]).read_text(encoding="utf-8")), Path(argv[2]))
        Path(opt("--out")).write_text(json.dumps(ans), encoding="utf-8")
        print(f"answered {len(ans['answers'])} ranges")
        return 0
    if op == "check":
        ch = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        r = check(ch, json.loads(Path(argv[2]).read_text(encoding="utf-8")), Path(argv[3]))
        print(f"{'PASS' if r['ok'] else 'FAIL'} {r['k'] - len(r['bad_ranges'])}/{r['k']} ranges, size match "
              f"{r['size_match']}")
        for off, ln in r["bad_ranges"][:20]:
            print(f"  differs in bytes {off}..{off + ln - 1}")
        return 0 if r["ok"] else 1
    if op == "k-for":
        f, power = float(argv[1]), float(opt("--power", 0.99))
        print(f"{k_for(f, power)} ranges catch a copy differing in {f:.2%} of blocks with probability {power:.0%}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
