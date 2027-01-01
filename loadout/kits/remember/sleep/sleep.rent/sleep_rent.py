"""sleep.rent: a night job that lists installed pieces with no fresh receipt and proposes them for removal; it removes nothing.

    python -S -B .claude/hooks/sleep_rent.py [days]    the job sleep.runner runs; writes <git folder>/ghm-night/rent.txt
    python sleep_rent.py --selftest

Installed pieces = the hook scripts in force (settings, switchboard slots, the start list; by file stem, the runners excluded). A receipt = a row
of the test ledger (config/ledger.md, ledger.record's L2 log: `date|kind|task|model|arm|value|usd|transcript|row`) whose
arm names the piece (the stem and the arm match once dots, dashes and underscores are dropped). A piece is proposed when
its newest receipt is older than `days` (default 30, or GHM_RENT_DAYS), when it has none, or when that receipt's sheet
label (the task up to its first `:`) is not the newest sheet label of the ledger. The list is for Max to read, on
weeklyGHM's page: this script uninstalls nothing. Silent (no file, and an older list goes) when nothing is proposed.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LEDGER = Path("config") / "ledger.md"
NAME = re.compile(r"[\w.-]+\.py")
squash = lambda s: re.sub(r"[._-]", "", s.lower())  # noqa: E731


RUNNERS = ("hookkit.py", "switchboard.py", "cache_startpack.py")   # they run pieces; no receipt is theirs to have


def installed(top: Path) -> list:
    """The hook scripts in force, by file stem (kit.hooks_in_force: settings, switchboard slots that are not off,
    the start list). settings.json alone names only the runners where a switchboard runs the hooks, and no piece
    behind it was asked for a receipt (2026-12-18)."""
    text = "\n".join(row["command"] for row in kit.hooks_in_force(top) if not row["runner"])
    return sorted({n[:-3] for n in NAME.findall(text) if n not in RUNNERS})


def rows(top: Path) -> list:
    """[(date, sheet label, arm)] of the ledger's L2 rows, oldest first."""
    try:
        lines = (top / LEDGER).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = [p for p in (l.split("|") for l in lines) if len(p) >= 9 and re.match(r"\d{4}-\d\d-\d\d", p[0])]
    return sorted((p[0], p[2].split(":")[0], p[4]) for p in out)


def propose(top: Path, days: int, today: datetime.date | None = None) -> list:
    log, today = rows(top), today or datetime.date.today()
    pieces = installed(top)
    if not log or not pieces:
        return []
    sheet, out = log[-1][1], []
    for piece in pieces:
        mine = [r for r in log if squash(piece) in squash(r[2]) or (squash(r[2]) and squash(r[2]) in squash(piece))]
        if not mine:
            out.append(f"{piece}: no receipt")
            continue
        age = (today - datetime.date.fromisoformat(mine[-1][0][:10])).days
        if age > days:
            out.append(f"{piece}: newest receipt {age} days old")
        elif mine[-1][1] != sheet:
            out.append(f"{piece}: newest receipt is on sheet label {mine[-1][1]!r}, not {sheet!r}")
    return out


def night(top: Path, days: int) -> int:
    found, path = propose(top, days), kit.home(top) / "ghm-night" / "rent.txt"
    if not found:
        path.unlink(missing_ok=True)        # a list that no longer holds would stay on the owner's page
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Proposed for removal (nothing was removed; Max decides):\n" + "\n".join(found) + "\n", encoding="utf-8")
    return len(found)


def selftest() -> int:
    top = kit.sandbox()
    bad = ["proposed with no ledger"] * (night(top, 30) != 0)
    (top / ".claude").mkdir()
    cmd = lambda n: {"hooks": [{"command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{n}.py" --hook'}]}
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [cmd("fresh_piece"), cmd("old_piece"), cmd("none_piece"),
                                                                                  cmd("moved_piece"), cmd("hookkit")]}}), encoding="utf-8")
    (top / "config").mkdir()
    row = lambda d, task, arm: f"{d}|run|{task}|opus|{arm}|RIGHT|0.1|t|x\n"
    today = datetime.date.today()
    ago = lambda n: (today - datetime.timedelta(days=n)).isoformat() + "T10:00:00"
    (top / LEDGER).write_text("# ledger\n" + row(ago(60), "sheetA 1:q1", "old.piece") + row(ago(2), "sheetB 1:q1", "fresh.piece")
                              + row(ago(3), "sheetA 1:q2", "moved-piece") + row(ago(1), "sheetB 1:q2", "fresh.piece"), encoding="utf-8")
    got = propose(top, 30)
    want = ["moved_piece: newest receipt is on sheet label 'sheetA 1', not 'sheetB 1'", "none_piece: no receipt", "old_piece: newest receipt 60 days old"]
    bad += [f"proposals wrong: {got}"] * (sorted(got) != sorted(want))
    run = lambda line: {"hooks": [{"command": line}]}  # noqa: E731
    held = (top / ".claude" / "settings.json").read_text(encoding="utf-8")
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
        "Stop": [run("python .claude/hooks/switchboard.py run Stop")], "SessionStart": [run("python .claude/hooks/cache_startpack.py --hook")]}}), encoding="utf-8")
    (top / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
        {"event": "Stop", **cmd("slot_piece")["hooks"][0]}, {"event": "Stop", "mode": "off", **cmd("off_piece")["hooks"][0]}]}), encoding="utf-8")
    (top / ".claude" / "startpack.txt").write_text("first " + cmd("list_piece")["hooks"][0]["command"] + "\n", encoding="utf-8")
    bad += [f"pieces a switchboard slot or the start list runs are not the installed ones: {installed(top)}"] * (
        installed(top) != ["list_piece", "slot_piece"])
    (top / ".claude" / "switchboard.json").unlink()
    (top / ".claude" / "startpack.txt").unlink()
    (top / ".claude" / "settings.json").write_text(held, encoding="utf-8")
    before = sorted(p.name for p in (top / ".claude").rglob("*"))
    bad += ["night count wrong"] * (night(top, 30) != 3)
    bad += ["something removed or edited"] * (sorted(p.name for p in (top / ".claude").rglob("*")) != before)
    listed = kit.home(top) / "ghm-night" / "rent.txt"
    bad += ["no list was written"] * (not listed.is_file())
    (top / LEDGER).unlink()
    bad += ["a list that no longer holds was kept"] * (night(top, 30) != 0 or listed.exists())
    bad += ["hookkit proposed"] * any(g.startswith("hookkit") for g in got)
    return kit.report("sleep.rent", bad)


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    n = night(kit.root({"cwd": os.getcwd()}), int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GHM_RENT_DAYS", "30")))
    print(f"sleep.rent: {n} proposed")
