"""index.ring: a hash ring that puts each key in one shard file, so adding a shard moves about 1/n of the keys, not all.

Card 182, bred from index.chunks x consistent-hash (grafting): chunks go to shards by a hash ring; plain modulo would
move nearly every key when a shard is added, the ring moves about one in n.

A library other index cards import, and a small CLI:

    python -B ring.py put <key> [<value>]      stores the value (or stdin's bytes) under the key
    python -B ring.py get <key>                prints the stored bytes, exit 1 when the key is absent
    python -B ring.py add-shard <name>         adds a shard and moves the keys the ring now gives it; prints "moved k of n"
    python -B ring.py --selftest

State is kept in the git folder (ring/), never tracked. Each shard is a folder; a key is one file named by its sha1,
holding JSON {"k": key, "v": hex bytes}. The ring has 64 points per shard. Cost every session: disk only; no hook.
Measured: not measured.
"""

import bisect
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

START, POINTS = ["s0", "s1", "s2", "s3"], 64


def digest(text: str) -> int:
    return int.from_bytes(hashlib.sha1(text.encode("utf-8")).digest()[:4], "big")


def members(root: Path) -> list:
    try:
        return list(json.loads((root / "shards.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return list(START)


def locate(shards: list, key: str) -> str:
    ring = sorted((digest(f"{name}#{i}"), name) for name in shards for i in range(POINTS))
    spot = bisect.bisect_right(ring, (digest(key), "￿"))
    return ring[spot % len(ring)][1]


def put(root: Path, key: str, value: bytes) -> str:
    shard = locate(members(root), key)
    folder = root / shard
    folder.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha1(key.encode("utf-8")).hexdigest()
    (folder / name).write_text(json.dumps({"k": key, "v": value.hex()}), encoding="utf-8")
    return shard


def get(root: Path, key: str):
    shard = locate(members(root), key)
    try:
        row = json.loads((root / shard / hashlib.sha1(key.encode("utf-8")).hexdigest()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return bytes.fromhex(row["v"]) if row.get("k") == key else None


def add_shard(root: Path, name: str) -> tuple:
    shards = members(root)
    if name in shards:
        raise SystemExit(f"REFUSED: shard {name} exists.")
    before, total, moved = list(shards), 0, 0
    after = shards + [name]
    root.mkdir(parents=True, exist_ok=True)
    (root / "shards.json").write_text(json.dumps(after), encoding="utf-8")
    for shard in before:
        for path in sorted((root / shard).glob("*")) if (root / shard).is_dir() else []:
            total += 1
            row = json.loads(path.read_text(encoding="utf-8"))
            if locate(after, row["k"]) != shard:
                target = root / locate(after, row["k"])
                target.mkdir(parents=True, exist_ok=True)
                os.replace(path, target / path.name)
                moved += 1
    return moved, total


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp()) / "ring"
    keys = [f"key-{n}" for n in range(1000)]
    for n, key in enumerate(keys):
        put(root, key, f"value {n}\x00\xff".encode("latin-1"))
    bad += ["put then get differed"] * any(get(root, k) != f"value {n}\x00\xff".encode("latin-1") for n, k in enumerate(keys))
    bad += ["an absent key was found"] * (get(root, "never-put") is not None)
    moved, total = add_shard(root, "s4")
    bad += [f"a fifth shard moved {moved} of {total} keys (limit 35%)"] * (total != 1000 or moved > 350)
    bad += ["a key was lost when a shard was added"] * any(get(root, k) is None for k in keys)
    return kit.report("INDEX RING", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    top = kit.root({"cwd": os.getcwd()})
    base = kit.home(top) / "ring"
    if a[:1] == ["put"] and len(a) in (2, 3):
        value = a[2].encode("utf-8") if len(a) == 3 else sys.stdin.buffer.read()
        put(base, a[1], value)
    elif a[:1] == ["get"] and len(a) == 2:
        found = get(base, a[1])
        if found is None:
            sys.exit(1)
        sys.stdout.buffer.write(found)
    elif a[:1] == ["add-shard"] and len(a) == 2:
        moved, total = add_shard(base, a[1])
        print(f"moved {moved} of {total}")
    else:
        sys.exit("usage: ring.py put|get|add-shard ... | --selftest")
