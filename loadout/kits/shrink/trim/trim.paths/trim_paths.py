"""A glossary of one entry: every path under the session's working folder is shown relative to it, not whole.

    PostToolUse hook for Bash, PowerShell, Glob and Grep:  python -S -B .claude/hooks/trim_paths.py
    python trim_paths.py --selftest

The commonest string in a session's tool outputs is the working folder's own absolute path: Glob and Grep give every
file with it, `find`, `grep -rn` and tracebacks print it on every line. In a worktree it runs to fifty characters,
a dozen tokens a line, paid for on every later turn. A glossary says a long name once and a short one after; here the
long name is the working folder, which the session already knows (it is the cwd Claude Code gives every hook), and
the short one is the path relative to it. In the output of a shell command, a Glob or a Grep, each `<cwd>/` is taken
out (`<cwd>` alone becomes `.`), with one line on top that names the folder, when that saves at least MIN bytes. A
path is never changed but by that prefix, and the prefix is matched with either slash, so Windows paths are cut too.
A Read, an Edit and a Write still need the whole path: the line on top says to put the folder back in front.
` # all` at a command's end passes whole. nearest: rtk.base (shorter command output, by the command); delta: this
cuts one string, the folder, from every tool that prints paths. Cost every session: no tokens unless it acts, then
fewer. Standard library only; no state.
"""
from __future__ import annotations

import json
import re
import sys

MIN = 300                                                  # bytes the cut must save


def shorten(text: str, cwd: str) -> str:
    base = cwd.rstrip("/\\")
    if len(base) < 4:
        return text
    pattern = r"[\\/]".join(re.escape(part) for part in re.split(r"[\\/]", base))
    text = re.sub(pattern + r"[\\/]", "", text)
    return re.sub(pattern + r"(?![\w.\\/-])", ".", text)


def reply(told: dict) -> dict | None:
    tool, out, cwd = told.get("tool_name"), told.get("tool_response"), str(told.get("cwd") or "")
    command = str((told.get("tool_input") or {}).get("command") or "")
    if (told.get("hook_event_name") != "PostToolUse" or not cwd or not isinstance(out, dict) or out.get("isImage")
            or tool not in ("Bash", "PowerShell", "Glob", "Grep") or command.rstrip().endswith("# all")):
        return None
    fields = {key: out[key] for key in ("stdout", "stderr", "content") if isinstance(out.get(key), str)}
    if isinstance(out.get("filenames"), list):
        fields["filenames"] = [str(name) for name in out["filenames"]]
    if not fields:
        return None
    short = {key: [shorten(v, cwd) for v in value] if isinstance(value, list) else shorten(value, cwd)
             for key, value in fields.items()}
    saved = len(json.dumps(fields)) - len(json.dumps(short))
    if saved < MIN:
        return None
    head = (f"[trim.paths: paths under {cwd} are shown relative to it ({saved:,} bytes saved). For Read, Edit or Write, "
            f"put {cwd.rstrip('/')}/ back in front.]")
    first = "stdout" if "stdout" in short else "content" if "content" in short else None
    if first:
        short[first] = head + "\n" + short[first]
    else:
        short["filenames"] = [head, *short["filenames"]]
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, **short}}}


def selftest() -> int:
    bad, cwd = [], "/home/user/repo/.claude/worktrees/feature-x"
    def call(tool, out, command="grep -rn def ."):
        return reply({"hook_event_name": "PostToolUse", "tool_name": tool, "cwd": cwd,
                      "tool_input": {"command": command} if tool == "Bash" else {"pattern": "*.py"}, "tool_response": out})
    lines = "\n".join(f"{cwd}/src/module_{n}.py:{n}: def thing_{n}():" for n in range(20))
    done = call("Bash", {"stdout": lines + f"\nnow in {cwd}\nelsewhere {cwd}-old/a.py\n"})
    text = done and done["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
    bad += ["a shell output full of the folder was not cut"] * (not text)
    bad += ["a path was not made relative"] * (bool(text) and "\nsrc/module_3.py:3:" not in text)
    bad += ["the folder alone did not become '.'"] * (bool(text) and "now in .\n" not in text)
    bad += ["another folder that starts alike was cut"] * (bool(text) and f"{cwd}-old/a.py" not in text)
    glob = call("Glob", {"filenames": [f"{cwd}/pkg/file_{n}.py" for n in range(30)], "numFiles": 30})
    names = glob and glob["hookSpecificOutput"]["updatedToolOutput"]["filenames"]
    bad += ["a Glob's file list was not cut"] * (not names or "pkg/file_7.py" not in names)
    win = reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": "C:\\work\\repo", "tool_input": {"command": "dir"},
                 "tool_response": {"stdout": "\n".join(f"C:\\work\\repo\\src\\f{n}.py" for n in range(40))}})
    bad += ["a Windows path was not cut"] * (not win or "\nsrc\\f5.py" not in win["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["' # all' did not pass whole"] * (call("Bash", {"stdout": lines}, "grep -rn def . # all") is not None)
    bad += ["a small saving was acted on"] * (call("Bash", {"stdout": f"{cwd}/a.py\n"}) is not None)
    bad += ["a Read was changed"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Read", "cwd": cwd,
                                            "tool_response": {"stdout": lines}}) is not None)
    for item in bad:
        print("  " + item)
    print("TRIM PATHS FAILED" if bad else "TRIM PATHS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
