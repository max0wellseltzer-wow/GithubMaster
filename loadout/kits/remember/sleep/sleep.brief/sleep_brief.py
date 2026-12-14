"""sleep.brief: a night job that rewrites the handbrief from the night ledger and the last commit, held to 600 tokens.

    python -S -B .claude/hooks/sleep_brief.py      the job sleep.runner runs; writes <git folder>/ghm-night/handbrief.md
    python sleep_brief.py --selftest

Parts, in the order they are cut when the brief is over its allowance (1,470 bytes = 600 tokens at 2.45 bytes a token,
the allowance packet.handbrief uses): the check line and the head (kept always), "Closed, never do again" (the last 5
subjects), "Decided" (the ledger's newest rows, oldest cut first), "Open" (files left uncommitted), and the pre-answered
commands of sleep.preanswer when their commit is HEAD. The check line (`check: N decisions, numbers sum S`) is made by
code from the lines shown, and `check(text)` recomputes it: a changed number or dropped decision no longer matches.
Builds the core only: it writes its own file and does not overwrite packet.state's ghm-packet.md.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAP = 1470
OUT = "ghm-night/handbrief.md"


def tail(decided: list) -> str:
    total = sum(int(n) for d in decided for n in re.findall(r"\d+", d))     # out of the f-string: 3.11 refuses a backslash there
    return f"check: {len(decided)} decisions, numbers sum {total}"


def build(top: Path) -> str:
    head = kit.git(top, "log", "-1", "--format=%h %s").strip() or "no commit"
    closed = kit.git(top, "log", "-5", "--format=%s").splitlines()
    ledger = kit.home(top) / "ghm-night" / "ledger.txt"
    decided = [r.split(" | ", 2)[2] for r in ledger.read_text(encoding="utf-8").splitlines() if r.count(" | ") >= 2] if ledger.is_file() else []
    opened = [x[3:] for x in kit.git(top, "status", "--porcelain").splitlines()]
    pre = kit.load(top, "ghm-night/preanswer.json")
    fresh = pre.get("items", []) if pre.get("commit") == kit.git(top, "rev-parse", "HEAD").strip() else []
    decided, closed, opened, fresh = decided[-6:], closed[:], opened[:8], fresh[:3]
    while True:
        text = "\n".join([f"Last commit: {head}"]
                         + (["Closed, never do again:"] + [f"- {c}" for c in closed] if closed else [])
                         + (["Decided:"] + [f"- {d}" for d in decided] if decided else [])
                         + (["Open: " + ", ".join(opened)] if opened else [])
                         + (["Fresh output:"] + [f"$ {c}\n{o}" for c, o in fresh] if fresh else []) + [tail(decided)])
        if len(text.encode()) <= CAP:
            return text
        for part in (fresh, decided, opened, closed):          # cut order: the output, the oldest decision, files, subjects
            if part:
                part.pop(0 if part is decided else -1)
                break
        else:
            return text.encode()[:CAP].decode("utf-8", "ignore")


def check(text: str) -> bool:
    """The brief's last line still matches the decisions above it."""
    rows = text.split("Decided:\n", 1)[1].split("\nOpen:")[0].split("\nFresh output:")[0].splitlines()[:-1] if "Decided:\n" in text else []
    return text.splitlines()[-1] == tail([r[2:] for r in rows if r.startswith("- ")])


def night(top: Path) -> str:
    text = build(top)
    path = kit.home(top) / OUT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
    return f"{len(text.encode())} bytes"


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    plain = build(top)
    bad += ["decisions invented"] * ("Decided:" in plain or not check(plain))
    ledger = kit.home(top) / "ghm-night" / "ledger.txt"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("".join(f"2026-11-30 abc | decision | pick option {n} and keep it " + "x" * 120 + "\n" for n in range(9)), encoding="utf-8")
    full = build(top)
    bad += ["over 600 tokens"] * (len(full.encode()) > CAP)
    bad += ["newest decision cut"] * ("option 8" not in full)
    bad += ["check line fails"] * (not check(full))
    bad += ["tamper passes"] * check(full.replace("option 8", "option 9"))
    bad += ["no commit line"] * (not full.startswith("Last commit: "))
    night(top)
    bad += ["file not written"] * (not (kit.home(top) / OUT).is_file())
    return kit.report("sleep.brief", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print("sleep.brief:", night(kit.root({"cwd": "."})))
