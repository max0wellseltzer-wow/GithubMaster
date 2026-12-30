"""lift.antigram: a Bash command that matches a past incident's rare-trigram signature gets its one-line lesson.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/lift_antigram.py --hook
    python lift_antigram.py --selftest

.claude/antigram.tsv holds one incident a line: `command<TAB>lesson`. The signature of an incident is the set of
three-character pieces (trigrams) of its lowercased, space-collapsed command that no OTHER incident's command has (all
of them when fewer than 4 are left). A command matches when 80% of a signature is in it; the lesson is then given as context
and nothing else is, once a session for each incident: no match, no tokens. A signature that has not fired in GHM_ANTIGRAM_N sessions (50 unset) after it was
first seen is dropped (kept in antigram-state.json in the git folder; the tsv is not edited). Silent on any other tool.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TSV, SHARE = Path(".claude") / "antigram.tsv", 0.8


def grams(text: str) -> set[str]:
    flat = re.sub(r"\s+", " ", text.lower().strip())
    return {flat[i:i + 3] for i in range(len(flat) - 2)}


def signatures(rows: list[tuple[str, str]]) -> list[tuple[str, set[str], str]]:
    every = [grams(cmd) for cmd, _ in rows]
    out = []
    for i, (cmd, lesson) in enumerate(rows):
        rare = every[i].difference(*[g for j, g in enumerate(every) if j != i]) if len(rows) > 1 else every[i]
        out.append((cmd, rare if len(rare) >= 4 else every[i], lesson))
    return out


def incidents(top: Path) -> list[tuple[str, str]]:
    try:
        lines = (top / TSV).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [(a.strip(), b.strip()) for a, _, b in (x.partition("\t") for x in lines if x.strip() and not x.startswith("#")) if a.strip() and b.strip()]


def reply(ev: dict, env: dict | None = None) -> dict | None:
    env, top = os.environ if env is None else env, kit.root(ev)
    cmd = kit.command(ev)
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Bash" or not cmd:
        return None
    sigs = signatures(incidents(top))
    if not sigs:
        return None
    try:
        keep = int(env.get("GHM_ANTIGRAM_N") or 50)
    except ValueError:
        keep = 50
    state, sid = kit.load(top, "antigram-state.json"), str(ev.get("session_id", ""))
    seen = state.setdefault("seen", [])
    if sid not in seen:
        seen.append(sid)
    told = state["told"] = (state.get("told") or {}) if sid in (state.get("told") or {}) else {sid: []}   # this session's lessons
    born, fired, mine = state.setdefault("born", {}), state.setdefault("fired", {}), grams(cmd)
    out = None
    for key, sig, lesson in sigs:
        born.setdefault(key, len(seen))
        if len(seen) - born[key] >= keep and not fired.get(key):
            continue                                   # dropped: never fired in N sessions
        if out is None and key not in told[sid] and len(sig & mine) >= SHARE * len(sig):
            told[sid].append(key)
            fired[key], out = fired.get(key, 0) + 1, kit.context("PreToolUse", f"antigram: {lesson}")
    kit.save(top, "antigram-state.json", state)
    return out


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir()
    (top / TSV).write_text("# incidents\ngit push --force origin main\tA force push lost a day's commits (2026-11-02).\n"
                           "rm -rf build/ dist/ ../\tA stray ../ deleted the parent folder.\n", encoding="utf-8")
    ev = lambda cmd, sid="s", tool="Bash": {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(top),
                                           "session_id": sid, "tool_input": {"command": cmd}}
    got = reply(ev("git push --force origin main"))
    bad = ["the incident's own command did not match"] * (not got or "lost a day's commits" not in str(got))
    bad += ["the same lesson twice in a session"] * (reply(ev("git push --force origin main")) is not None)
    bad += ["an ordinary command matched"] * any(reply(ev(c)) is not None for c in (
        "git status", "ls -la", "python -m pytest tests/", "git push origin feature", "rm -rf build/"))
    bad += ["spoke on a non-Bash tool"] * (reply(ev("git push --force origin main", tool="Write")) is not None)
    bad += ["no tsv: spoke"] * (reply({**ev("git push"), "cwd": str(kit.sandbox())}) is not None)
    quiet = {"GHM_ANTIGRAM_N": "2"}
    for sid in ("s2", "s3", "s4"):
        reply(ev("ls", sid), quiet)
    bad += ["a signature that never fired in N sessions was kept"] * (reply(ev("rm -rf build/ dist/ ../", "s5"), quiet) is not None)
    bad += ["a signature that fired was dropped"] * (reply(ev("git push --force origin main", "s5"), quiet) is None)
    return kit.report("lift.antigram", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
