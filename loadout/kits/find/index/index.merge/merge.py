"""index.merge: joins the small index shard files of a folder into one, so the file count stays low.

    python .claude/hooks/merge.py <dir>      joins files under 4 KB; prints "files before N after M" when it joined any
    python -B merge.py --selftest

Card 200, bred from index.chunk x index.chunks (meiosis: one merge pass joins small shard files).
Why: an index of many small shard files costs one open per shard and fills the folder listing; joining them keeps the
bytes and loses the file count. Every small file (under 4096 bytes, not merged.bin or merged.json) is appended to
merged.bin in name order; merged.json maps each name to [offset, length], so read_key() returns the same bytes for
each key as before, and the original files are removed. A second pass finds nothing to join. Silent when there is
nothing to join. Cost every session: disk only; no read at start, nothing runs unless it is called by hand.
Measured: not measured (the floor, every key returning its bytes, is checked by selftest on a sample of 20).
Standard library only.
"""

import json
import sys
from pathlib import Path

LIMIT = 4096
TABLE, BLOB = "merged.json", "merged.bin"


def small(folder: Path) -> list:
    return [p for p in sorted(folder.iterdir())
            if p.is_file() and p.name not in (TABLE, BLOB) and p.stat().st_size < LIMIT]


def merge_small(folder: Path) -> tuple:
    """(files before, files after) for the folder; joins its small files into merged.bin."""
    table_path = folder / TABLE
    table = json.loads(table_path.read_text(encoding="utf-8")) if table_path.is_file() else {}
    before = len([p for p in folder.iterdir() if p.is_file()])
    joining = small(folder)
    if not joining:
        return before, before
    offset = (folder / BLOB).stat().st_size if (folder / BLOB).is_file() else 0
    with (folder / BLOB).open("ab") as blob:
        for part in joining:
            data = part.read_bytes()
            blob.write(data)
            table[part.name] = [offset, len(data)]
            offset += len(data)
    table_path.write_text(json.dumps(table, indent=1), encoding="utf-8")
    for part in joining:
        part.unlink()
    return before, len([p for p in folder.iterdir() if p.is_file()])


def read_key(folder: Path, key: str) -> bytes:
    """The bytes of one key: its own file if it is still loose, else its slice of merged.bin."""
    loose = folder / key
    if loose.is_file():
        return loose.read_bytes()
    start, length = json.loads((folder / TABLE).read_text(encoding="utf-8"))[key]
    with (folder / BLOB).open("rb") as blob:
        blob.seek(start)
        return blob.read(length)


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        expect = {}
        for i in range(20):
            expect[f"shard{i:02d}.txt"] = f"shard {i} ".encode() * (i + 1)
            (folder / f"shard{i:02d}.txt").write_bytes(expect[f"shard{i:02d}.txt"])
        (folder / "large.bin").write_bytes(b"L" * (LIMIT + 1))
        before, after = merge_small(folder)
        bad += [f"files {before} -> {after}: not under half"] * (after * 2 >= before)
        bad += ["the large file was joined"] * (not (folder / "large.bin").is_file())
        for key, data in expect.items():
            if read_key(folder, key) != data:
                bad.append(f"{key} returned other bytes")
        again = merge_small(folder)
        bad += [f"a second pass changed the count: {again}"] * (again[0] != again[1] or again[0] != after)
        silent = Path(tempfile.mkdtemp())
        (silent / "big.bin").write_bytes(b"B" * (LIMIT + 1))
        bad += ["a folder with nothing small changed"] * (merge_small(silent) != (1, 1))
    for item in bad:
        print("  " + item)
    print("index.merge FAILED" if bad else "index.merge OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    before, after = merge_small(Path(sys.argv[1]))
    if before != after:
        print(f"files before {before} after {after}")
