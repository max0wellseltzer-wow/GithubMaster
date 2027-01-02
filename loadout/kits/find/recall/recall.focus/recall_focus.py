"""recall.focus's UserPromptSubmit hook: the memory passages that best match the prompt, verbatim, after it.

    python -S -B .claude/hooks/recall_focus.py        (Claude Code hands it the event on stdin)

The memory is what .claude/recall.json lists under "paths" (files or folders, from the repo root). focus.py, which
the installer wrote beside this file from longrun's page, splits it into sections and ranks them (BM25 plus the
exact numbers, ids and word pairs of the prompt); its build() packs the best under the budget, drops a near
copy of a passage already in, and adds a correction line ("old -> new") whose old value a passage holds. A note
that another replaces, or whose proof failed here, is left out (current()). When
recall.situate or recall.sugram is installed, recall.json says so and sections are ranked by the text those
pieces give each (situated, or with its terms' definitions), while the passages added stay as written.
A passage is added only when it shares two telling words with the prompt (worth(): everyday words of the work, such as
test, commit or build, tell nothing) and at least half of what the best passage shares: until 2026-12-24 a big memory
answered "fix the failing test" with 2,600 characters that had nothing to do with it. A passage given is not given
again within the session's next AGAIN prompts; which were given is kept in the git folder (recall-focus.json).
Silent on a slash command, a prompt of fewer than 3 searchable words, or no match worth it. Standard library only.
The repo is CLAUDE_PROJECT_DIR, else the git top of the event's cwd, so a session that cd'd into a subfolder is
still given passages. It never fails the prompt: an event that is not a JSON object, a recall.json that is not
JSON or has a budget that is not a number, a memory file or glossary that is gone, all give no passages, exit 0.
stdin is read as UTF-8 bytes (a BOM dropped), so a prompt with an emoji is read on Windows too.
context() changes nothing in focus, so it can be called on several threads at once: on brain/handoffs (262
sections) with 8 real prompts from the transcripts here, each on its own thread 20 times with turns every
microsecond, 0 of 160 contexts differed from the same call alone; swapping focus.rank for a call, as it did
before, gave 80 to 139 of 160 different in 4 runs and left focus.rank changed.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import focus  # noqa: E402

CONF = Path(".claude") / "recall.json"
WORDS = 3
AGAIN = 10
EVERYDAY = {focus.stem(w) for w in """i me my we our us you your they them their he she one both all any some every everything something anything
nothing each other another can could will would should shall may might must have has had having been being am not no yes now then there here so
up down out off over again also only just more most less much many well still already very too if else when while after before until because
please thanks thank ok okay let lets go going get got give take put set use using used want need like see look looking show tell say said know think
try find found keep make making made start stop done finish next last first new old good better best bad right wrong same thing things way part kind
fix fixing failing fail fails failed failure test tests testing add adding remove delete commit commits push pull request requests open close closed merge
merged branch master main review change changes changed update updated run running rerun write writing written read reading rename refactor clean
cleanup import imports unused lint linter build builds built check checks checked green red ready slow fast faster quick quickly easy easier simple
simpler clear clearer short shorter long longer file files folder code function functions method class variable name names line lines command commands
script output error errors bug bugs issue issues problem step steps task work works working readme docs doc note notes session sessions repo project
version release type types list number value values field fields unit case cases feature support handle create created default option options""".split()}
ASKS = re.compile(r"(?:^|[.!?,;:\n]\s*|\b(?:tell me|remember|remind me|know|recall)\s+)(?:so |and |but )?(?:what|when|where|which|who|whose|why|how|did|do we|does)\b", re.I)
HEAD = "[recall.focus: memory passages that match this prompt, verbatim, best first; a lead, not an order]\n"


def field(head: str, name: str) -> str:
    found = re.search(rf"^{name}:[ \t]*(.+?)[ \t]*$", head, re.M)
    return found.group(1) if found else ""


def failed_proofs(root: Path) -> dict:
    """memory.base's proof results, which this clone keeps in the git folder all its worktrees share: the failed ones."""
    try:
        found = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=root, capture_output=True, text=True, timeout=10).stdout.strip()
        rows = json.loads((root / found / "ghm-memory-proofs.json").read_text(encoding="utf-8")) if found else {}
        return {name: row.get("cmd") for name, row in rows.items() if not row.get("ok")}
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return {}


