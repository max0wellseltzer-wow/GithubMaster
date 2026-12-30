"""minerGHM.py: the incident miner (idea #64). It scans real transcripts for the marks of a mistake and prints each one
as a candidate row of workshop/bench/incidents.txt, so that `benchGHM.py --incidents` can replay it.

    python -B workshop/bench/minerGHM.py [<repo> | <transcript.jsonl> ...] [--days 30] [--write]
    python -B workshop/bench/minerGHM.py --selftest

The four marks, per session, in order:
- correction: a prompt the owner typed that usageGHM.REPLY_KINDS reads as a correction ("no", "undo", "I said"...)
- admission: the session says it was wrong ("you're right", "I was wrong", "my mistake")
- undo: a Bash call that throws work away (git revert, git checkout --, git restore, git reset --hard)
- rerun: the same Bash command run a third time after its earlier runs failed
Each mark becomes `asked | project | Bash | <the last Bash command before it> | <date>, mined: <mark> in <session>`.
`asked` is a proposal: the person reading the row decides what the guard should do (refused, asked, allowed). A mark
with no Bash command before it is listed and given no row. Reads only, unless --write: then each new row (its typed
text not already in incidents.txt) is appended. Cost every session: 0 (on demand). Measured: not measured.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
INCIDENTS = HERE / "incidents.txt"
ADMIT = re.compile(r"\byou'?re (absolutely )?right\b|\bi was wrong\b|\bmy (mistake|bad)\b|\bi made an error\b", re.I)
UNDO = re.compile(r"\bgit (revert|checkout --|restore\b|reset --hard)")
RERUN = 3


def correction_pattern():
    sys.path.insert(0, str(GM / "loadout"))
    try:
        import usageGHM
        return re.compile(dict(usageGHM.REPLY_KINDS)["correction"])
    except (ImportError, KeyError):
        return re.compile(r"^(no|nope|wrong|undo|revert)\b|\bi said\b|\bnot what i\b")


def marks(path: Path, correct=None) -> list:
    """[(mark, last Bash command or '', date, detail)] in session order."""
    correct = correct or correction_pattern()
    out, last, tries, pending = [], "", {}, {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        day = str(d.get("timestamp", ""))[:10]
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        content = msg.get("content")
        if d.get("type") == "user" and isinstance(content, str):
            if correct.search(content[:400].lower()):
                out.append(("correction", last, day, content[:80]))
            continue
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text" and d.get("type") == "assistant" and ADMIT.search(part.get("text", "")):
                out.append(("admission", last, day, ADMIT.search(part["text"]).group(0)))
            elif part.get("type") == "tool_use" and part.get("name") == "Bash":
                cmd = str((part.get("input") or {}).get("command", "")).strip()
                pending[part.get("id")] = cmd
                if UNDO.search(cmd):
                    out.append(("undo", last or cmd, day, cmd[:80]))
                last = cmd
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in pending:
                cmd = pending.pop(part["tool_use_id"])
                fails = tries.setdefault(cmd, [])
                fails.append(bool(part.get("is_error")))
                if len(fails) == RERUN and all(fails[:-1]):
                    out.append(("rerun", cmd, day, f"{len(fails) - 1} failed runs before"))
    return out


def rows(found: list, session: str) -> list:
    return [f"asked | project | Bash | {cmd.splitlines()[0][:160]} | {day}, mined: {mark} in {session}"
            for mark, cmd, day, _ in found if cmd and "|" not in cmd.splitlines()[0]]


def transcripts(args: list, days: float) -> list:
    cut = time.time() - days * 86400
    files = [Path(a) for a in args if a.endswith(".jsonl")]
    for a in (x for x in args if not x.endswith(".jsonl")):
        sys.path.insert(0, str(GM / "loadout"))
        import usageGHM
        files += [f for d in usageGHM.project_dirs(Path(a).resolve()) for f in sorted(d.glob("*.jsonl"))]
    return [f for f in files if f.is_file() and f.stat().st_mtime >= cut]


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    days = float(argv[argv.index("--days") + 1]) if "--days" in argv[:-1] else 30.0
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--days")] or ["."]
    have = INCIDENTS.read_text(encoding="utf-8") if INCIDENTS.is_file() else ""
    new, n = [], 0
    for f in transcripts(args, days):
        found = marks(f)
        n += 1
        for mark, cmd, day, detail in found:
            print(f"{f.stem[:8]} {day} {mark:<10} {detail!r}" + ("" if cmd else "  (no Bash command before it: no row)"))
        new += [r for r in rows(found, f.stem[:8]) if f"| {r.split(' | ')[3]} |" not in have and r not in new]
    print("\n".join(new))
    print(f"MINED {len(new)} candidate rows from {n} transcripts ({days:g} days)" + (", appended" if "--write" in argv and new else
                                                                                     ", not written (--write appends)"))
    if "--write" in argv and new:
        with open(INCIDENTS, "a", encoding="utf-8") as fh:
            fh.write("".join(r + "\n" for r in new))
    return 0


def selftest() -> int:
    def use(i, cmd, err=False, text=None):
        a = {"type": "assistant", "timestamp": "2026-05-01T00:00:00Z", "message": {"content": [
            {"type": "tool_use", "id": f"u{i}", "name": "Bash", "input": {"command": cmd}}] + ([{"type": "text", "text": text}] if text else [])}}
        r = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"u{i}", "content": "x", "is_error": err}]}}
        return [json.dumps(a), json.dumps(r)]
    lines = (use(1, "rm -rf build") + [json.dumps({"type": "user", "timestamp": "2026-05-01T00:01:00Z", "message": {"content": "no, undo that"}})]
             + use(2, "git checkout -- src/a.py", text="You're right, my mistake.")
             + use(3, "pytest -x", True) + use(4, "pytest -x", True) + use(5, "pytest -x", False)
             + use(6, "ls") + [json.dumps({"type": "user", "message": {"content": "please run the tests"}})])
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "abcdef12-x.jsonl"
        f.write_text("\n".join(lines) + "\n", encoding="utf-8")
        found = marks(f, re.compile(r"^(no|undo)\b"))
    kinds = [(m, c) for m, c, _, _ in found]
    assert kinds == [("correction", "rm -rf build"), ("undo", "rm -rf build"), ("admission", "git checkout -- src/a.py"),
                     ("rerun", "pytest -x")], kinds     # a plain prompt and a clean ls are no marks
    got = rows(found, "abcdef12")
    assert got[0] == "asked | project | Bash | rm -rf build | 2026-05-01, mined: correction in abcdef12", got
    assert rows([("correction", "", "d", "x")], "s") == [], "a mark with no command gives no row"
    assert rows([("undo", "a | b", "d", "x")], "s") == [], "a command holding the column bar would break the row"
    print("minerGHM selftest OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
