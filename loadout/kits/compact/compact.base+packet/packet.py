"""Stop and SessionStart hook: a state packet written by code, so a session after /clear starts where the last one
stopped without a model writing or reading a handoff. Installed by compact.base+packet as .claude/hooks/packet.py,
beside compact_keep.py, whose facts it reuses. Standard library only.

  --write   (Stop) write the packet into the repo's git folder, never committed: the branch and last commits,
            compact_keep's facts (files not committed, memory notes), the plan's next open item, and the OPEN
            lines of the newest handoff. At most CAP characters (about 600 tokens, ops-lean's handbrief budget).
  (none)    (SessionStart) print the packet when one exists and is under a week old.
  --selftest

Max's STATE_PACKET rule, which this follows: "AUTO-REGENERATED, never hand-append".
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "compact.base"))     # where it is kept in GithubMaster
sys.path.insert(0, str(HERE))                             # where it is installed: beside this file
import compact_keep  # noqa: E402

CAP = 2400
WEEK = 7 * 24 * 3600
PLAN = Path("docs/60-plans/ACTIVE.md")
HANDOFFS = Path("docs/80-sessions/handoffs")


def where() -> Path | None:
    """The packet's file: inside this checkout's own git folder (a worktree has its own)."""
    found = compact_keep.run("git", "rev-parse", "--git-dir")
    return (compact_keep.ROOT / found[0] / "ghm-compact-packet.md") if found else None


def plan_next(root: Path) -> str:
    plan = root / PLAN
    lines = plan.read_text(encoding="utf-8", errors="replace").splitlines() if plan.is_file() else []
    return next((line.strip() for line in lines if line.strip().startswith("- [ ]")), "")


def handoff_open(root: Path) -> list[str]:
    files = sorted((root / HANDOFFS).glob("*.md")) if (root / HANDOFFS).is_dir() else []
    if not files:
        return []
    lines = files[-1].read_text(encoding="utf-8", errors="replace").splitlines()
    return [f"{files[-1].name}: " + line.strip() for line in lines if "OPEN" in line][:5]


def packet() -> str:
    root = compact_keep.ROOT
    out = [f"STATE PACKET, written by code {time.strftime('%Y-%m-%d %H:%M')}, never by a model."]
    branch = compact_keep.run("git", "branch", "--show-current")
    out.append("branch: " + (branch[0] if branch else "(none)"))
    out += ["  " + line for line in compact_keep.run("git", "log", "--oneline", "-3")]
    facts = compact_keep.facts()
    if facts:
        out.append(facts)
    if plan_next(root):
        out.append("plan, next open item: " + plan_next(root))
    out += ["last handoff, " + line for line in handoff_open(root)]
    text = "\n".join(out)
    return text if len(text) <= CAP else text[:CAP - 40] + "\n(cut at the packet's cap: `git status`)"


def write() -> None:
    target = where()
    if target is not None and target.parent.is_dir():
        target.write_text(packet() + "\n", encoding="utf-8")


def show() -> str:
    target = where()
    if target is None or not target.is_file() or time.time() - target.stat().st_mtime > WEEK:
        return ""
    return "The last session's state, as code saw it when it stopped:\n" + target.read_text(encoding="utf-8")


def selftest() -> int:
    import subprocess
    import tempfile
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        compact_keep.ROOT = root = Path(tmp).resolve()
        if show() != "" or packet().count("branch: (none)") != 1:
            problems.append("outside a git repo it must stay silent and not fail")
        subprocess.run(["git", "init", "-q"], cwd=root, capture_output=True)
        (root / PLAN).parent.mkdir(parents=True)
        (root / PLAN).write_text("- [x] done\n- [ ] add the momentum group\n", encoding="utf-8")
        (root / HANDOFFS).mkdir(parents=True)
        (root / HANDOFFS / "2026-11-23.md").write_text("RESULT ok\nOPEN: step 4 not started\n", encoding="utf-8")
        (root / "half.py").write_text("x = 1\n", encoding="utf-8")
        write()
        shown = show()
        for needed in ("half.py", "add the momentum group", "OPEN: step 4 not started", "never by a model"):
            if needed not in shown:
                problems.append(f"the packet lost {needed!r}")
        for number in range(400):
            (root / f"long_name_for_a_file_{number}.txt").write_text("x", encoding="utf-8")
        if len(packet()) > CAP:
            problems.append("the packet went over its cap")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PACKET " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except ValueError:
        event = {}
    if isinstance(event, dict) and event.get("cwd"):
        compact_keep.ROOT = Path(event["cwd"]).resolve()
    if "--write" in sys.argv:
        write()
    else:
        print(show(), end="")