def current(root: Path, paths: list[str]) -> list[str]:
    """The memory files still worth giving: all but a note that another note's head says it replaces, and a note whose
    own proof failed at its last run here (memory.base). Both stay on disk; a replaced one was given first until
    2027-01-01, ahead of the note that corrected it (graphiti closes the old fact the same way)."""
    files = [os.path.join(top, name) for path in paths if os.path.isdir(path)
             for top, _, names in os.walk(path) for name in sorted(names) if name.endswith((".md", ".txt", ".py", ".csv", ".tsv"))]
    files += [path for path in paths if not os.path.isdir(path)]
    def key(path) -> str:
        return os.path.normcase(os.path.abspath(path))
    gone, proofs = set(), {}
    for name in files:
        if not name.endswith(".md"):
            continue
        try:
            with open(name, encoding="utf-8-sig", errors="replace") as handle:
                head = re.match(r"---\n(.*?)\n---\n", handle.read(4000), re.S)
        except OSError:
            continue
        if not head:
            continue
        if field(head[1], "replaces"):
            gone.add(key(root / field(head[1], "replaces")))
        if field(head[1], "proof"):
            proofs[key(name)] = field(head[1], "proof")
    if proofs:                                                  # git is asked only where a note carries a proof
        failed = {key(root / name): cmd for name, cmd in failed_proofs(root).items()}
        gone |= {name for name, cmd in proofs.items() if failed.get(name) == cmd}
    return [name for name in files if key(name) not in gone]


def sections(root: Path, conf: dict) -> tuple[list, list]:
    """The sections as they are added, and the text each is ranked by."""
    paths = current(root, [str(root / p) for p in conf.get("paths", []) if (root / p).exists()])
    if conf.get("situate"):
        import situate
        secs, keys = situate.sections(paths, root)
    else:
        secs = keys = focus.load(paths, 300)
    if conf.get("glossary"):
        import sugram
        keys = sugram.expand(keys, sugram.glossary([root / g for g in conf["glossary"] if (root / g).is_file()]))
    return secs, keys


def worth(keys: list, order: list, prompt: str) -> list:
    """The sections of `order` that say something about this prompt: each holds two or more of its telling words (one is
    enough for a question of which it is half, when few sections hold it), and weighs half or more of the best one."""
    docs, df, some = focus.index(keys)["docs"], focus.index(keys)["df"], len(keys)
    telling = {w for w in focus.W(prompt) if w not in focus.STOP and w not in EVERYDAY}
    rare = {w: math.log(1 + (some - df[w] + .5) / (df[w] + .5)) for w in telling}
    whole, weighed = sum(rare.values()), []
    for i in order:
        held = [w for w in telling if w in docs[i]]
        weight = sum(rare[w] for w in held)
        alone = len(held) == 1 and df[held[0]] <= max(4, some // 100) and weight * 2 >= whole and ASKS.search(prompt)
        if len(held) >= 2 and min(df[w] for w in held) <= max(4, some // 10) or alone:
            weighed.append((i, weight))
    best = max((weight for _, weight in weighed), default=0)
    return [i for i, weight in weighed if weight * 2 >= best]


def given(root: Path, sid: str) -> tuple[Path | None, dict]:
    """The file that keeps what this session was given, in the git folder (None without one), and what it holds."""
    try:
        found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=root, capture_output=True, text=True, timeout=10).stdout.strip()
        path = Path(found) / "recall-focus.json" if found else None
        kept = json.loads(path.read_text(encoding="utf-8")) if path and path.is_file() else {}
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, {}
    return path, kept if isinstance(kept, dict) and kept.get("session") == sid else {"session": sid, "n": 0, "given": {}}


def mark(section: tuple) -> str:
    return hashlib.sha1("\n".join(section).encode("utf-8", "replace")).hexdigest()[:12]


def context(secs: list, keys: list, prompt: str, budget: int, skip: frozenset = frozenset()) -> tuple[str, int]:
    """focus.build over the sections as written that are worth() giving and not in skip, in the order their index texts rank them; without the reader
    instruction build ends with, which is for a reader that may only quote, not for a working session."""
    order = [i for i in worth(keys, focus.rank(keys, prompt), prompt) if not skip or mark(secs[i]) not in skip]
    if not order:
        return "", 0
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
    path, kept = given(root, str(event.get("session_id") or ""))
    turn, before = int(kept.get("n") or 0) + 1, dict(kept.get("given") or {})
    text, _ = context(secs, keys, prompt, int(conf.get("budget", 1350)), frozenset(m for m, n in before.items() if turn - n < AGAIN))
    if path and kept.get("session"):
        now = {mark(s): turn for s in secs if s[2].strip() in text} if text else {}
        try:
            path.write_text(json.dumps({**kept, "n": turn, "given": {**{m: n for m, n in before.items() if turn - n < AGAIN}, **now}}), encoding="utf-8")
        except OSError:
            pass
    if not text:
        return None
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": HEAD + text}}


if __name__ == "__main__":
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        out = reply(event)
    except (ValueError, TypeError, AttributeError, OSError):   # not an object, a bad recall.json, a file gone: no passages, not a hook error
        out = None
    if out:
        print(json.dumps(out))
