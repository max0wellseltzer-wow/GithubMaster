"""The decider first: the cheapest falsifying test named before a change, and run before the reply ends. Installed
by lift.decider as .claude/hooks/decider.py, with memory.recipes' recipes.py beside it as its transcript reader.

    UserPromptSubmit and Stop hook:  python -S -B .claude/hooks/decider.py

At each prompt the session is given ASK (two lines) and the tree's state is kept in the git folder. At the reply's
end, when the session edited since the prompt (an Edit or Write tool, or a tree that changed, which catches edits
made by shell), it is sent back once if it wrote no `Falsifier: <command>` line since the prompt, or if no shell
command it ran since then holds the command it named. The tree is what git shows (ignored files are not in it),
less untracked caches a command leaves behind (__pycache__, .pytest_cache, *.pyc and the like), so a reply that only
ran a test and answered passes. A falsifier is read in its common forms: `Falsifier: cmd`, with the command in
backticks and words after it, `Falsifier: run cmd`, as a bullet, and with **bold** on the word or the colon.
A reply that changed nothing passes; a session already sent
back once (stop_hook_active) passes, so it never loops. Standard library only.
Carries the gap queue from falsify.chain (folded 2026-12-18): `python decider.py --queue gaps.md` prints the lines that
start `gap:` (fields `test:` and `falsifier:` split on `|`) numbered, a gap with a falsifier first, then one with a test,
then file order; a gap with no falsifier is printed last as `falsifier: NONE`, never dropped. No hook cost.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = None if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed (in .claude/hooks), None: all sits beside HERE and no folder above is asked
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('memory.recipes',)] if LOADOUT else [])   # installed, then in GithubMaster
import recipes  # noqa: E402

ASK = ("lift.decider: before you change a file, name the cheapest command whose result could show your plan wrong, "
       "on a line of its own,\nFalsifier: <command>\nand run it before you say the work is done.")
LINE = re.compile(r"^[ \t>]*(?:[-*+][ \t]+|\d+[.)][ \t]+)?(?:\*\*|__)?Falsifier(?:\*\*|__)?[ \t]*:[ \t]*(?:\*\*|__)?[ \t]*(.*\S)",
                  re.M | re.I)
CACHES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis", ".tox", ".nox", ".cache",
          ".coverage", "node_modules", ".ipynb_checkpoints"}


def command(rest: str) -> str | None:
    """The command in what follows `Falsifier:`: the first backticked span, else the text less a leading 'run'."""
    ticked = re.search(r"`+([^`]+)`+", rest)
    found = ticked.group(1) if ticked else re.sub(r"^(?:run|running)\s+", "", rest.strip("*_ "), flags=re.I)
    return found.strip() or None


def cache(path: str) -> bool:
    parts = path.rstrip("/").split("/")
    return bool(CACHES & set(parts)) or parts[-1].endswith((".pyc", ".pyo")) or parts[-1].startswith(".coverage")


def tree(repo: Path) -> str:
    status = subprocess.run(["git", "status", "--porcelain", "-z", "--untracked-files=all"], cwd=repo,
                            capture_output=True, text=True, errors="replace").stdout.split("\0")
    kept = [entry for entry in status if entry and not (entry.startswith("?? ") and cache(entry[3:]))]
    diff = subprocess.run(["git", "diff"], cwd=repo, capture_output=True, text=True, errors="replace").stdout
    return hashlib.sha1("\0".join(kept + [diff]).encode()).hexdigest()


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
            named = [cmd for t in texts for cmd in map(command, LINE.findall(t)) if cmd]
            said = named[-1] if named else said
    return said


def queue(text: str) -> list:
    """Gaps ({gap, test, falsifier}) from lines starting `gap:`, falsifier first, then test, then file order; none dropped."""
    gaps = []
    for line in text.splitlines():
        if not line.strip().startswith("gap:"):
            continue
        fields = {}
        for part in line.split("|"):
            key, _, value = part.partition(":")
            fields[key.strip()] = value.strip()
        gaps.append({k: fields.get(k, "") for k in ("gap", "test", "falsifier")})
    return sorted(gaps, key=lambda g: (not g["falsifier"], not g["test"]))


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
    if sys.argv[1:2] == ["--queue"] and len(sys.argv) == 3:
        try:
            text = Path(sys.argv[2]).read_text(encoding="utf-8")
        except OSError:
            sys.exit(0)
        for number, gap in enumerate(queue(text), 1):
            print(f"{number}. {gap['gap']}" + (f" | test: {gap['test']}" if gap["test"] else "") + f" | falsifier: {gap['falsifier'] or 'NONE'}")
        sys.exit(0)
    try:
        # the bytes, which json reads as UTF-8: read as text they go through the console's code page (install.py --selftest)
        event = json.loads(sys.stdin.buffer.read() or b"{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            print(json.dumps(answer))
    except Exception:                       # a lift that fails is no reason to stop a session
        pass
