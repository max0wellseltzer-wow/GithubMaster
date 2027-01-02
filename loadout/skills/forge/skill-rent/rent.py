"""rent.py - does each listed skill earn its place? Uses per skill from Claude Code's own transcripts.

    python rent.py [<repo>] [--days 30] [--all-projects]
    python rent.py --selftest

A use is a Skill tool call naming the skill, or a typed /<name> command. Transcripts are read from
~/.claude/projects/<repo folder made safe>/*.jsonl (and every project with --all-projects), with their
subagents/ files. Each listed skill (cost.py's list, so the two agree) gets: uses in the window, last use,
and its listing bytes. A skill with no use in the window pays rent and earns nothing. Reads only, judges
nothing: what to hide is the owner's call (skill-rent-shelve). Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skill-cost"))
import cost  # noqa: E402  (what is listed, and its listing bytes)

TYPED = re.compile(r"<command-name>/?([a-z0-9:-]+)</command-name>")


def transcripts(repo: Path, every: bool) -> list[Path]:
    projects = cost.HOME / "projects"
    if every:
        folders = [p for p in projects.iterdir() if p.is_dir()] if projects.is_dir() else []
    else:
        safe = re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
        folders = [p for p in projects.glob(safe + "*") if p.is_dir()      # the repo and its worktrees, not a neighbour with a longer name
                   and (p.name == safe or p.name.startswith(safe + "--claude-worktrees-"))] if projects.is_dir() else []
    return [f for folder in folders for f in folder.rglob("*.jsonl")]


def uses(files: list[Path], since: float) -> dict[str, list[float]]:
    seen: dict[str, list[float]] = {}
    for f in files:
        if f.stat().st_mtime < since:
            continue
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            when = f.stat().st_mtime
            content = (event.get("message") or {}).get("content")
            names = []
            if isinstance(content, list):
                names += [(c.get("input") or {}).get("skill", "") for c in content
                          if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Skill"]
                names += [m for c in content if isinstance(c, dict) and c.get("type") == "text"
                          for m in TYPED.findall(c.get("text", ""))]
            elif isinstance(content, str):
                names += TYPED.findall(content)
            for name in filter(None, names):
                seen.setdefault(name.split(":")[-1], []).append(when)
    return seen


def report(repo: Path, days: int, every: bool) -> list[str]:
    since = time.time() - days * 86400
    read = [f for f in transcripts(repo, every) if f.stat().st_mtime >= since]
    used = uses(read, since)
    rows = [cost.measure(p) for p in cost.listed(repo)]
    if not read:      # nothing to count from: a skill is not idle because no record of it is here
        return [f"RENT: {len(rows)} listed; no transcript of {'any project' if every else 'this repo'} from the last "
                f"{days} days under {cost.HOME / 'projects'}, so use is unknown and nothing is called idle"]
    idle = [r for r in rows if r["name"] not in used]
    lines = [f"RENT: from {len(read)} transcript{'s' * (len(read) > 1)}: {len(rows)} listed, {len(rows) - len(idle)} used in {days} days, {len(idle)} idle "
             f"(idle listing ~{sum(r['listing'] for r in idle) // 4:,} tokens per request)"]
    for r in sorted(rows, key=lambda r: (-len(used.get(r["name"], [])), r["name"])):
        hits = used.get(r["name"], [])
        last = time.strftime("%Y-%m-%d", time.localtime(max(hits))) if hits else "never"
        lines.append(f"  {r['name']:<34} uses {len(hits):>4}  last {last:<10}  listing {r['listing']:>5} B")
    return lines


def selftest() -> int:
    import tempfile
    folder = Path(tempfile.mkdtemp())
    log = folder / "s.jsonl"
    log.write_text("\n".join(json.dumps(e) for e in [
        {"message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "tdd"}}]}},
        {"message": {"content": "<command-name>/plugin:grill-me</command-name>"}},
        {"message": {"content": [{"type": "text", "text": "no use here"}]}},
    ]), encoding="utf-8")
    seen = uses([log], 0)
    bad = [f"expected tdd and grill-me once each, got {seen}"] * (sorted(seen) != ["grill-me", "tdd"])
    global transcripts
    real, transcripts = transcripts, lambda repo, every: []
    told = report(folder, 30, False)
    transcripts = lambda repo, every: [log]
    seen_all = report(folder, 30, False)
    transcripts = real
    bad += [f"no transcript read, yet skills are called idle: {told[0]}"] * ("unknown" not in told[0] or "idle (" in told[0])
    bad += [f"the count of transcripts read is not said: {seen_all[0]}"] * ("1 transcript" not in seen_all[0])
    print("\n".join(bad) or "selftest: ok")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return selftest()
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 30
    repo = Path(argv[0]) if argv and not argv[0].startswith("--") else Path.cwd()
    print("\n".join(report(repo, days, "--all-projects" in argv)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
