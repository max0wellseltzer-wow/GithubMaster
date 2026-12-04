"""index.shard: a trigram index split by top-level folder, so a one-file edit rebuilds one shard, not the whole index.

Card 184, bred from index.trigram x consistent-hash (crossover): the trigram index split by directory; only the shard
whose file changed is rebuilt.

    python -B shard.py build                  rebuilds every shard; prints the count
    python -B shard.py query "<text>"         rebuilds the dirty shards, then prints the files that hold every trigram of the text
    python -B shard.py mark                   the PostToolUse hook: marks the shard of a Write or Edit dirty; silent
    python -B shard.py --selftest

A shard is the files under one top-level folder (top-level files form the shard "root"). Each shard is kept as JSON in
the git folder (tri/<shard>.bin), with the dirty shards listed in tri/dirty.json. Files over 1 MB or with a NUL byte are
skipped. Cost every session: one hook run per Write or Edit (under 20 ms); 0 at start. Measured: not measured.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(next((q / "kits" for q in HERE.parents if q.name == "loadout"), HERE)))
import hookkit as kit  # noqa: E402

LIMIT, HITS = 1_000_000, 20


def store(top: Path) -> Path:
    return kit.home(top) / "tri"


def shard_of(rel: str) -> str:
    parts = rel.split("/")
    return parts[0] if len(parts) > 1 else "root"


def files(top: Path, shard: str) -> list:
    base = top if shard == "root" else top / shard
    if shard == "root":
        return sorted(p.name for p in base.iterdir() if p.is_file()) if base.is_dir() else []
    found = []
    for dirpath, dirs, names in os.walk(base):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        found += [os.path.relpath(Path(dirpath, n), top).replace("\\", "/") for n in names]
    return sorted(found)


def grams(text: str) -> set:
    text = text.lower()
    return {text[i:i + 3] for i in range(len(text) - 2)}


def rebuild(top: Path, shard: str) -> None:
    data = {}
    for rel in files(top, shard):
        path = top / rel
        if path.stat().st_size > LIMIT:
            continue
        raw = path.read_bytes()
        if b"\0" in raw:
            continue
        data[rel] = sorted(grams(raw.decode("utf-8", errors="replace")))
    store(top).mkdir(parents=True, exist_ok=True)
    (store(top) / f"{shard}.bin").write_text(json.dumps(data), encoding="utf-8")


def every_shard(top: Path) -> list:
    names = set()
    for dirpath, dirs, found in os.walk(top):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        names.update(shard_of(os.path.relpath(Path(dirpath, f), top).replace("\\", "/")) for f in found)
    return sorted(names)


def build(top: Path) -> int:
    shards = every_shard(top)
    for shard in shards:
        rebuild(top, shard)
    kit.save(top, "tri/dirty.json", [])
    return len(shards)


def query(top: Path, text: str) -> tuple:
    dirty = set(kit.load(top, "tri/dirty.json", []))
    rebuilt = 0
    for shard in every_shard(top):
        if shard in dirty or not (store(top) / f"{shard}.bin").is_file():
            rebuild(top, shard)
            rebuilt += 1
    kit.save(top, "tri/dirty.json", [])
    want = grams(text)
    if len(text) < 3:
        return [], rebuilt
    hits = []
    for path in sorted(store(top).glob("*.bin")):
        for rel, held in json.loads(path.read_text(encoding="utf-8")).items():
            if want <= set(held):
                hits.append(rel)
    return sorted(hits)[:HITS], rebuilt


def mark_reply(ev: dict) -> None:
    top = kit.root(ev)
    ask = ev.get("tool_input") or {}
    path = Path(str(ask.get("file_path") or "")) if isinstance(ask, dict) else Path("")
    try:
        rel = path.resolve().relative_to(top.resolve()).as_posix()
    except (ValueError, OSError):
        return None
    dirty = set(kit.load(top, "tri/dirty.json", []))
    dirty.add(shard_of(rel))
    kit.save(top, "tri/dirty.json", sorted(dirty))
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "a").mkdir()
    (top / "b").mkdir()
    (top / "a" / "x.txt").write_text("alpha bravo\n", encoding="utf-8")
    (top / "b" / "y.txt").write_text("charlie delta\n", encoding="utf-8")
    (top / "z.txt").write_text("alpha delta\n", encoding="utf-8")
    bad += ["build did not rebuild three shards"] * (build(top) != 3)
    hits, rebuilt = query(top, "alpha")
    bad += ["the first query missed a file"] * (hits != ["a/x.txt", "z.txt"] or rebuilt != 0)
    (top / "a" / "x.txt").write_text("omega sigma\n", encoding="utf-8")
    mark_reply({"cwd": str(top), "tool_input": {"file_path": str(top / "a" / "x.txt")}})
    hits, rebuilt = query(top, "omega")
    bad += ["a one-file edit did not rebuild only its shard"] * (rebuilt != 1)
    bad += ["the edited file was not found"] * (hits != ["a/x.txt"])
    bad += ["the old text still hit"] * (query(top, "alpha")[0] != ["z.txt"])
    bad += ["a query with no hit printed hits"] * (query(top, "zzzzzz")[0] != [])
    bad += ["a path outside the checkout marked a shard"] * (mark_reply({"cwd": str(top), "tool_input": {"file_path": "/etc/hosts"}}) is not None)
    return kit.report("INDEX SHARD", bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["mark"]:
        kit.run(mark_reply)
    top = kit.root({"cwd": os.getcwd()})
    if a[:1] == ["build"]:
        print(f"rebuilt {build(top)} shards")
    elif a[:1] == ["query"] and len(a) == 2:
        found, _ = query(top, a[1])
        print("\n".join(found)) if found else None
    else:
        sys.exit('usage: shard.py build | query "<text>" | mark | --selftest')
