"""Which custom skills the sessions used: Skill tool calls and Reads of a SKILL.md, counted once per session.

    python skill-library/skill-usage-audit/skill_use.py --since 2026-10-30 [--until 2026-11-14] [--top 25]
    python skill-library/skill-usage-audit/skill_use.py --selftest

Subagent transcripts are skipped: a subagent's reads follow its brief, not a choice of skill.
"""
import argparse
import json
import re
import sys
import tempfile
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
SKILL_MD = re.compile(r"(?:skills|skill-library)[/\\]+([\w.-]+)[/\\]+SKILL\.md", re.I)


def count(root: Path, since: str, until: str) -> tuple[int, Counter]:
    """(sessions with a tool call in since..until, {skill: sessions that used it}); dates are YYYY-MM-DD."""
    floor = datetime.fromisoformat(since).replace(tzinfo=timezone.utc).timestamp()
    stop = (date.fromisoformat(until) + timedelta(days=1)).isoformat()
    per_skill, sessions = Counter(), set()
    for f in root.rglob("*.jsonl"):
        if "subagents" in f.parts or f.stat().st_mtime < floor:
            continue
        used = set()
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"tool_use"' not in line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if not since <= row.get("timestamp", "") < stop:
                    continue
                sessions.add(f.stem)
                for c in (row.get("message") or {}).get("content") or []:
                    if not isinstance(c, dict) or c.get("type") != "tool_use":
                        continue
                    inp = c.get("input") or {}
                    if c.get("name") == "Skill":
                        used.add(str(inp.get("skill", "")).split(":")[-1])
                    elif c.get("name") == "Read":
                        m = SKILL_MD.search(str(inp.get("file_path", "")))
                        if m:
                            used.add(m.group(1))
        per_skill.update(used)
    return len(sessions), per_skill


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "p" / "s1.jsonl"
        p.parent.mkdir()
        call = lambda ts, name, inp: json.dumps({"timestamp": ts, "message": {"content": [
            {"type": "tool_use", "name": name, "input": inp}]}})
        p.write_text("\n".join([
            call("2026-11-01T01:00:00Z", "Skill", {"skill": "plugin:handoff"}),
            call("2026-11-01T02:00:00Z", "Read", {"file_path": "C:/Autotrade/skill-library/land-a-change/SKILL.md"}),
            call("2026-11-01T03:00:00Z", "Read", {"file_path": "C:/Autotrade/skill-library/land-a-change/SKILL.md"}),
            call("2026-10-01T01:00:00Z", "Skill", {"skill": "old-one"}),   # before the window
        ]) + "\n", encoding="utf-8")
        n, used = count(Path(tmp), "2026-10-30", "2026-11-14")
        ok = n == 1 and used == Counter({"handoff": 1, "land-a-change": 1})
    print("selftest PASSED" if ok else f"selftest FAILED: {n} {used}")
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since")
    ap.add_argument("--until", default=datetime.now(timezone.utc).date().isoformat())
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--root", type=Path, default=PROJECTS)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    since = a.since or (date.fromisoformat(a.until) - timedelta(days=15)).isoformat()
    n, used = count(a.root, since, a.until)
    print(f"SKILL USE {since} .. {a.until}: {n} sessions with tool calls")
    for s, k in used.most_common(a.top):
        print(f"{k:5} {100 * k / max(n, 1):5.1f}%  {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
