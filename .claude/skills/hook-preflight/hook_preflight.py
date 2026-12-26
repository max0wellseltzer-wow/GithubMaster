"""hook_preflight - check a Claude Code settings.json's command hooks BEFORE they go live on this machine.

For every command hook it checks, statically:
  * the interpreter (first word of the command) resolves on PATH (shutil.which); `python3` on Windows is flagged
    (absent, or the Microsoft Store stub in WindowsApps), and a missing interpreter on a hook marked
    `onFailure: block` is called out: it would block every matching tool call;
  * script arguments (*.py, *.ps1, *.sh, *.js) exist after $CLAUDE_PROJECT_DIR is expanded;
  * the matcher is a valid regex in the `A|B` form; commas (`Write,Edit`) match no tool on an older Claude Code;
  * matcher words are known tool names (or mcp__...), and not a name the tool has lost; unknown hook event names.
Then (unless --no-run) it RUNS each runnable hook, one process at a time, with synthetic events on stdin:
  * built-in benign events per tool in the matcher (Bash `echo hello`, a Write/Edit/MultiEdit/Read on a temp file),
    which must exit 0;
  * your own events from --cases (benign or violating, with fixture files), each with the exit code you expect.
    Only exit 2 blocks a tool call; exit 1 is a non-blocking error, so a violating case that exits 1 FAILS.

    python hook_preflight.py PATH/.claude/settings.json [--project DIR] [--cases cases.json] [--no-run]
    python hook_preflight.py --selftest

cases.json: [{"hook": "<substring of the hook command>", "name": "...", "expect": 2,
              "files": {"rel/path.py": "fixture text"}, "event": {"tool_name": "Edit", "tool_input": {...}}}]
"{TMP}" anywhere in an event or file path is replaced by the temp folder (forward slashes). Hooks run with cwd = that
temp folder and CLAUDE_PROJECT_DIR = --project (default: the folder holding .claude/). Exit 0 if no FAIL, else 1.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Both lists: code.claude.com/docs/en/hooks and /tools-reference, read 2026-12-25.
KNOWN_EVENTS = {"SessionStart", "Setup", "UserPromptSubmit", "UserPromptExpansion", "PreSkillShellCommand", "PreToolUse",
                "PermissionRequest", "PermissionDenied", "PostToolUse", "PostToolUseFailure", "PostToolBatch", "Notification",
                "MessageDisplay", "SubagentStart", "SubagentStop", "TaskCreated", "TaskCompleted", "Stop", "StopFailure",
                "Interrupt", "TeammateIdle", "InstructionsLoaded", "ConfigChange", "CwdChanged", "DirectoryAdded",
                "FileChanged", "WorktreeCreate", "WorktreeRemove", "PreCompact", "PostCompact", "PreModelSwitch",
                "PostModelSwitch", "Elicitation", "ElicitationResult", "SessionEnd"}
RENAMED = {"Task": "Agent"}        # old tool name: today's (Claude Code 2.1.63); a hook is told today's
KNOWN_TOOLS = {"Bash", "Write", "Edit", "MultiEdit", "Read", "Glob", "Grep", "NotebookEdit", "WebFetch",
               "WebSearch", "Task", "Agent", "TodoWrite", "PowerShell", "Skill", "ExitPlanMode", "Monitor", "SendMessage",
               "ToolSearch", "TaskStop", "AskUserQuestion", "ListAgents"}
SCRIPT_EXT = (".py", ".ps1", ".sh", ".js", ".mjs", ".ts", ".bat", ".cmd")
VAR = re.compile(r"\$\{CLAUDE_PROJECT_DIR\}|\$CLAUDE_PROJECT_DIR\b|%CLAUDE_PROJECT_DIR%")


def benign_event(tool: str, tmp: str, event_name: str) -> dict | None:
    note = f"{tmp}/preflight_note.txt"
    inputs = {
        "Bash": {"command": "echo hello", "description": "preflight"},
        "PowerShell": {"command": "Write-Output hello"},
        "Write": {"file_path": note, "content": "hello again\n"},
        "Edit": {"file_path": note, "old_string": "hello", "new_string": "hi"},
        "MultiEdit": {"file_path": note, "edits": [{"old_string": "hello", "new_string": "hi"}]},
        "Read": {"file_path": note},
        "Glob": {"pattern": "*.txt"},
        "Grep": {"pattern": "hello"},
    }
    if tool not in inputs:
        return None
    return {"session_id": "hook-preflight", "transcript_path": "", "cwd": tmp, "hook_event_name": event_name,
            "tool_name": tool, "tool_input": inputs[tool]}


def _fill(obj, tmp: str):
    if isinstance(obj, str):
        return obj.replace("{TMP}", tmp)
    if isinstance(obj, list):
        return [_fill(x, tmp) for x in obj]
    if isinstance(obj, dict):
        return {k: _fill(v, tmp) for k, v in obj.items()}
    return obj


def check_matcher(m) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (findings, literal tool names the matcher names)."""
    out: list[tuple[str, str]] = []
    if m in (None, "", "*"):
        return out, []
    if not isinstance(m, str):
        return [("FAIL", f"matcher {m!r} is not a string")], []
    if "," in re.sub(r"\{\d*,\d*\}", "", m):
        parts = [x.strip() for x in re.split(r"[,|]", m)]
        out.append(("WARN", f"matcher {m!r} uses commas: today's Claude Code reads them as a list, an older one as a regex that "
                            f"matches no tool; {'|'.join(parts)!r} works on both"))
        m = "|".join(parts)
    try:
        re.compile(m)
    except re.error as exc:
        return [("FAIL", f"matcher {m!r} is not a valid regex ({exc})")], []
    words = [w for w in m.split("|") if re.fullmatch(r"\w+", w)]
    for w in words:
        if w not in KNOWN_TOOLS and not w.startswith("mcp__"):
            out.append(("WARN", f"matcher word {w!r} is not a known tool name (case matters)"))
        if RENAMED.get(w, w) not in words:
            out.append(("WARN", f"matcher word {w!r} is an old name: the tool is {RENAMED[w]!r} now; name both"))
    return out, [w for w in words if w in KNOWN_TOOLS]


