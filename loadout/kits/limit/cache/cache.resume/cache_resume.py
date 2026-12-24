"""cache.resume: Says once when a resumed or cleared session starts with a different start set from the first start.

    SessionStart hook:  python -S -B .claude/hooks/cache_resume.py --hook
        startup: records the start set's hashes once (when none are kept); resume or clear: one line naming the files
        that differ from the record; silent when equal, and silent when nothing was recorded
    python cache_resume.py --selftest

The start set: CLAUDE.md and CLAUDE.local.md at the repo's root, .claude/settings.json, .mcp.json and .claude/rules/*.md.
Each file's sha-256 is kept in the git folder through hookkit (never tracked), as the first start's record. A file added or
removed since is named too. Compact starts are left alone (cache.resetlog tells of those).
Why: card 156 (bred from `cache.handoff` x `cache.freeze`, symbiogenesis): handoff carries state; freeze compares starts; this
child checks that a resumed or cleared session loads the same prefix as the first start. Card kill test: dies if every
resume differs for a cause no edit can change (then there is nothing to fix). Not measured yet.
Cost every session: 0 at start unless different; one hook run a start. Stdlib only. Measured: not measured.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "cache-resume.json"


def resume_set(top: Path) -> list:
    found = [top / "CLAUDE.md", top / "CLAUDE.local.md", top / ".claude" / "settings.json", top / ".mcp.json"]
    rules = top / ".claude" / "rules"
    found += sorted(rules.glob("*.md")) if rules.is_dir() else []
    return [path for path in found if path.is_file()]


def digests(top: Path) -> dict:
    return {str(path.relative_to(top)): hashlib.sha256(path.read_bytes()).hexdigest() for path in resume_set(top)}


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    now, first = digests(top), kit.load(top, STATE, {})
    if ev.get("source") == "startup":
        if not first:
            kit.save(top, STATE, now)
        return None
    if ev.get("source") not in ("resume", "clear") or not first or now == first:
        return None
    differs = sorted(name for name in set(now) | set(first) if now.get(name) != first.get(name))
    return kit.context("SessionStart", f"cache.resume: the start set differs from the first start in {', '.join(differs)}")


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    (top / "CLAUDE.md").write_text("one\n", encoding="utf-8")
    start = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}
    resume = {**start, "source": "resume"}
    bad += ["a startup said something"] * (reply(start) is not None)
    bad += ["a resume with the same start set said something"] * (reply(resume) is not None)
    (top / "CLAUDE.md").write_text("two\n", encoding="utf-8")
    got = reply(resume)
    text = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad += [f"a changed CLAUDE.md said {text!r}"] * ("CLAUDE.md" not in text)
    bad += ["a clear was not compared too"] * (reply({**start, "source": "clear"}) is None)
    bad += ["a compact start was compared"] * (reply({**start, "source": "compact"}) is not None)
    fresh = kit.sandbox()
    bad += ["a resume with nothing recorded said something"] * (reply({**resume, "cwd": str(fresh)}) is not None)
    return kit.report("cache.resume", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
