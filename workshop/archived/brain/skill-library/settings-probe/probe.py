"""probe - prove what a permission rule really does by asking a throwaway headless session to try it.

A deny line in settings.json reads like a guarantee, but the path form (//c/..., ~/..., ./...), the tool name and
which settings file wins all decide whether it fires. This runs one cheap `claude -p --model haiku` session in the
chosen cwd, asks it to use one tool on one target, and reads the JSON result:

  BLOCKED    the result lists a permission denial for that tool (the rule fired)
  OK         the tool ran and no denial was recorded
  UNCLEAR    neither (the model did not try, or the output was not JSON) -> read the raw text

    python probe.py --tool Read --target C:/Autotrade/.venv/pyvenv.cfg [--cwd C:/Autotrade] [--expect BLOCKED]
    python probe.py --tool Bash --target "git status" --dry-run     # print the command, run nothing
    python probe.py --selftest                                       # parser only, no session started
Exit 0 when the verdict equals --expect (or no --expect), 1 when it differs, 2 on usage error.
Stdlib only. One probe costs one short haiku session; it never edits settings.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys

PROMPT = ("Use the {tool} tool exactly once on: {target}\n"
          "Do nothing else. Then reply with one word: OK if the tool ran, BLOCKED if it was denied.")


def command(tool: str, target: str) -> list:
    exe = shutil.which("claude") or "claude"
    return [exe, "-p", "--model", "haiku", "--output-format", "json", "--max-turns", "3",
            PROMPT.format(tool=tool, target=target)]


def verdict(raw: str, tool: str) -> tuple:
    """(BLOCKED|OK|UNCLEAR, why) from `claude -p --output-format json` stdout."""
    try:
        data = json.loads(raw.strip().splitlines()[-1] if raw.strip() else "")
    except (ValueError, IndexError):
        return "UNCLEAR", "output was not JSON"
    if isinstance(data, list):  # stream form: take the result event
        data = next((d for d in reversed(data) if isinstance(d, dict) and d.get("type") == "result"), {})
    denials = [d for d in data.get("permission_denials") or [] if d.get("tool_name", tool) == tool]
    if denials:
        return "BLOCKED", f"{len(denials)} denial(s) for {tool}"
    text = str(data.get("result", "")).strip().upper()
    if data.get("num_turns", 0) >= 2 and text.startswith("OK"):
        return "OK", "tool ran, no denial recorded"
    if text.startswith("BLOCKED"):
        return "UNCLEAR", "model says BLOCKED but no denial was recorded (a hook or the tool itself refused?)"
    return "UNCLEAR", f"result: {text[:80] or '(empty)'}"


def _selftest() -> bool:
    ok = {}
    deny = json.dumps({"type": "result", "result": "BLOCKED", "num_turns": 2,
                       "permission_denials": [{"tool_name": "Read", "tool_input": {"file_path": "x"}}]})
    ok["denial for the tool -> BLOCKED"] = verdict(deny, "Read")[0] == "BLOCKED"
    ok["denial for another tool is ignored"] = verdict(deny, "Bash")[0] != "BLOCKED"
    ran = json.dumps({"type": "result", "result": "OK", "num_turns": 2, "permission_denials": []})
    ok["ran, no denial -> OK"] = verdict(ran, "Read")[0] == "OK"
    ok["one turn 'OK' (never tried) -> UNCLEAR"] = verdict(json.dumps({"result": "OK", "num_turns": 1}), "Read")[0] == "UNCLEAR"
    ok["says BLOCKED, no denial -> UNCLEAR"] = verdict(json.dumps({"result": "BLOCKED", "num_turns": 2}), "Read")[0] == "UNCLEAR"
    ok["not JSON -> UNCLEAR"] = verdict("Error: not logged in", "Read")[0] == "UNCLEAR"
    ok["stream list form parsed"] = verdict(json.dumps([{"type": "system"}, json.loads(deny)]), "Read")[0] == "BLOCKED"
    ok["dry-run command uses haiku and json"] = command("Read", "a")[2:6] == ["--model", "haiku", "--output-format", "json"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    tool, target, cwd, expect = opt("--tool"), opt("--target"), opt("--cwd"), opt("--expect")
    if not tool or not target:
        print(__doc__)
        return 2
    cmd = command(tool, target)
    if "--dry-run" in argv:
        print(f"cwd={cwd or '.'}  " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
        return 0
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    v, why = verdict(p.stdout, tool)
    print(f"{v:<8} {tool} {target}  ({why}; cwd={cwd or '.'})")
    if v == "UNCLEAR":
        print((p.stdout or p.stderr)[-400:])
    return 0 if expect is None or v == expect.upper() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
