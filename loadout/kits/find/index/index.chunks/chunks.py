"""Every chunk of a text stored once by its SHA-256, under scratch/chunks/: put, get, has. Card 023 (index.chunks).

    python .claude/hooks/chunks.py put <file> [...] [--store S]    one line a file: id, chunks, chunks newly stored
    python .claude/hooks/chunks.py get <id> [--store S]            the exact bytes back (a text's id, or a chunk's hash)
    python .claude/hooks/chunks.py has <id> [--store S]            exit 0 if stored, 1 if not
    python chunks.py --selftest

Core only: front end over index.chunk's cutter (chunk_store.chunks: content-defined cuts, a cut after a line the
content chose, so an edit changes its own chunk and not the ones after it). This piece keeps what that one does not:
plain files named by SHA-256 (scratch/chunks/c/<aa>/<hash> a chunk, scratch/chunks/t/<id> a text's list of chunk
hashes; id = SHA-256 of the whole text), no database, and the library cards 031, 032 and 035 import (put, get,
chunk, has, sha). Nothing is ever deleted. Why: card 023, bred from restic's design document and system 2: a text
seen twice costs its disk once. Cost every session: disk only, 0 at start. Measured: not measured (the floor: put
then get is byte-exact on random inputs, one changed line re-stores one or two chunks; the selftest checks both).
"""

from __future__ import annotations

import argparse
import hashlib
import random
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)   # installed: None, chunk_store sits beside
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece("index.chunk"))] if LOADOUT else [])
import chunk_store  # noqa: E402

STORE = Path("scratch") / "chunks"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file(store: Path, name: str) -> Path:
    return store / "c" / name[:2] / name


def put(store: Path, data: bytes) -> tuple:
    """(id, chunk count, chunks newly stored). A chunk already there is not written again."""
    names, fresh = [], 0
    for part in chunk_store.chunks(data):
        names.append(sha(part))
        where = _file(store, names[-1])
        if not where.is_file():
            where.parent.mkdir(parents=True, exist_ok=True)
            where.write_bytes(part)
            fresh += 1
    ident = sha(data)
    recipe = store / "t" / ident
    if not recipe.is_file():
        recipe.parent.mkdir(parents=True, exist_ok=True)
        recipe.write_text("\n".join(names), encoding="ascii")
    return ident, len(names), fresh


def chunk(store: Path, name: str) -> bytes:
    """One chunk by its hash, or by 8 or more leading characters of it (a pointer). KeyError when none or many."""
    hits = list((store / "c").glob(f"{name[:2]}/{name}*")) if len(name) >= 8 else []
    if len(hits) != 1:
        raise KeyError(name)
    return hits[0].read_bytes()


def get(store: Path, ident: str) -> bytes:
    recipe = store / "t" / ident
    if not recipe.is_file():
        return chunk(store, ident)
    return b"".join(chunk(store, n) for n in recipe.read_text(encoding="ascii").split())


def has(store: Path, ident: str) -> bool:
    try:
        get(store, ident)
        return True
    except (KeyError, OSError):
        return False


def selftest() -> int:
    store, rng, bad = Path(tempfile.mkdtemp(prefix="chunks-")) / "s", random.Random(23), []
    for n in range(1000):
        data = bytes(rng.choice(b"ab\n xyz") for _ in range(rng.randrange(1, 300)))
        if get(store, put(store, data)[0]) != data:
            bad.append(f"round trip failed on input {n}")
            break
    text = "".join(f"line {n} says {n * 7919 % 1013}\n" for n in range(120)).encode()
    first = put(store, text)
    second = put(store, text.replace(b"line 60 says", b"line 60 CHANGED"))
    bad += [f"one changed line re-stored {second[2]} chunks"] * (second[2] > 2 or second[2] < 1)
    bad += ["same text stored again wrote chunks"] * (put(store, text)[2] != 0)
    bad += ["has says no for a stored text"] * (not has(store, first[0]))
    bad += ["has says yes for an unknown id"] * has(store, "0" * 64)
    head = chunk_store.chunks(text)[0]
    bad += ["a chunk pointer did not return its chunk"] * (chunk(store, sha(head)[:10]) != head)
    for item in bad:
        print("  " + item)
    print("CHUNKS FAILED" if bad else "CHUNKS OK")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="chunks.py")
    ap.add_argument("verb", choices=["put", "get", "has"])
    ap.add_argument("what", nargs="+")
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args()
    store = Path(a.store)
    try:
        if a.verb == "put":
            for name in a.what:
                ident, n, fresh = put(store, Path(name).read_bytes())
                print(f"{ident} {n} chunks {fresh} new")
        elif a.verb == "get":
            sys.stdout.buffer.write(get(store, a.what[0]))
        else:
            return 0 if has(store, a.what[0]) else 1
    except (OSError, KeyError) as err:
        print(f"chunks: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
