"""sleepers.py: which hook is silent because a tool was renamed, while its own tests still pass? (a piece asleep)

A hook is woken by a name: the event, the tool. When Claude Code renames a tool, a hook that knows only the old name is never
woken again, and its selftest, which says the old name too, stays green. Every piece is installed by itself in a throwaway
repo; what it asks to be woken by, the settings file it brings, and the tool names in its own code are held against today's names:

    asleep       it knows a tool only by a name the tool has lost, or an event that does not exist: it can never speak
    sometimes    all it listens for is Glob and Grep, which some sessions do not have (they search through Bash)

    python -B sleepers.py                the sleepers, one line each (about 15 seconds)
    python -B sleepers.py --json         [[piece, state, why]]
    python -B sleepers.py --selftest

The names are hook-preflight's lists (.claude/skills/hook-preflight), read from the documentation on the day written there: when a
tool is renamed next, its old name goes into RENAMED there. Not seen: a piece that waits for a file nobody writes, or a field
that is no longer sent; a piece that cannot be installed alone. Writes only in temp folders.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from antibodies import ROOT, install
from gage import pieces

sys.path.append(str(ROOT / ".claude" / "skills" / "hook-preflight"))
from hook_preflight import KNOWN_EVENTS, RENAMED  # noqa: E402

NOT_ALWAYS = {"Glob", "Grep"}


def judge(wired: list[tuple[str, str]], code: str, keys: tuple = ()) -> list[tuple[str, str]]:
    """[(state, why)] from [(event, matcher)] the text of the scripts a piece runs, and the keys of its settings file."""
    out = [("asleep", f"no event is called {event}") for event, _ in wired if event not in KNOWN_EVENTS]
    for old, new in RENAMED.items():
        for event, matcher in wired:
            words = re.split(r"\W+", matcher)
            if old in words and new not in words:
                out.append(("asleep", f"{event} waits for {old}, which is {new} now"))
        if re.search(rf"""tool_name[^\n]*["']{old}["']""", code) and not re.search(rf"""["']{new}["']""", code):
            out.append(("asleep", f"its code knows {old} only, which is {new} now"))
        if old in keys and new not in keys:
            out.append(("asleep", f"its settings file has a line for {old}, which is {new} now"))
    on_tools = [set(re.split(r"\W+", matcher)) for event, matcher in wired if matcher and "ToolUse" in event]
    if on_tools and all(words <= NOT_ALWAYS for words in on_tools):
        out.append(("sometimes", "listens only for " + " and ".join(sorted(set().union(*on_tools)))))
    return out


def look(piece: Path) -> list[list[str]] | None:
    """The rows of one piece, or None when it has no hooks or cannot be installed alone."""
    with tempfile.TemporaryDirectory(prefix="sleepers", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, capture_output=True)
        (repo / "README.md").write_text("# probe\n", encoding="utf-8")
        where = repo / ".claude" / "settings.json"
        if install(piece, repo).returncode or not where.is_file():
            return None
        hooks = json.loads(where.read_text(encoding="utf-8")).get("hooks") or {}
        own = [json.loads(p.read_text(encoding="utf-8")) for p in where.parent.glob("*.json") if p != where]
    code = "\n".join(p.read_text(encoding="utf-8", errors="replace").split("\ndef selftest")[0]
                     for p in sorted(piece.glob("*.py")) if p.name != "install.py")
    wired = [(event, str(group.get("matcher") or "")) for event, groups in hooks.items() for group in groups]
    return [[piece.name, state, why] for state, why in judge(wired, code, tuple(k for d in own if isinstance(d, dict) for k in d))] if wired else None


def selftest() -> int:
    assert judge([("PreToolUse", "Task")], "")[0][0] == "asleep" and not judge([("PreToolUse", "Agent|Task")], "")
    assert judge([("PreToolUse", "")], 'if ev.get("tool_name") != "Task":')[0][0] == "asleep"
    assert not judge([("PreToolUse", "")], 'if ev.get("tool_name") not in ("Agent", "Task"):')
    assert judge([], "", ("Bash", "Task"))[0][0] == "asleep" and not judge([], "", ("Agent", "Task"))
    assert judge([("BeforeLunch", "")], "")[0][0] == "asleep" and not judge([("SessionStart", "startup")], "")
    assert judge([("PostToolUse", "Glob|Grep"), ("SessionStart", "")], "")[0][0] == "sometimes"
    assert not judge([("PostToolUse", "Glob|Grep|Bash")], "")
    assert look(ROOT / "loadout/kits/find/route/route.dupspawn") == []
    print("SLEEPERS OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if argv not in ([], ["--json"]):
        print(__doc__)
        return 2
    with ThreadPoolExecutor(4) as pool:
        got = [r for r in pool.map(look, pieces([])) if r is not None]
    rows = [r for rs in got for r in rs]
    if argv:
        print(json.dumps(rows))
        return 0
    for name, state, why in rows:
        print(f"{state:10} {name:22} {why}")
    print(f"{len(got)} pieces with hooks; {len({r[0] for r in rows if r[1] == 'asleep'})} asleep, "
          f"{len({r[0] for r in rows if r[1] == 'sometimes'})} asleep in some sessions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
