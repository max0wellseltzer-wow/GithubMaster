"""Store a text once by content: cut where the content says, keep each chunk by its hash. Standard library only.

    python .claude/hooks/chunk_store.py put <file> [...] [--store S]    one line a file: its id, chunks, bytes newly stored
    python .claude/hooks/chunk_store.py get <id> [--store S]            the text back, exactly

A cut falls after a line whose own BLAKE2b hash is 0 modulo EVERY, once the chunk holds at least LEAST lines, and
always at MOST lines. Where a cut falls depends on the line before it, not on its place in the text, so an edit
changes its own chunk (and at most a neighbour it merges with or splits from): the chunks after an inserted line
are the chunks they were (fixed-size blocks all shift; ticket 19's experiment 19: fixed blocks reused 0%). A chunk
is kept once in one SQLite file (default .claude/chunks.sqlite) under 8 bytes of its hash; a text is kept as the
list of its chunks' hashes, and its id is the hash of that list. "Newly stored" counts the new chunks and that
list, so a short text can cost more than its own bytes (its list of hashes); `put` says so on stderr when it does.
Nothing is compressed and nothing is ever deleted. The store (and a relative --store) is read against the repo's top
folder, never the current folder: the repo this file is installed in (<repo>/.claude/hooks/), else the git top
folder of the current folder; outside both it refuses (exit 2). A file that cannot be read, or a store that is not
one, exits 2 with one line, no traceback.
"""

import argparse
import hashlib
import sqlite3
import subprocess
import sys
from pathlib import Path

EVERY, LEAST, MOST = 4, 2, 64      # a cut after about one line in four, never under 2 lines, always by 64
STORE = ".claude/chunks.sqlite"
SIZE = 8                           # bytes of hash a chunk is kept under


def key(data: bytes) -> bytes:
    return hashlib.blake2b(data, digest_size=SIZE).digest()


def chunks(data: bytes) -> list:
    """The text cut into chunks: a cut after a line the content chose (see the module's first lines)."""
    out, current = [], []
    for line in data.splitlines(keepends=True):
        current.append(line)
        if len(current) >= MOST or (len(current) >= LEAST and int.from_bytes(key(line), "big") % EVERY == 0):
            out.append(b"".join(current))
            current = []
    return out + [b"".join(current)] * bool(current)


def refuse(why: str):
    print(why, file=sys.stderr)
    raise SystemExit(2)


def top(folder: Path):
    try:
        done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError:
        return None
    return Path(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else None


def root() -> Path:
    """The repo the store belongs to: where this file is installed, else git's top folder of the current folder."""
    here = Path(__file__).resolve().parent
    if here.name == "hooks" and here.parent.name == ".claude":
        return top(here) or here.parent.parent
    found = top(Path.cwd())
    if found is None:
        refuse("chunk_store: not installed in a repo and not run inside a git repository; give an absolute --store")
    return found


def open_store(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS chunk (hash BLOB PRIMARY KEY, data BLOB) WITHOUT ROWID")
    db.execute("CREATE TABLE IF NOT EXISTS text (id TEXT PRIMARY KEY, hashes BLOB) WITHOUT ROWID")
    return db


def put(db: sqlite3.Connection, data: bytes) -> tuple:
    """(id, chunks, bytes newly stored: new chunks and the text's own list of hashes) for one text."""
    pieces, fresh = chunks(data), 0
    for piece in pieces:
        fresh += db.execute("INSERT OR IGNORE INTO chunk VALUES (?, ?)", (key(piece), piece)).rowcount * len(piece)
    listed = b"".join(key(piece) for piece in pieces)
    fresh += db.execute("INSERT OR IGNORE INTO text VALUES (?, ?)", (key(listed).hex(), listed)).rowcount * len(listed)
    db.commit()
    return key(listed).hex(), len(pieces), fresh


def get(db: sqlite3.Connection, ident: str) -> bytes:
    row = db.execute("SELECT hashes FROM text WHERE id = ?", (ident,)).fetchone()
    if not row:
        raise KeyError(ident)
    hashes = [row[0][i:i + SIZE] for i in range(0, len(row[0]), SIZE)]
    found = [db.execute("SELECT data FROM chunk WHERE hash = ?", (h,)).fetchone() for h in hashes]
    if None in found:
        raise KeyError(f"{ident} (a chunk of it is missing)")
    return b"".join(row[0] for row in found)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=["put", "get"])
    ap.add_argument("what", nargs="+", help="put: files; get: one id")
    ap.add_argument("--store", type=Path, default=Path(STORE))
    a = ap.parse_args()
    a.store = a.store if a.store.is_absolute() else root() / a.store
    try:
        db = open_store(a.store)
        if a.verb == "get":
            try:
                sys.stdout.buffer.write(get(db, a.what[0]))
            except KeyError:
                refuse(f"chunk_store: no text {a.what[0]} in {a.store}")
            sys.exit(0)
        failed = False
        for name in a.what:
            try:
                data = Path(name).read_bytes()
            except OSError as err:
                print(f"chunk_store: cannot read {name}: {err.strerror or err}", file=sys.stderr)
                failed = True
                continue
            ident, count, fresh = put(db, data)
            print(f"{ident} {count} chunks, {fresh:,} of {len(data):,} bytes newly stored  {name}")
            if data and fresh > len(data):
                print(f"chunk_store: {name} is short: storing it cost more than its bytes (its list of hashes)", file=sys.stderr)
        sys.exit(2 if failed else 0)
    except sqlite3.Error as err:
        refuse(f"chunk_store: the store {a.store} cannot be used: {err}")
