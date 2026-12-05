"""recall.focus's UserPromptSubmit hook: the memory passages that best match the prompt, verbatim, after it.

    python -S -B .claude/hooks/recall_focus.py        (Claude Code hands it the event on stdin)

The memory is what .claude/recall.json lists under "paths" (files or folders, from the repo root). focus.py, which
the installer wrote beside this file from longrun's page, splits it into sections and ranks them (BM25 plus the
exact numbers, ids and word pairs of the prompt); its build() packs the best under the budget, drops a near
copy of a passage already in, and adds a correction line ("old -> new") whose old value a passage holds. When
recall.situate or recall.sugram is installed, recall.json says so and sections are ranked by the text those
pieces give each (situated, or with its terms' definitions), while the passages added stay as written.
Silent on a slash command, a prompt of fewer than 3 searchable words, or no match. Standard library only.
The repo is CLAUDE_PROJECT_DIR, else the git top of the event's cwd, so a session that cd'd into a subfolder is
still given passages. It never fails the prompt: an event that is not a JSON object, a recall.json that is not
JSON or has a budget that is not a number, a memory file or glossary that is gone, all give no passages, exit 0.
stdin is read as UTF-8 bytes (a BOM dropped), so a prompt with an emoji is read on Windows too.
context() changes nothing in focus, so it can be called on several threads at once: on brain/handoffs (262
sections) with 8 real prompts from the transcripts here, each on its own thread 20 times with turns every
microsecond, 0 of 160 contexts differed from the same call alone; swapping focus.rank for a call, as it did
before, gave 80 to 139 of 160 different in 4 runs and left focus.rank changed.
"""

import json
import os
import subprocess
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import focus  # noqa: E402   written beside this copy by install.py
except ImportError:              # run where it lives (the bench fires it so): no focus.py there, so no passages
    focus = None

CONF = Path(".claude") / "recall.json"
WORDS = 3
HEAD = "[recall.focus: memory passages that match this prompt, verbatim, best first; a lead, not an order]\n"


def sections(root: Path, conf: dict) -> tuple[list, list]:
    """The sections as they are added, and the text each is ranked by."""
    paths = [str(root / p) for p in conf.get("paths", []) if (root / p).exists()]
    if conf.get("situate"):
        import situate
        secs, keys = situate.sections(paths, root)
    else:
        secs = keys = focus.load(paths, 300)
    if conf.get("glossary"):
        import sugram
        keys = sugram.expand(keys, sugram.glossary([root / g for g in conf["glossary"] if (root / g).is_file()]))
    return secs, keys


def context(secs: list, keys: list, prompt: str, budget: int) -> tuple[str, int]:
    """focus.build over the sections as written, in the order their index texts rank them; without the reader
    instruction build ends with, which is for a reader that may only quote, not for a working session."""
    order = focus.rank(keys, prompt)
    # build looks rank up in its globals: it is given a copy of focus's with this call's order as rank, so focus is
    # never changed and calls on several threads at once each get their own order (focus.py is longrun's, as written).
    build = types.FunctionType(focus.build.__code__, {**vars(focus), "rank": lambda _secs, _q: order})
    text, used = build(secs, prompt, budget, focus.corrections(secs))
    return text.rsplit("\nQuestion: ", 1)[0].strip(), used


def project(cwd: str) -> Path:
    """The repo the session is in: CLAUDE_PROJECT_DIR, else the git top of cwd, else cwd."""
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return Path(os.environ["CLAUDE_PROJECT_DIR"])
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        top = ""
    return Path(top or cwd)


def reply(event: dict) -> dict | None:
    root = project(str(event.get("cwd") or "."))
    prompt = str(event.get("prompt") or "")
    if not (root / CONF).is_file() or prompt.lstrip().startswith("/"):
        return None
    if len([w for w in focus.W(prompt) if w not in focus.STOP]) < WORDS:
        return None
    conf = json.loads((root / CONF).read_text(encoding="utf-8-sig"))
    secs, keys = sections(root, conf)
    text, _ = context(secs, keys, prompt, int(conf.get("budget", 1350)))
    if not text:
        return None
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": HEAD + text}}


if __name__ == "__main__":
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        out = reply(event) if focus is not None else None
    except (ValueError, TypeError, AttributeError, OSError):   # not an object, a bad recall.json, a file gone: no passages, not a hook error
        out = None
    if out:
        print(json.dumps(out))
