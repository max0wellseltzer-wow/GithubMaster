"""One owner for what a session reads at start. Installed by briefs.base as .claude/hooks/briefs.py, with
kits/hookkit.py beside it. Standard library only; no model is called.

Each piece that prints at session start brings its own SessionStart hook and its own cap, so the start text
grows through many caps that nobody adds up, and a resumed session is told the same things again. briefs.base
folds those hooks into .claude/briefs.json and leaves this one hook in their place, which runs them:

  - all at once (as Claude Code would), each given the same event, each kept to its own matcher and timeout;
  - put together in a fixed order: the stable text first (rules, cards, the map), the text that changes last
    (the doctor, the packet, the stub), so the stable part reads the same every time;
  - under one byte budget (briefs.json's "budget", default BUDGET): a part that would cross it is left out
    whole and named in one closing line, never cut mid-text;
  - on a resume, only the parts whose text changed since this session was last shown them. A start, /clear or
    compaction shows them all (the session no longer holds them).

A part that fails, times out or prints nothing adds nothing. The hook never stops a session from starting.

    python briefs.py              what Claude Code runs at SessionStart (install.py wires it)
    python briefs.py show [<repo>]   the parts, in order, and what each printed for a fresh start (no event)
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # beside it once installed; kits/ in place
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit  # noqa: E402

PARTS = "briefs.json"        # in the project's .claude/, written by install.py
STATE = "ghm-briefs.json"    # in the checkout's git folder: what each session was last shown, by hash
BUDGET = 9000                # bytes; the layout guard's STARTUP_BUDGET
WAIT = 60                    # seconds a part may take when its hook named no timeout
SESSIONS = 20                # sessions remembered in STATE


def name(command: str) -> str:
    """A part's short name: the script it runs (`state_packet`), else its first word."""
    found = re.findall(r"([\w.-]+)\.py\b", command)
    return found[0] if found else (command.split() or ["?"])[0]


def plan(project: Path) -> dict:
    try:
        held = json.loads((project / ".claude" / PARTS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"budget": BUDGET, "parts": []}
    return held if isinstance(held, dict) else {"budget": BUDGET, "parts": []}


def wanted(matcher: str, source: str) -> bool:
    if not matcher or matcher == "*":
        return True
    try:
        return re.fullmatch(matcher, source) is not None
    except re.error:
        return matcher == source


def said(part: dict, ev: dict, project: Path) -> str:
    """What one part prints, as text the session reads: a hook's JSON answer gives its additionalContext."""
    line = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?", project.as_posix(), str(part.get("command", "")))
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
    try:
        done = subprocess.run(line, shell=True, input=json.dumps(ev), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", cwd=str(project), env=env,
                              timeout=float(part.get("timeout") or WAIT))
    except (OSError, subprocess.SubprocessError):
        return ""
    out = done.stdout.strip()
    if out.startswith("{"):
        try:
            answer = json.loads(out)
            out = str((answer.get("hookSpecificOutput") or {}).get("additionalContext") or answer.get("systemMessage") or "")
        except (ValueError, AttributeError):
            pass
    return out.strip()


def brief(ev: dict, project: Path) -> str:
    source = str(ev.get("source") or "startup")
    held = plan(project)
    parts = [part for part in held.get("parts", []) if wanted(str(part.get("matcher") or ""), source)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(parts))) as pool:
        texts = list(pool.map(lambda part: said(part, ev, project), parts))
    top = hookkit.root(ev)
    state = hookkit.load(top, STATE, {})
    session = str(ev.get("session_id") or "")
    shown = state.get(session, {}) if source == "resume" else {}
    now, kept, left, size, budget = {}, [], [], 0, int(held.get("budget") or BUDGET)
    for part, text in zip(parts, texts):
        key = name(part.get("command", ""))
        mark = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
        now[key] = mark
        if not text or shown.get(key) == mark:
            continue
        if size + len(text.encode("utf-8")) > budget:
            left.append(key)
            now.pop(key)              # never shown, so a resume shows it when there is room
            continue
        kept.append(text)
        size += len(text.encode("utf-8"))
    if session:
        state[session] = {**shown, **now}
        hookkit.save(top, STATE, dict(list(state.items())[-SESSIONS:]))
    if left:
        kept.append(f"(briefs: left out over the {budget:,}-byte start budget: {', '.join(left)}. "
                    f"`python .claude/hooks/briefs.py show` prints them.)")
    return "\n\n".join(kept)


def show(project: Path) -> int:
    for part in plan(project).get("parts", []):
        text = said(part, {"source": "startup", "hook_event_name": "SessionStart"}, project)
        print(f"--- {name(part.get('command', ''))}  matcher={part.get('matcher') or '*'}  {len(text.encode('utf-8'))} B")
        print(text)
    return 0


def main() -> None:
    if sys.argv[1:2] == ["show"]:
        sys.exit(show(Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()))

    def reply(ev: dict):
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or hookkit.root(ev)).resolve()
        text = brief(ev, project)
        return hookkit.context("SessionStart", text) if text else None
    hookkit.run(reply)


if __name__ == "__main__":
    main()
