"""Each hook event of a workspace with keel, run as Claude Code runs it, with the maps switched off and on: milliseconds and bytes.

    python -B ms.py <workspace> <file> <name in it> "<the line that defines it>"
"""
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROWS = ["maps.task", "maps.lost", "maps.build", "maps.touch", "maps.back"]


def once(top: Path, event: str, session: str, more: dict) -> tuple:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(top)}
    started = time.perf_counter()
    done = subprocess.run([sys.executable, "-S", "-B", str(top / ".claude/moments/wake.py"), "run", event], capture_output=True, text=True, cwd=top, env=env,
                          input=json.dumps({"hook_event_name": event, "session_id": session, "cwd": str(top), **more}))
    took = (time.perf_counter() - started) * 1000
    try:
        words = (json.loads(done.stdout).get("hookSpecificOutput") or {}).get("additionalContext") or ""
    except ValueError:
        words = done.stdout
    return took, len(words.encode())


def main(folder: str, file: str, name: str, line: str) -> None:
    top = Path(folder).resolve()
    slip = name[:-2] + name[-1] + name[-2]
    cases = (("request that names something", "UserPromptSubmit", {"prompt": f"please make `{name}` faster and keep its tests green"}),
             ("ordinary request", "UserPromptSubmit", {"prompt": "please fix the failing test and tell me what was wrong"}),
             ("search with a slip", "PostToolUse", {"tool_name": "Grep", "tool_input": {"pattern": slip}, "tool_response": {"filenames": [], "numFiles": 0}}),
             ("search that finds", "PostToolUse", {"tool_name": "Grep", "tool_input": {"pattern": name}, "tool_response": {"filenames": [file], "numFiles": 1}}),
             ("edit of a definition", "PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(top / file), "old_string": line, "new_string": line + " # x"}}),
             ("new code file", "PreToolUse", {"tool_name": "Write", "tool_input": {"file_path": str(top / "brand_new.py"), "content": '"""Weather."""\n\ndef rain_in_town():\n    return 1\n'}}),
             ("harmless command", "PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {"stdout": "a", "stderr": ""}}),
             ("session start", "SessionStart", {"source": "startup"}))
    subprocess.run([sys.executable, "-B", str(top / ".claude/moments/maps.py"), "--fresh", str(top)], cwd=top)
    for label, event, more in cases:
        got = {}
        for state in ("off", "on"):
            subprocess.run([sys.executable, "-B", str(top / ".claude/moments/moments.py"), state, *ROWS], cwd=top, capture_output=True,
                           env={**os.environ, "CLAUDE_PROJECT_DIR": str(top)})
            runs = [once(top, event, f"{state}{label}{n}{time.time()}", more) for n in range(7)]
            got[state] = statistics.median(r[0] for r in runs), runs[-1][1]
        print(f"{label:30} {got['off'][0]:6.0f} -> {got['on'][0]:6.0f} ms   {got['off'][1]:4} -> {got['on'][1]:4} bytes")


if __name__ == "__main__":
    main(*sys.argv[1:5]) if len(sys.argv) == 5 else print(__doc__)
