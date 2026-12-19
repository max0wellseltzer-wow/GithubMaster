"""cache.startfile: Warn once a file a session before an edit rewrites a file loaded at start.

    PreToolUse hook (Edit, Write, MultiEdit, Bash):  python -S -B .claude/hooks/cache_startfile.py --hook
    python cache_startfile.py --selftest

Why: card 013 (bred from the cache-prefix finding S2 and the shell-writes finding F1). A file read at start
(CLAUDE.md, .claude/rules/, the script of a SessionStart hook) is part of the cached prefix: editing it makes the
next request write the whole conversation again, uncached. The hook says so once a file a session, with the
price from `.claude/state/price.json` (budget.meter's file) when it exists. It warns and never refuses. A Bash
command is taken for a write when it names the file and holds `>`, tee, sed -i, mv, cp, rm, truncate or perl -i.
Builds the core only: start files are CLAUDE.md, CLAUDE.local.md, .claude/rules/**.md and the .claude/hooks/
scripts a SessionStart hook in force names (hookkit.hooks_in_force: settings, switchboard slots, the start list); a file only a skill or a command pulls in is not known.
Carries the marker rule (a file holding `<!-- volatile below -->`: edits below it are not warned, only edits above it) from cache.fence (folded 2026-12-18).
Cost every session: 0 at start; one hook run a write (a settings read), no tokens unless it speaks.
Measured: not measured.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = "<!-- volatile below -->"
WRITES = re.compile(r">|\btee\b|\bsed\s+-\S*i|\bmv\b|\bcp\b|\brm\b|\btruncate\b|\bperl\s+-\S*i")


def start_files(top: Path) -> list[str]:
    found = [n for n in ("CLAUDE.md", "CLAUDE.local.md") if (top / n).is_file()]
    found += [p.relative_to(top).as_posix() for p in sorted((top / ".claude" / "rules").glob("**/*.md"))]
    # every start hook in force, not settings.json's alone: where a switchboard or the start list runs the hooks the
    # settings name one runner, and only switchboard.py was known as a start file here (2026-12-18)
    text = "\n".join(row["command"] for row in kit.hooks_in_force(top, "SessionStart"))
    found += [f".claude/hooks/{n}" for n in dict.fromkeys(re.findall(r"\.claude/hooks/([\w.-]+)", text))]
    return found


def hit(ev: dict, top: Path) -> list[str]:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    files = start_files(top)
    if ev.get("tool_name") == "Bash":
        cmd = kit.command(ev)
        return [f for f in files if f in cmd and WRITES.search(cmd)]
    path = str(ask.get("file_path") or "")
    if not path:
        return []
    full = (Path(ev.get("cwd") or top) / path).resolve()
    return [f for f in files if (top / f).resolve() == full]


def below_marker(ev: dict, top: Path, name: str) -> bool:
    """True when the file holds the marker line and this Edit sits below it, or this Write keeps the text above it."""
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    try:
        text = (top / name).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return False
    cut = text.find(MARK)
    if cut < 0 or ev.get("tool_name") not in ("Edit", "Write"):
        return False
    if ev["tool_name"] == "Edit":
        old = str(ask.get("old_string") or "")
        hit = text.find(old) if old else -1
        return hit >= cut + len(MARK)
    new = str(ask.get("content") or "")
    return new.find(MARK) >= 0 and new[:new.find(MARK)] == text[:cut]


def price(top: Path) -> str:
    try:
        got = json.loads((top / ".claude" / "state" / "price.json").read_text(encoding="utf-8"))
        return f"; the next request then writes {got['context_tokens']:,} tokens cold, ${got['next_turn_usd_cold']:.2f}"
    except (OSError, ValueError, KeyError, TypeError):
        return "; the price is not known here (no .claude/state/price.json)"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse":
        return None
    top = kit.root(ev)
    names = hit(ev, top)
    seen = kit.load(top, "cache-startfile.json")
    sid = str(ev.get("session_id") or "")
    done = seen.get("files", []) if seen.get("session") == sid else []
    new = [n for n in names if n not in done and not below_marker(ev, top, n)]
    if not new:
        return None
    kit.save(top, "cache-startfile.json", {"session": sid, "files": done + new})
    return kit.context("PreToolUse", f"[cache.startfile] {', '.join(new)} is loaded at start: editing it rewrites the "
                       f"cached prefix{price(top)}. Said once this session; not refused.")


def selftest() -> int:
    top = kit.sandbox()
    (top / "CLAUDE.md").write_text("rules\n", encoding="utf-8")
    (top / ".claude" / "state").mkdir(parents=True)
    (top / ".claude" / "state" / "price.json").write_text('{"context_tokens": 50000, "next_turn_usd_cold": 0.31}', encoding="utf-8")
    ev = lambda tool, sid="s1", **ask: {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid,
                                       "tool_name": tool, "tool_input": ask}
    bad = ["spoke on an ordinary file"] * (reply(ev("Edit", file_path="src/a.py")) is not None)
    said = reply(ev("Edit", file_path=str(top / "CLAUDE.md")))
    text = (said or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"no warning with its price: {text!r}"] * ("CLAUDE.md" not in text or "$0.31" not in text)
    bad += ["spoke twice in a session"] * (reply(ev("Write", file_path="CLAUDE.md")) is not None)
    bad += ["missed a shell write"] * (reply(ev("Bash", "s2", command="echo x >> CLAUDE.md")) is None)
    bad += ["took a shell read for a write"] * (reply(ev("Bash", "s3", command="cat CLAUDE.md")) is not None)
    bad += ["spoke on a Stop event"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    bad += ["spoke on a write with no file"] * (reply(ev("Edit")) is not None)
    (top / ".claude" / "state" / "price.json").unlink()
    bad += ["did not say the price is unknown"] * ("price is not known" not in str(reply(ev("Edit", "s9", file_path="CLAUDE.md"))))
    bad += ["spoke on a Stop event naming a start file"] * (reply({"hook_event_name": "Stop", "cwd": str(top), "session_id": "s7", "tool_name": "Edit",
                                                                   "tool_input": {"file_path": "CLAUDE.md"}}) is not None)
    # marker rule folded in from cache.fence (2026-12-18): text below `<!-- volatile below -->` may be edited without a warning
    (top / ".claude" / "rules").mkdir(parents=True, exist_ok=True)
    fenced = top / ".claude" / "rules" / "f.md"
    fenced.write_text(f"stable one\nstable two\n{MARK}\ntail line\n", encoding="utf-8")
    bad += ["warned on an edit below the marker"] * (reply(ev("Edit", "f1", file_path=str(fenced), old_string="tail line")) is not None)
    bad += ["no warning on an edit above the marker"] * (reply(ev("Edit", "f2", file_path=str(fenced), old_string="stable two")) is None)
    bad += ["warned on a write that keeps the top"] * (reply(ev("Write", "f3", file_path=str(fenced), content=f"stable one\nstable two\n{MARK}\nnew\n")) is not None)
    bad += ["no warning on a write that changes the top"] * (reply(ev("Write", "f4", file_path=str(fenced), content=f"CHANGED\n{MARK}\nv\n")) is None)
    run = lambda line: {"hooks": [{"type": "command", "command": line}]}  # noqa: E731
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [
        run("python .claude/hooks/switchboard.py run SessionStart"), run("python .claude/hooks/cache_startpack.py --hook")]}}), encoding="utf-8")
    (top / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
        {"event": "SessionStart", "command": "python .claude/hooks/slot.py"},
        {"event": "SessionStart", "command": "python .claude/hooks/off.py", "mode": "off"}]}), encoding="utf-8")
    (top / ".claude" / "startpack.txt").write_text("first python .claude/hooks/listed.py --start\n", encoding="utf-8")
    known = start_files(top)
    bad += [f"a start hook a slot or the start list runs is not a start file: {known}"] * (
        not {".claude/hooks/slot.py", ".claude/hooks/listed.py"} <= set(known) or ".claude/hooks/off.py" in known)
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "cache_startfile.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "cache_startfile.py").is_file())
    return kit.report("CACHE STARTFILE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