def check_command(cmd: str, project: Path, on_failure) -> tuple[list[tuple[str, str]], list[str] | None]:
    """Static checks; returns (findings, argv or None when the hook cannot run)."""
    out: list[tuple[str, str]] = []
    expanded = VAR.sub(project.as_posix(), cmd)
    try:
        argv = shlex.split(expanded, posix=True)
    except ValueError as exc:
        return [("FAIL", f"command does not parse ({exc}): {cmd}")], None
    if not argv:
        return [("FAIL", "empty command")], None
    # A shell compound (`F=...; [ -f "$F" ] && python "$F" || true`): its first word is not an interpreter, so it
    # runs whole through sh and only its scripts are checked (the Stop hook in GithubMaster read as FAIL before).
    if re.match(r"[A-Za-z_]\w*=", argv[0]) or any(op in argv for op in (";", "&&", "||", "|", "[")) or \
            any(a.endswith(";") for a in argv):
        shell = shutil.which("sh") or shutil.which("bash")
        if shell is None:
            return [("WARN", "shell compound command and no sh on PATH; not run: " + cmd)], None
        return [("INFO", "shell compound command: run whole through sh; interpreter check skipped")], [shell, "-c", expanded]
    interp = argv[0]
    where = shutil.which(interp)
    blocks = str(on_failure).lower() == "block"
    if Path(interp).stem.lower() == "python3" and os.name == "nt":
        out.append(("FAIL", "`python3` on Windows is missing or the Microsoft Store stub; use `python`"
                    + (" (with onFailure: block this would block every matching call)" if blocks else "")))
    elif where is None:
        out.append(("FAIL", f"interpreter {interp!r} is not on PATH"
                    + ("; with onFailure: block EVERY matching tool call would be blocked" if blocks else
                       "; the hook would error on every call")))
    elif "WindowsApps" in where:
        out.append(("WARN", f"{interp!r} resolves to the Store alias folder ({where}); it may be a stub"))
    if interp.startswith("./"):
        out.append(("WARN", f"{interp!r}: running ./script directly does not work on Windows; name the interpreter"))
    for a in argv[1:]:
        if a.lower().endswith(SCRIPT_EXT) and not Path(a).is_file():
            out.append(("FAIL", f"script {a!r} does not exist"))
    if "$" in expanded or "%" in expanded:
        out.append(("WARN", "command still holds an unexpanded variable after $CLAUDE_PROJECT_DIR: " + expanded))
    runnable = not any(level == "FAIL" for level, _ in out)
    return out, (argv if runnable else None)


