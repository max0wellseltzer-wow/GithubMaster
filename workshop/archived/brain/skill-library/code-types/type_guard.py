"""type_guard - the Claude Code hooks that make CODE type markers real (Max's OK to change settings, 2026-10-19).

    prompt  (UserPromptSubmit): a marker in Max's prompt (#marvey, #marvey on, #type 12, #off) switches the sticky type
            in ~/.claude/code-types-mode.json; while a type is sticky, every prompt gets one context line naming it.
    edit    (PreToolUse on Edit|Write|MultiEdit|NotebookEdit): while a type is STICKY, its scope is enforced:
              marvey      no edits (read-only survey)
              trapsetter  test files only
              spatch      scratch/sketch paths, or a Write whose content is marked DISPOSABLE
            every other type, or no sticky type: allowed. Session scratch, Temp, memory folders and the code-types
            memory are always writable (reports and lessons). Exit 2 = blocked (the message tells how to leave: #off).
FAIL OPEN: a broken state file or unreadable event never blocks an edit - a guard that bricks editing is worse
than none. Only Edit-family tools are guarded; Bash writes are not (stated, not hidden).

    python type_guard.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from code_types import SCRATCH, STICKY, TESTISH, detect, load  # noqa: E402

ALWAYS = re.compile(r"(?i)([\\/]AppData[\\/]Local[\\/]Temp[\\/]|[\\/]scratchpad[\\/]|[\\/]\.claude[\\/]projects[\\/][^\\/]+[\\/]memory[\\/]"
                    r"|[\\/]\.claude[\\/]code-types-memory[\\/]|code-types-mode\.json$)")


def _state(path: Path = STICKY) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        return {}


def on_prompt(event: dict, data: dict, path: Path = STICKY) -> str | None:
    """Returns the context line to inject (or None). Writes the sticky state when a marker changes it."""
    prompt = event.get("prompt") or ""
    st = _state(path)
    d = detect(prompt, data, st)
    if d["mode"] in ("marker", "off") and d["state"] != st:
        path.write_text(json.dumps(d["state"]), encoding="utf-8")
    if d["mode"] == "off":
        return "CODE TYPE cleared (#off): no type profile is active."
    if d["mode"] in ("marker", "sticky"):
        t = data["by_id"][d["chain"][0]]
        return (f"CODE TYPE {t['name']} is active ({d['why']}): load ~/.claude/skills/{t['id']}/SKILL.md and work in its "
                f"profile - plan {t['plan']}, tempo {t['tempo']}, done when {t['done']}.")
    return None


def on_edit(event: dict, data: dict, path: Path = STICKY) -> tuple[bool, str]:
    """(allowed, message) for one Edit-family tool call under the sticky type."""
    sticky = _state(path).get("sticky")
    if not sticky or sticky not in data["by_id"]:
        return True, ""
    ti = event.get("tool_input") or {}
    target = str(ti.get("file_path") or ti.get("notebook_path") or "")
    p = target.replace("\\", "/")
    if not target or ALWAYS.search(target):
        return True, ""
    name = data["by_id"][sticky]["name"]
    leave = f"(type #off to leave {name}, or switch type with a marker)"
    if sticky == "marvey":
        return False, f"{name} is a read-only survey: no edits to {target} {leave}"
    if sticky == "trapsetter" and not TESTISH.search(p):
        return False, f"{name} edits test files only; {target} is not a test file {leave}"
    if sticky == "spatch" and not SCRATCH.search(p) and "DISPOSABLE" not in str(ti.get("content") or "")[:400]:
        return False, f"{name} writes only to scratch/sketch folders or files marked DISPOSABLE; {target} is neither {leave}"
    return True, ""


def _selftest() -> bool:
    import tempfile
    data, ok = load(), {}
    with tempfile.TemporaryDirectory() as td:
        sp = Path(td) / "mode.json"
        ok["no marker, no sticky: no context, edits allowed"] = (on_prompt({"prompt": "fix the bug"}, data, sp) is None
                                                                and on_edit({"tool_input": {"file_path": "C:/r/a.py"}}, data, sp)[0])
        ctx = on_prompt({"prompt": "#marvey on look around"}, data, sp)
        ok["'#marvey on' makes Marvey sticky and injects its profile line"] = ctx is not None and "Marvey" in ctx and _state(sp)["sticky"] == "marvey"
        ok["Marvey blocks an edit to code"] = not on_edit({"tool_input": {"file_path": "C:/repo/core.py"}}, data, sp)[0]
        ok["Marvey still allows scratchpad and memory writes"] = (
            on_edit({"tool_input": {"file_path": "C:/Users/M/AppData/Local/Temp/claude/x/scratchpad/r.md"}}, data, sp)[0]
            and on_edit({"tool_input": {"file_path": "C:/Users/M/.claude/projects/p/memory/a.md"}}, data, sp)[0])
        ok["sticky line repeats on the next plain prompt"] = "Marvey" in (on_prompt({"prompt": "and the next file?"}, data, sp) or "")
        on_prompt({"prompt": "#trapsetter on"}, data, sp)
        ok["Trapsetter: tests/ allowed, src/ blocked"] = (on_edit({"tool_input": {"file_path": "C:/r/tests/test_a.py"}}, data, sp)[0]
                                                         and not on_edit({"tool_input": {"file_path": "C:/r/src/a.py"}}, data, sp)[0])
        on_prompt({"prompt": "#spatch on"}, data, sp)
        ok["Spatch: sketches/ or DISPOSABLE content allowed, core/ blocked"] = (
            on_edit({"tool_input": {"file_path": "C:/r/sketches/a.py"}}, data, sp)[0]
            and on_edit({"tool_input": {"file_path": "C:/r/a.py", "content": "# DISPOSABLE sketch\n"}}, data, sp)[0]
            and not on_edit({"tool_input": {"file_path": "C:/r/core/a.py", "content": "x"}}, data, sp)[0])
        on_prompt({"prompt": "#rootmend on"}, data, sp)
        ok["a type with no scope rule (Rootmend) never blocks"] = on_edit({"tool_input": {"file_path": "C:/r/core/a.py"}}, data, sp)[0]
        on_prompt({"prompt": "#off"}, data, sp)
        ok["#off clears the sticky type"] = "sticky" not in _state(sp)
        sp.write_text("{broken", encoding="utf-8")
        ok["a broken state file fails OPEN"] = on_edit({"tool_input": {"file_path": "C:/r/a.py"}}, data, sp)[0]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")   # -sig: PowerShell pipes add a BOM
        data = load()
    except Exception:                                   # fail open: never block on our own breakage
        return 0
    if argv[:1] == ["prompt"]:
        ctx = on_prompt(event, data)
        if ctx:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}}))
        return 0
    if argv[:1] == ["edit"]:
        allowed, msg = on_edit(event, data)
        if not allowed:
            print(msg, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
