"""A package install that worked reaches the session as one line and its warnings, not pages of progress.

    PostToolUse hook for Bash and PowerShell:  python -S -B .claude/hooks/trim_install.py
    python trim_install.py --selftest

`npm install`, `pip install`, `apt-get install`, `cargo build` and the like print every package they fetch, unpack and
link: hundreds of lines a session never reads again, written to the prompt cache and read back on every later turn.
Claude Code calls PostToolUse only for a call that succeeded (trim.quiet's docstring), so what this hook sees has
exited 0. It acts only on one install command (INSTALLS), alone or after one `cd DIR &&`, with no pipe, `;`, `||`,
`&&` past the cd, backtick or `#` (a pipe exits 0 whatever the install did), and an output of at least MIN bytes.
What the session gets instead: the command worked, how many lines were not shown, every line that names a warning,
an error, a conflict or a vulnerability (KEEP, at most SHOWN of them), and the last line (the installer's tally).
The command is never changed; the same command with ` # all` on the end passes whole.
nearest: trim.quiet (the repo's own checks and tests); delta: installers, which trim.quiet never matches.
trim.pointer cuts any long output to its head and tail; this one keeps the lines that matter wherever they are.
Standard library only; no state.
"""

import json
import re
import sys

MIN = 1200                                                 # bytes: a short install says little, and is kept
SHOWN = 20                                                 # warning lines kept, at most
INSTALLS = re.compile(r"(sudo\s+)?("
                      r"(npm|pnpm|yarn|bun)\s+(i|install|add|ci|update|upgrade)\b|"
                      r"(python3?\s+-m\s+)?pip3?\s+install\b|uv\s+(pip\s+install|sync|add|tool\s+install)\b|"
                      r"poetry\s+(install|add|update)\b|conda\s+(install|create|update)\b|"
                      r"apt(-get)?\s+(install|update|upgrade)\b|brew\s+(install|upgrade)\b|winget\s+install\b|"
                      r"cargo\s+(install|build|fetch)\b|go\s+(get|mod\s+download|install)\b|gem\s+install\b|bundle\s+install\b|"
                      r"composer\s+(install|require|update)\b|dotnet\s+(restore|add)\b|mvn\s+(install|dependency)\b)", re.I)
KEEP = re.compile(r"warn|error|err!|fail|conflict|vulnerab|deprecat|incompatible|not found|denied|could not|cannot", re.I)


def one_install(command: str) -> bool:
    body = re.sub(r"^\s*cd\s+[^;&|`]+?\s*&&\s*", "", command.strip())
    return not re.search(r"[|;`#]|&&", body) and bool(INSTALLS.match(body))


def reply(told: dict) -> dict | None:
    out, command = told.get("tool_response"), str((told.get("tool_input") or {}).get("command") or "")
    if (told.get("hook_event_name") != "PostToolUse" or told.get("tool_name") not in ("Bash", "PowerShell")
            or not isinstance(out, dict) or not isinstance(out.get("stdout"), str) or out.get("interrupted")
            or not one_install(command)):
        return None
    text = out["stdout"] + ("\n" + out["stderr"] if out.get("stderr") else "")
    size = len(text.encode("utf-8", "replace"))
    if size < MIN:
        return None
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    kept = [line[:300] for line in lines if KEEP.search(line)]
    shown = kept[:SHOWN] + ([f"... {len(kept) - SHOWN} more lines like these"] if len(kept) > SHOWN else [])
    note = "\n".join([f"[trim.install: the install exited 0; {len(lines)} lines ({size} bytes) of progress are not shown. "
                      f"Lines naming a warning or an error: {len(kept)}{':' if kept else '.'}", *shown,
                      f"Last line: {lines[-1][:300] if lines else ''}",
                      "The whole output: the same command with ` # all` on the end.]"])
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {**out, "stdout": note, "stderr": ""}}}


def selftest() -> int:
    bad = []
    def run(command, stdout, stderr="", tool="Bash"):
        return reply({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": {"command": command},
                      "tool_response": {"stdout": stdout, "stderr": stderr}})
    noise = "".join(f"Collecting package{n}==1.{n}\n  Downloading package{n}-1.{n}.whl (120 kB)\n" for n in range(40))
    done = run("pip install -r requirements.txt", noise + "Successfully installed package0 package1\n")
    note = done and done["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
    bad += ["a long pip install passed whole"] * (not note)
    bad += ["the installer's tally was lost"] * (bool(note) and "Successfully installed" not in note)
    warned = run("cd web && npm install", noise, "npm WARN deprecated left-pad@1.0.0\n")
    bad += ["a warning was dropped"] * (not warned or "npm WARN deprecated" not in warned["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["' # all' did not pass whole"] * (run("pip install x # all", noise) is not None)
    bad += ["a piped install was cut"] * (run("pip install x | tail", noise) is not None)
    bad += ["'|| true' was cut"] * (run("npm ci || true", noise) is not None)
    bad += ["a short install was cut"] * (run("pip install x", "Successfully installed x\n") is not None)
    bad += ["a command that is no install was cut"] * (run("python build.py", noise) is not None)
    bad += ["another tool was answered"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Read",
                                                    "tool_input": {"command": "pip install x"}, "tool_response": {"stdout": noise}}) is not None)
    bad += ["apt-get was not matched"] * (run("sudo apt-get install -y graphviz", noise) is None)
    many = "".join(f"warning: unused crate {n}\n" for n in range(60))
    capped = run("cargo build", noise + many)
    bad += ["the warnings were not capped"] * (not capped or "more lines like these" not in capped["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    for item in bad:
        print("  " + item)
    print("TRIM INSTALL FAILED" if bad else "TRIM INSTALL OK")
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
