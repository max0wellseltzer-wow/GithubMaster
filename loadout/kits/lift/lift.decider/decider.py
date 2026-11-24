"""The decider first: the cheapest falsifying test named before a change, and run before the reply ends. Installed
by lift.decider as .claude/hooks/decider.py, with memory.recipes' recipes.py beside it as its transcript reader.

    UserPromptSubmit and Stop hook:  python -S -B .claude/hooks/decider.py

At each prompt the session is given ASK (two lines) and the tree's state is kept in the git folder. At the reply's
end, when the session edited since the prompt (an Edit or Write tool, or a tree that changed, which catches edits
made by shell), it is sent back once if it wrote no `Falsifier: <command>` line since the prompt, or if no shell
command it ran since then holds the command it named. A reply that changed nothing passes; a session already sent
back once (stop_hook_active) passes, so it never loops. Standard library only.
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "memory" / "memory.recipes")]    # installed, then in GithubMaster
import recipes  # noqa: E402

ASK = ("lift.decider: before you change a file, name the cheapest command whose result could show your plan wrong, "
       "on a line of its own,\nFalsifier: <command>\nand run it before you say the work is done.")
LINE = re.compile(r"^\s*\**Falsifier:\**\s*`?([^`\n]+?)`?\s*$", re.M)


def tree(repo: Path) -> str:
    done = [subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, errors="replace").stdout
            for args in (("status", "--porcelain"), ("diff",))]
    return hashlib.sha1("".join(done).encode()).hexdigest()


def falsifier(path: str | None) -> str | None:
    """The last `Falsifier:` line the session wrote since the last prompt typed to it."""
    said = None
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if path else []
    except OSError:
        lines = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = (event.get("message") or {}).get("content")
        texts = [content] if isinstance(content, str) else [
            b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]
        if event.get("type") == "user" and texts and not texts[0].startswith("<"):
            said = None
        elif event.get("type") == "assistant":
            said = next((found[-1] for found in (LINE.findall(t) for t in texts) if found), said)
    return said


def reply(told: dict) -> dict | None:
    repo = Path(told.get("cwd") or ".")
    kept = recipes.store(repo)
    kept = kept.with_name("decider-tree") if kept else None
    if told.get("hook_event_name") == "UserPromptSubmit":
        if kept:
            kept.write_text(tree(repo), encoding="utf-8")
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ASK}}
    if told.get("hook_event_name") != "Stop" or told.get("stop_hook_active"):
        return None
    got = recipes.steps_of(told.get("transcript_path"))
    before = kept.read_text(encoding="utf-8") if kept and kept.is_file() else None
    if not got["edited"] and (before is None or before == tree(repo)):
        return None
    named = falsifier(told.get("transcript_path"))
    flat = lambda text: " ".join(text.split())  # noqa: E731
    if named and any(flat(named) in flat(command) for command in got["commands"]):
        return None
    why = (f"you named `Falsifier: {named}` but ran no command that holds it" if named else
           "you changed files and named no `Falsifier: <command>` line")
    return {"decision": "block", "reason": f"lift.decider: {why}. Run the cheapest command that could show the change "
                                           "wrong (write the line first if it is missing), then finish."}


if __name__ == "__main__":
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"))
        if answer:
            print(json.dumps(answer))
    except Exception:                       # a lift that fails is no reason to stop a session
        pass