def run_one(argv: list[str], event: dict, tmp: str, project: Path, timeout: float) -> tuple[int | None, str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    try:
        r = subprocess.run(argv, input=json.dumps(event), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=tmp, env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"timed out after {timeout}s"
    except OSError as exc:
        return None, f"could not start: {exc}"
    msg = (r.stderr.strip() or r.stdout.strip()).splitlines()
    return r.returncode, (msg[0][:160] if msg else "")


def boarded(settings: Path, hooks: dict) -> dict:
    """For a workspace's own .claude/settings.json: its events with the hooks its switchboard slots and startpack.txt
    lines run added as groups, so each is preflighted like a hook written in the file (2026-12-18: with the hooks in
    slots, only the `switchboard.py run` lines were checked). {} for any other file, or when hookkit is not found."""
    if settings.name != "settings.json" or settings.resolve().parent.name != ".claude":
        return {}
    kit_home = next((p for p in (Path(__file__).resolve().parents[2] / "hooks", settings.resolve().parent / "hooks")
                     if (p / "hookkit.py").is_file()), None)
    if kit_home is None:
        return {}
    sys.path[:0] = [p for p in [str(kit_home)] if p not in sys.path]
    import hookkit
    out = {event: list(groups) for event, groups in hooks.items()}
    for row in hookkit.hooks_in_force(settings.resolve().parent.parent):
        if row["source"] in ("switchboard.json", "startpack.txt") and not row["runner"]:
            group = {"hooks": [{"type": "command", "command": row["command"]}]}
            out.setdefault(row["event"], []).append({"matcher": row["matcher"], **group} if row["matcher"] else group)
    return out


def preflight(settings: Path, project: Path | None = None, cases: list | None = None,
              run: bool = True) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    try:
        cfg = json.loads(settings.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [("FAIL", f"{settings}: cannot read as JSON ({exc})")]
    project = project or settings.resolve().parent.parent
    hooks = {event: list(groups or []) for event, groups in (cfg.get("hooks") or {}).items()}
    hooks.update(boarded(settings, hooks))
    if not hooks:
        return [("WARN", f"{settings}: no hooks")]
    cases = cases or []
    used_cases: set[int] = set()
    n = 0
    for event_name, groups in hooks.items():
        if event_name not in KNOWN_EVENTS:
            findings.append(("WARN", f"unknown hook event {event_name!r}"))
        for g in groups or []:
            mf, tools = check_matcher(g.get("matcher"))
            for level, msg in mf:
                # only a tool event's matcher names tools: SessionStart's is a source (startup, compact), others a kind
                if "not a known tool name" in msg and event_name not in ("PreToolUse", "PostToolUse", "PermissionRequest"):
                    continue
                findings.append((level, f"{event_name} matcher: {msg}"))
            for h in g.get("hooks") or []:
                if h.get("type") != "command":
                    continue
                n += 1
                cmd = str(h.get("command", ""))
                tag = f"{event_name}[{g.get('matcher', '')}] {cmd}"
                sf, argv = check_command(cmd, project, h.get("onFailure"))
                findings += [(level, f"{tag}: {msg}") for level, msg in sf]
                if not run or argv is None:
                    continue
                timeout = float(h.get("timeout") or 60)
                tmp = tempfile.mkdtemp(prefix="hook_preflight_")
                tmp_p = Path(tmp).as_posix()
                try:
                    (Path(tmp) / "preflight_note.txt").write_bytes(b"hello\n")
                    runs = [(f"benign {t}", benign_event(t, tmp_p, event_name), 0, {}) for t in tools]
                    runs = [r for r in runs if r[1] is not None]
                    for i, c in enumerate(cases):
                        if c.get("hook") and c["hook"] in cmd:
                            used_cases.add(i)
                            ev = {"session_id": "hook-preflight", "transcript_path": "", "cwd": tmp_p,
                                  "hook_event_name": event_name, **_fill(c.get("event") or {}, tmp_p)}
                            runs.append((c.get("name", f"case {i}"), ev, int(c.get("expect", 0)),
                                         c.get("files") or {}))
                    if not any(r[2] == 2 for r in runs):
                        findings.append(("WARN", f"{tag}: no violating case (expect 2) was run; supply one with --cases"))
                    for name, ev, expect, files in runs:
                        for rel, text in files.items():      # each case's fixtures are written just before it runs
                            p = Path(_fill(rel, tmp_p))
                            p = p if p.is_absolute() else Path(tmp) / p
                            p.parent.mkdir(parents=True, exist_ok=True)
                            p.write_bytes(text.encode("utf-8"))
                        rc, msg = run_one(argv, ev, tmp, project, timeout)
                        good = rc == expect
                        why = ""
                        if not good and expect == 2 and rc == 1:
                            why = " (exit 1 is a NON-blocking error: only exit 2 blocks)"
                        findings.append(("PASS" if good else "FAIL",
                                         f"{tag}: {name}: exit {rc}, expected {expect}{why}"
                                         + (f" | {msg}" if msg else "")))
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
    for i, c in enumerate(cases):
        if i not in used_cases and run:
            findings.append(("WARN", f"case {c.get('name', i)!r}: 'hook' {c.get('hook')!r} matched no hook command"))
    findings.append(("INFO", f"{n} command hook(s) in {settings}"))
    return findings


def report(findings) -> int:
    for level, msg in findings:
        print(f"{level} {msg}")
    fails = sum(1 for lv, _ in findings if lv == "FAIL")
    warns = sum(1 for lv, _ in findings if lv == "WARN")
    print(f"HOOK PREFLIGHT: FAIL {fails}, WARN {warns}")
    return 1 if fails else 0


def selftest() -> bool:
    ok: dict[str, bool] = {}
    root = Path(tempfile.mkdtemp(prefix="hook_preflight_selftest_"))
    try:
        (root / ".claude").mkdir()
        (root / "hooks").mkdir()
        (root / "hooks" / "guard.py").write_text(
            "import json, sys\nev = json.load(sys.stdin)\n"
            "cmd = (ev.get('tool_input') or {}).get('command', '')\n"
            "if 'rm -rf' in cmd:\n    print('BLOCKED rm -rf', file=sys.stderr)\n    sys.exit(2)\n"
            "if 'soft' in cmd:\n    sys.exit(1)\n"
            "fp = (ev.get('tool_input') or {}).get('file_path')\n"
            "if ev.get('tool_name') == 'Read' and fp and 'BAD' in open(fp, encoding='utf-8').read():\n"
            "    sys.exit(2)\nsys.exit(0)\n", encoding="utf-8")
        py = Path(sys.executable).as_posix()
        good = f'"{py}" "$CLAUDE_PROJECT_DIR/hooks/guard.py"'
        cfg = {"hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [{"type": "command", "command": good, "timeout": 30}]},
            {"matcher": "Write,Edit,MultiEdit", "hooks": [{"type": "command", "command": good}]},
            {"matcher": "Write|Edit", "hooks": [{"type": "command", "onFailure": "block",
                                                 "command": "no_such_interp_9f3a \"$CLAUDE_PROJECT_DIR/x.py\""}]},
            {"matcher": "Bash", "hooks": [{"type": "command", "command": f'"{py}" "$CLAUDE_PROJECT_DIR/gone.py"'}]},
        ]}}
        s = root / ".claude" / "settings.json"
        s.write_text(json.dumps(cfg), encoding="utf-8")
        cases = [{"hook": "guard.py", "name": "violating rm", "expect": 2,
                  "event": {"tool_name": "Bash", "tool_input": {"command": "rm -rf {TMP}/x"}}},
                 {"hook": "guard.py", "name": "soft fail", "expect": 2,
                  "event": {"tool_name": "Bash", "tool_input": {"command": "soft"}}},
                 {"hook": "guard.py", "name": "missed violation", "expect": 2,
                  "event": {"tool_name": "Bash", "tool_input": {"command": "ls"}}},
                 {"hook": "guard.py", "name": "fixture BAD", "expect": 2, "files": {"f.txt": "BAD"},
                  "event": {"tool_name": "Read", "tool_input": {"file_path": "{TMP}/f.txt"}}},
                 {"hook": "guard.py", "name": "fixture ok", "expect": 0, "files": {"f.txt": "ok"},
                  "event": {"tool_name": "Read", "tool_input": {"file_path": "{TMP}/f.txt"}}}]
        f = preflight(s, cases=cases)
        text = "\n".join(f"{a} {b}" for a, b in f)
        ok["comma matcher is WARN"] = any(a == "WARN" and "uses commas" in b for a, b in f)
        ok["an old tool name is WARN, beside today's it is not"] = (
            any("old name" in b for _, b in check_matcher("Task")[0]) and not check_matcher("Agent|Task")[0])
        ok["missing interpreter with onFailure block is FAIL naming the block"] = any(
            a == "FAIL" and "not on PATH" in b and "EVERY matching tool call" in b for a, b in f)
        ok["missing script is FAIL"] = any(a == "FAIL" and "gone.py" in b and "does not exist" in b for a, b in f)
        ok["benign Bash event exits 0 (PASS)"] = any(a == "PASS" and "benign Bash: exit 0" in b for a, b in f)
        ok["violating case exits 2 (PASS)"] = any(a == "PASS" and "violating rm: exit 2" in b for a, b in f)
        ok["exit 1 on a violating case is FAIL as non-blocking"] = any(
            a == "FAIL" and "soft fail: exit 1" in b and "NON-blocking" in b for a, b in f)
        ok["a violating case that exits 0 is FAIL"] = any(
            a == "FAIL" and "missed violation: exit 0, expected 2" in b for a, b in f)
        ok["$CLAUDE_PROJECT_DIR expanded (guard ran)"] = "BLOCKED rm -rf" in text
        ok["each case gets its own fixture (BAD exits 2, then ok exits 0)"] = (
            any(a == "PASS" and "fixture BAD: exit 2" in b for a, b in f)
            and any(a == "PASS" and "fixture ok: exit 0" in b for a, b in f))
        f2 = preflight(s, cases=cases, run=False)
        ok["--no-run runs nothing"] = not any(a == "PASS" for a, _ in f2)
        found, argv = check_command('F="$CLAUDE_PROJECT_DIR/x.py"; [ -f "$F" ] && python "$F" || true', root, None)
        has_sh = bool(shutil.which("sh") or shutil.which("bash"))   # Windows without Git's sh on PATH: WARN, not run
        ok["shell compound is run through sh, not FAIL"] = (not any(lv == "FAIL" for lv, _ in found)
                                                            and (argv[1:2] == ["-c"] if has_sh else argv is None))
        cfg_ok = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": good}]}]}}
        s.write_text(json.dumps(cfg_ok), encoding="utf-8")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            ok["clean settings exit 0"] = report(preflight(s, cases=cases[:1])) == 0
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    if argv[:1] == ["--selftest"]:
        return 0 if selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("settings")
    ap.add_argument("--project", help="value for $CLAUDE_PROJECT_DIR (default: the folder holding .claude/)")
    ap.add_argument("--cases", help="JSON list of extra events with expected exit codes")
    ap.add_argument("--no-run", action="store_true", help="static checks only")
    a = ap.parse_args(argv)
    cases = json.loads(Path(a.cases).read_text(encoding="utf-8")) if a.cases else []
    return report(preflight(Path(a.settings), Path(a.project) if a.project else None, cases, not a.no_run))


if __name__ == "__main__":
    sys.exit(main())
