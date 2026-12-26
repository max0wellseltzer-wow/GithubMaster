"""Run a program of GithubMaster's at a moment, and hand what it prints to Claude as a note.

  hook command:  python toy_say.py PROGRAM.py [words...]

GHM modular writes this file when you put a program on a moment. The program runs in the project. Its first 3000 letters become
the note; when Claude is finishing or the session is closing they are shown to you instead, because Claude reads no note there."""
import json, os, subprocess, sys

ROOM = 3000


def main(argv):
    event = json.load(sys.stdin).get("hook_event_name", "")
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    try: got = subprocess.run([sys.executable, "-B", *argv], cwd=root, capture_output=True, text=True, timeout=50)
    except (OSError, subprocess.TimeoutExpired) as e: print(json.dumps({"systemMessage": f"{argv[0]} did not run: {type(e).__name__}"})); return
    text = (got.stdout.strip() or got.stderr.strip())[:ROOM]
    if not got.stdout.strip() and "Traceback (most recent call last)" in got.stderr: text = "stopped before it was done: " + got.stderr.strip().splitlines()[-1][:300]
    if not text: return
    text = f"{os.path.basename(argv[1] if argv[0] == '-m' else argv[0])} says:\n{text}"
    talks = event in ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "SubagentStart")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}} if talks else {"systemMessage": text}))


if __name__ == "__main__": main(sys.argv[1:])
