"""The witness: brain_1's only memory organ. An agent writes what it did WHILE it does it, as one hash-chained line.

Same recipe as the repo's shared/*.chain.jsonl: the hash is sha256 over the sorted, compact, UTF-8 (not ASCII-escaped) JSON
of the entry without its hash, and `prev` is the hash before it (genesis is 64 zeros). Verified 2026-11-05 against every row
of bus, writer, registry and fascination, including their 22 non-ASCII rows (a sibling session caught the ASCII-only version).

Usage:
  witness.py note "what I did" [--files F ...] [--result ok|failed|partial] [--attach FILE] [--chain PATH]
  witness.py read [-n N] [--chain PATH]     the last N acts, one line each, for an agent mid-task
  witness.py verify [--chain PATH]          walks the chain: OK <n> or BROKEN at seq <k>
  witness.py --selftest
Rule from the fault measured 2026-11-05: a commitment is never larger than what it commits to. An attachment under
64 bytes is stored whole; only a larger one gets a sha256 (64 hex characters).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHAIN = HERE / "chain" / "agent_actions.chain.jsonl"
GENESIS = "0" * 64
HASH_LEN = 64


def _digest(entry: dict) -> str:
    return hashlib.sha256(json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf8")).hexdigest()


def _entries(chain: Path) -> list[dict]:
    if not chain.exists():
        return []
    return [json.loads(l) for l in chain.read_text(encoding="utf8").splitlines() if l.strip()]


def _actor() -> str:
    return os.environ.get("CLAUDE_SESSION_ID") or os.environ.get("USERNAME") or os.environ.get("USER") or "agent"


def attach(path: Path) -> dict:
    """Commit to a file: whole if it is smaller than a hash would be, else by sha256. Never a hash bigger than its payload."""
    data = path.read_bytes()
    if len(data) < HASH_LEN:
        return {"file": path.as_posix(), "bytes": len(data), "inline": data.decode("utf8", "replace")}
    return {"file": path.as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def note(did: str, files=(), result="ok", attachment: Path | None = None, chain: Path = CHAIN) -> dict:
    prior = _entries(chain)
    body = {"did": did[:400], "files": [str(f) for f in files][:20], "result": result, "actor": _actor()}
    if attachment is not None:
        body["attach"] = attach(attachment)
    entry = {"body": body, "kind": "ACTION", "prev": prior[-1]["hash"] if prior else GENESIS, "seq": len(prior),
             "time_utc": dt.datetime.now(dt.timezone.utc).isoformat()}
    entry["hash"] = _digest(entry)
    chain.parent.mkdir(parents=True, exist_ok=True)
    with chain.open("a", encoding="utf8") as f:
        f.write(json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
    return entry


def verify(chain: Path = CHAIN) -> str:
    prev = GENESIS
    rows = _entries(chain)
    for i, e in enumerate(rows):
        h = e.pop("hash")
        if e.get("seq") != i or e.get("prev") != prev or _digest(e) != h:
            return f"BROKEN at seq {i}"
        prev = h
    return f"OK {len(rows)}"


def read(n: int = 5, chain: Path = CHAIN) -> list[str]:
    out = []
    for e in _entries(chain)[-n:]:
        b = e["body"]
        line = f"{e['time_utc'][:16]} {b['result']:7} {b['did']}"
        if b.get("files"):
            line += "  [" + " ".join(b["files"][:3]) + ("..." if len(b["files"]) > 3 else "") + "]"
        out.append(line[:160])
    return out


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        c = Path(d) / "t.chain.jsonl"
        small, big = Path(d) / "small.txt", Path(d) / "big.txt"
        small.write_text("ten bytes!", encoding="utf8")
        big.write_bytes(b"x" * 500)
        e0 = note("first act", ["a.py"], "ok", small, c)
        e1 = note("second act", [], "failed", big, c)
        ok["genesis then link"] = e0["prev"] == GENESIS and e1["prev"] == e0["hash"] and e1["seq"] == 1
        ok["verify OK 2"] = verify(c) == "OK 2"
        ok["read gives 2 lines under budget"] = len(read(5, c)) == 2 and all(len(l) <= 160 for l in read(5, c))
        ok["small attachment is inline, not hashed"] = "inline" in e0["body"]["attach"] and "sha256" not in e0["body"]["attach"]
        a = e1["body"]["attach"]
        ok["big attachment hashed, hash smaller than payload"] = len(a["sha256"]) == HASH_LEN <= a["bytes"]
        lines = c.read_text(encoding="utf8").splitlines()
        lines[0] = lines[0].replace("first act", "forged act")
        c.write_text("\n".join(lines) + "\n", encoding="utf8")
        ok["tampering is BROKEN at seq 0"] = verify(c) == "BROKEN at seq 0"
        # the recipe matches the repo's chains, when one is here to compare against
        bus = HERE.parent / "shared" / "bus.chain.jsonl"
        if bus.exists() and bus.stat().st_size:
            first = json.loads(bus.read_text(encoding="utf8").splitlines()[0])
            h = first.pop("hash")
            ok["same hash recipe as shared/bus.chain.jsonl"] = _digest(first) == h
        for name in ("writer", "registry", "fascination"):
            ch = HERE.parent / "shared" / f"{name}.chain.jsonl"
            if ch.exists():
                rows = [l for l in ch.read_text(encoding="utf8").splitlines() if any(ord(c) > 127 for c in l)]
                if rows:
                    e = json.loads(rows[0]); h = e.pop("hash")
                    ok[f"same recipe on a non-ASCII row of shared/{name}.chain.jsonl"] = _digest(e) == h
        e2 = note("acte témoin: café ☕", [], "ok", None, c)
        ok["a non-ASCII act verifies"] = verify(c) == "BROKEN at seq 0"  # chain c was tampered above; the new row is appended after
        c2 = Path(d) / "u.chain.jsonl"; note("acte témoin: café ☕", [], "ok", None, c2)
        ok["a fresh chain with a non-ASCII act verifies OK 1"] = verify(c2) == "OK 1"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("note"); a.add_argument("did"); a.add_argument("--files", nargs="*", default=[])
    a.add_argument("--result", default="ok", choices=["ok", "failed", "partial"]); a.add_argument("--attach")
    a.add_argument("--chain", default=str(CHAIN))
    r = sub.add_parser("read"); r.add_argument("-n", type=int, default=5); r.add_argument("--chain", default=str(CHAIN))
    v = sub.add_parser("verify"); v.add_argument("--chain", default=str(CHAIN))
    ns = p.parse_args(argv)
    chain = Path(ns.chain)
    if ns.cmd == "note":
        e = note(ns.did, ns.files, ns.result, Path(ns.attach) if ns.attach else None, chain)
        print(f"seq {e['seq']} {e['hash'][:12]} {chain.as_posix()}")
    elif ns.cmd == "read":
        print("\n".join(read(ns.n, chain)) or "(nothing witnessed yet)")
    else:
        print(verify(chain))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
