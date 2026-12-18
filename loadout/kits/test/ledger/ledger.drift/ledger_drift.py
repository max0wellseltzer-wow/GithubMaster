"""Counts ledger rows whose file has changed since the row was written; names the first 3 ids.

    SessionStart (startup) hook:  python -S -B .claude/hooks/ledger_drift.py --hook
    python ledger_drift.py --selftest

Card 109, bred from `ledger.asof` x `drift-anchor-math-session` (symbiogenesis). Reads config/ledger.jsonl (JSON
lines with id, path, sha: the sha1 of the file when the row was written), hashes each path under the checkout,
and says "[drift] N ledger rows rest on changed files: id1, id2, id3". Silent when the ledger is missing, no row
has path and sha, or nothing is stale. A row whose file is gone counts as stale.
Cost every session: 0 at start when nothing is stale, about 200 bytes when rows are stale; one run a session.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LEDGER = Path("config") / "ledger.jsonl"


def sha(path: Path) -> str:
    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def stale(top: Path) -> list:
    try:
        lines = (top / LEDGER).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            row = json.loads(line)
            rel, want, ident = row["path"], row["sha"], row.get("id", "?")
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        target = (top / str(rel)).resolve()
        if top.resolve() not in target.parents:
            continue                                   # a path outside the checkout is not judged
        out += [str(ident)] * (sha(target) != want)
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    old = stale(kit.root(ev))
    if not old:
        return None
    return kit.context("SessionStart", f"[drift] {len(old)} ledger rows rest on changed files: {', '.join(old[:3])}")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke with no ledger"] * (reply(ev("SessionStart")) is not None)
    for name in ("a.txt", "b.txt", "c.txt", "d.txt"):
        (top / name).write_text(name, encoding="utf-8")
    (top / "config").mkdir()
    rows = [{"id": f"r{i}", "path": n, "sha": sha(top / n)} for i, n in enumerate(("a.txt", "b.txt", "c.txt", "d.txt"))]
    (top / LEDGER).write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    bad += ["spoke with nothing changed"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke on another event"] * (reply(ev("UserPromptSubmit", prompt="x")) is not None)
    for name in ("b.txt", "c.txt", "d.txt"):
        (top / name).write_text("changed " + name, encoding="utf-8")
    (top / "a.txt").unlink()
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["did not count 4 stale rows with 3 ids"] * ("4 ledger rows" not in text or "r0, r1, r2" not in text or "r3" in text)
    return kit.report("LEDGER DRIFT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
