"""cache.depth: how much of the cached prefix survives an edit: first differing byte and the share kept.

    python cache_depth.py A B            two saved start dumps: prints "first difference at byte N, kept X%"
    python cache_depth.py                scratch/cache/start.prev against scratch/cache/start.last
    SessionStart hook:  python -S -B .claude/hooks/cache_depth.py --hook     silent; saves the dumps
    python cache_depth.py --selftest

Card 142, bred from cache.freeze (same or not) x sequence-prefix-trap (predict before you look). The prompt cache is a
strict prefix, so the byte offset of the first difference is how much is read from cache and the rest is written again.
At each start the hook rotates scratch/cache/start.last to start.prev and writes the start sources (cache.blame's list,
imported from it) joined in order, each under a `--- <path>` line. It prints nothing: 0 tokens at start, one run per start.
Core only: the dump is the repo's start files, not byte-for-byte what a session loads (the card's 0-bytes-off floor is
not proven), and cache.blame does not call this script; both run at start. Measured: not measured.
Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.blame")]
import cache_blame  # noqa: E402
import hookkit as kit  # noqa: E402


def depth(a: bytes, b: bytes) -> tuple[int, float]:
    """(offset of the first differing byte, share of the old dump kept); equal bytes keep 100 %."""
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return n, 100.0 if a == b else 100.0 * n / max(1, len(a))


def dump(top: Path) -> bytes:
    return b"".join(b"--- " + rel.encode() + b"\n" + (Path(top) / rel).read_bytes() for rel in cache_blame.sources(top))


def reply(ev: dict) -> None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    out = kit.root(ev) / cache_blame.OUT
    out.mkdir(parents=True, exist_ok=True)
    if (out / "start.last").is_file():
        (out / "start.last").replace(out / "start.prev")
    (out / "start.last").write_bytes(dump(kit.root(ev)))
    return None


def main(argv: list[str]) -> int:
    top = Path.cwd()
    a, b = (Path(argv[0]), Path(argv[1])) if len(argv) == 2 else (top / cache_blame.OUT / "start.prev", top / cache_blame.OUT / "start.last")
    try:
        n, share = depth(a.read_bytes(), b.read_bytes())
    except OSError as err:
        print(f"cannot read dumps: {err}")
        return 2
    print(f"first difference at byte {n}, kept {share:.1f}%")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    (top / "CLAUDE.md").write_text("0123456789\n")
    bad = ["spoke"] * (reply(ev) is not None or reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    reply(ev)
    out = top / cache_blame.OUT
    bad += ["same start not 100%"] * (depth((out / "start.prev").read_bytes(), (out / "start.last").read_bytes())[1] != 100.0)
    (top / "CLAUDE.md").write_text("01234X6789\n")
    reply(ev)
    n, share = depth((out / "start.prev").read_bytes(), (out / "start.last").read_bytes())
    bad += ["wrong offset"] * (n != len(b"--- CLAUDE.md\n") + 5)
    bad += ["wrong share"] * (not 50 < share < 90)
    bad += ["append not kept"] * (depth(b"abc", b"abcdef") != (3, 100.0))
    return kit.report("cache.depth", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif sys.argv[1:2] == ["--hook"]:
        kit.run(reply)
    else:
        sys.exit(main(sys.argv[1:]))
