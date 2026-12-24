"""loom bus: one append-only events file that GHM hooks, Deck triggers and graphify can all read, so pieces react to
each other instead of each polling its own output.

    python loom_bus.py emit <kind> [key=value ...]      one event (kind: tool_failed, test_red, handoff, clinic_finding...)
    python loom_bus.py tail [N] [--kind K]              the last N events (default 10), one JSON line each
    python loom_bus.py since <seq> [--kind K]           every event after sequence number <seq> (a reader keeps its last)
    python loom_bus.py --selftest

From Python:  import loom_bus; loom_bus.emit(repo, "test_red", test="tests/test_x.py")

File: <repo>/.claude/state/events.jsonl (LOOM_BUS overrides). One JSON object a line: seq (1, 2, ... never reused),
t (unix time), kind, and the fields given. Writers take an exclusive lock on <file>.lock (fcntl, or msvcrt on
Windows; a writer that cannot lock in LOCK_WAIT seconds still writes: an event is never dropped for a lock). At
ROTATE_BYTES the file is moved to events.1.jsonl (one old file kept) and seq goes on from the last one, so `since`
works across a rotation. Reads never lock. Standard library only; no model; a bad line is skipped, never fatal.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROTATE_BYTES = 512_000
LOCK_WAIT = 2.0
KINDS = ("tool_failed", "test_red", "test_green", "handoff", "clinic_finding", "chain_run", "graph_built", "note")


def path_for(repo: Path | str | None = None) -> Path:
    if os.environ.get("LOOM_BUS"):
        return Path(os.environ["LOOM_BUS"])
    return Path(repo or Path.cwd()) / ".claude" / "state" / "events.jsonl"


class _Lock:
    def __init__(self, path: Path):
        self.path, self.handle = Path(str(path) + ".lock"), None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, "a+")
        end = time.time() + LOCK_WAIT
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError:
                if time.time() > end:
                    return self            # never drop an event for a lock
                time.sleep(0.02)

    def __exit__(self, *_):
        try:
            self.handle.close()            # closing releases flock / msvcrt locks
        except OSError:
            pass


def _rows(path: Path) -> list:
    try:
        lines = path.read_text(encoding="utf-8").split("\n")          # not splitlines: U+2028 in an event is no new line
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("seq"), int):
            out.append(row)
    return out


def _all(path: Path) -> list:
    return _rows(path.with_name(path.stem + ".1" + path.suffix)) + _rows(path)


def emit(repo, kind: str, **fields) -> dict:
    """Append one event; returns it (with its seq)."""
    path = path_for(repo)
    with _Lock(path):
        last = _all(path)
        seq = (last[-1]["seq"] if last else 0) + 1
        row = {"seq": seq, "t": round(time.time(), 3), "kind": str(kind), **{k: v for k, v in fields.items() if k not in ("seq", "t", "kind")}}
        if path.is_file() and path.stat().st_size >= ROTATE_BYTES:
            os.replace(path, path.with_name(path.stem + ".1" + path.suffix))
        with path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def since(repo, seq: int = 0, kind: str = "") -> list:
    return [row for row in _all(path_for(repo)) if row["seq"] > seq and (not kind or row["kind"] == kind)]


def tail(repo, n: int = 10, kind: str = "") -> list:
    return since(repo, 0, kind)[-n:] if n > 0 else []


def main(argv: list) -> int:
    kind = ""
    if "--kind" in argv:
        i = argv.index("--kind")
        kind, argv = (argv[i + 1] if i + 1 < len(argv) else ""), argv[:i] + argv[i + 2:]
    if not argv or argv[0] not in ("emit", "tail", "since"):
        print(__doc__.split("\n\n")[1])
        return 2
    if argv[0] == "emit":
        if len(argv) < 2:
            print("REFUSED: emit <kind> [key=value ...]")
            return 2
        fields = dict(part.split("=", 1) for part in argv[2:] if "=" in part)
        print(json.dumps(emit(None, argv[1], **fields)))
        return 0
    try:
        number = int(argv[1]) if len(argv) > 1 else (10 if argv[0] == "tail" else 0)
    except ValueError:
        print(f"REFUSED: {argv[1]!r} is not a number")
        return 2
    rows = tail(None, number, kind) if argv[0] == "tail" else since(None, number, kind)
    print("\n".join(json.dumps(row, ensure_ascii=False) for row in rows))
    return 0


def selftest() -> int:
    import tempfile
    import threading
    bad, repo = [], Path(tempfile.mkdtemp())
    os.environ.pop("LOOM_BUS", None)
    bad += ["an empty bus is not empty"] * (tail(repo) != [] or since(repo) != [])
    first = emit(repo, "test_red", test="a")
    bad += ["first seq is not 1"] * (first["seq"] != 1)
    emit(repo, "handoff", note="x")
    bad += ["since 1 is not the second event"] * ([r["kind"] for r in since(repo, 1)] != ["handoff"])
    bad += ["--kind filter fails"] * ([r["kind"] for r in tail(repo, 5, "test_red")] != ["test_red"])
    threads = [threading.Thread(target=emit, args=(repo, "note"), kwargs={"i": i}) for i in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    seqs = [r["seq"] for r in since(repo)]
    bad += [f"concurrent writers lost or reused a seq: {seqs}"] * (seqs != list(range(1, 23)))
    path = path_for(repo)
    with path.open("a", encoding="utf-8") as out:
        out.write("not json\n")
    bad += ["a bad line broke reading"] * (len(since(repo)) != 22)
    global ROTATE_BYTES
    old, ROTATE_BYTES = ROTATE_BYTES, 10
    try:
        emit(repo, "chain_run")
    finally:
        ROTATE_BYTES = old
    rotated = path.with_name("events.1.jsonl")
    bad += ["no rotation"] * (not rotated.is_file())
    bad += ["seq broke across a rotation"] * ([r["seq"] for r in since(repo, 21)] != [22, 23])
    for item in bad:
        print("  " + item)
    print("LOOM BUS FAILED" if bad else "LOOM BUS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
