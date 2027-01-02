"""route.focus: At prompt time, names the files that sessions which began like this prompt went to, as a short facts-only card, and stays silent when the table has nothing.

    UserPromptSubmit, SessionStart (startup) hook:  python -S -B .claude/hooks/route_focus.py --hook
    python route_focus.py --selftest

Where the table comes from. At a session's start this hook sets `synapse.py learn` going in the background and says
nothing: at most once in LEARN_EVERY seconds, from the newest transcripts of this checkout up to MAX_LEARN bytes, and
never where there are none. Until 2026-12-24 nothing ran `learn`, so an installed hook had no table and never spoke.

What it answers. On UserPromptSubmit it asks index.synapse's table (synapse.json in the git common folder, learned from this
machine's past transcripts) which files sessions went to after prompts that began like this one. When
nothing clears the table's floor it prints NOTHING: past cards that always spoke lost on the bench (forced rule cards
+11% to +15%, a graph map at start +67%: tickets 23 and 25), so silence is the default and a card must earn its bytes.
When something does, the session reads one card as additionalContext, at most 600 characters, facts and no orders:
  [lace] Sessions here that began like this prompt used: <file> (edited N of M times), <file>, <file>.
  Learned from M past episodes; it is a pointer, not a rule.
N of M is exact: the table keeps the episodes that touched a file (M) and their weights (3 for an edit, 1 for a read), so the
edits are (weight - M) / 2; where those numbers do not fit (a damaged table) the file is named without the bracket.
Helpers. The Spec asks for the same card on SubagentStart "when the event carries" the helper's prompt. It does not: the
hooks reference (SubagentStart input, read 2026-12-04) lists the common fields, `agent_id` and `agent_type`, and no prompt.
So install.py wires UserPromptSubmit only; this file still builds the card for a SubagentStart event that does carry a
`prompt` and an `agent_id` (a made-up one in the selftest), should a later Claude Code send one. Where a helper's prompt IS
readable is PreToolUse on the Agent tool (`tool_input.prompt`): a card there would have to rewrite the tool's input, which
is another piece with its own proof, not this one.
It names a file only when the name is plain (hookkit.plainly_written: letters, digits and . _ @ + , = -, joined by single slashes,
no `..`, no part ending in a dot or that Windows reads as a device, at most 300 characters: no space, quote, bracket, colon
or backslash; that bounds the characters a name brings to the model, not what its words say, see plain_file_name), the file
exists NOW, and its real path (every link followed) is a file inside the checkout. At most 3 files. A prompt is read up to its first 4,000 characters. It says nothing for a prompt that is not a
person's words (a task notice, a reminder), for an event without a session id (and, on SubagentStart, an agent id), and where
the table is missing, not a regular file of its own, over 64 MB, or not one index.synapse reads.

Difference from the Spec, no command. The card names no command (2026-12-04): a command head most episodes ran says nothing
about this prompt, and the hook cannot tell a habit from a pointer (the first real run showed `timeout 590` and `date`). A wrong
command in injected context costs more than none, so a `$ ` target is skipped, and a table that offers only commands gives no card.

The ledger. Every card appends one JSON line to `lace-cards.jsonl` (not route.reflex's `lace-ledger.jsonl`: that file is the
reflex's, which appends to it without bound, and one file has one writer) in the checkout's own git folder (hookkit.own_home: where
that folder is a link there is no state): time `t`, session `sid`, `agent` ("" for the session itself), the `files` named, `bytes`,
and `p`, the prompt's mark (synapse.card_mark: 16 hex digits over the words the table was asked with, never the prompt's text).
A card is counted only against an episode of that session with the same mark, and only one the model answered. So this hook
need not know what any OTHER hook does with the prompt: where route.reflex answers it by code, or its idle toll (or anyone's
hook) blocks it, the model never sees the prompt, and the card can then only meet that same prompt sent again, never another
one (attack rounds 9 and 10; round 9's answer was to ask reflex.py, a file this hook did not place, and it ran whatever file
had that name). Not proven here: that the prompt a hook is handed and the prompt the transcript keeps give the same words
(Claude Code was not run); where they do not, the card is not counted, and `learn` prints how many cards met an episode.
No ledger line, no card: a card that cannot be counted could never go silent by itself. The file is written whole under a new
name and moved into place (never appended where it lies, never through a link), keeps its newest 1,000 lines, drops a line over
2,048 bytes, and is never written past 2,097,152 bytes, the numbers `synapse.py learn` reads it with: the line is checked with
synapse.ledger_card, the reader's own function, before it is written. `learn` then counts a card with no touched file in its
episode against the term -> file links it named (weight minus 1, never below 0): a card that keeps missing goes silent by
itself. Sessions in one checkout that answer in the same moment race on the file: the last write wins, and every card
it wrote over has no line and is never counted (24 hooks started at once kept 16 lines: attack round 11). That can only
make a miss go uncounted, never a hit into a miss. There is no lock: one left behind by a hook that died would silence
every card after it.

Why. No code runs at prompt time today (grounding note hooks-plumbing, gap G2): a session that is not told where past
sessions like this one went searches for it first. index.synapse's `replay` measures how often the named files were really
touched and how many search calls came first; that is the number to quote (see its docstring), not a claim made here.

Cost every session: nothing at start. One hook process per prompt: Python without site, synapse's table read and parsed
(its size grows with the transcripts learned from), two git calls (hookkit.root and hookkit.own_home; hookkit.served asks git only where the session has left the project's folder; an event folder over 4,000 characters is no place; the table's folder
is read from the git folder's own `commondir` file, so a linked worktree finds the main repo's table with no third call).
Measured 2026-12-04 on this machine, a background job running, 40 runs each: 100.2 ms median (77.5 to 141.9) and
101.0 ms for two prompts that got no card (a prompt that gets one, with its ledger write, was not timed), with a 374,727-byte table learned from this machine's 107
transcripts (`python -S -B` and nothing precompiled). Where it goes: about 12 ms for the interpreter, 43 ms to start and
read hookkit (compiled afresh each run, as -B asks), a further 39 ms for synapse's imports; the two git calls are small.
That is about twice route.reflex's 49.8 ms. The selftest counts the git calls (2 for a prompt with words, 0 with none).
Law 4 worst case: the table walk is synapse's own bounded one (at most 2,000 links walked, 64 files looked for on disk),
then at most 6 offered names are checked here with one realpath each (plus one for the checkout): 7 at most, pinned.
Measured: not measured on the bench. No token saving is claimed and no hit rate: the selftest proves the card, its silence
and its ledger on a made-up table, not that a card helps.

Not proven here, said so: git runs through hookkit.git_answer (every GIT_* variable dropped, 60 s limit), not a boxed child with its own
process group and a bounded output (the git calls are `rev-parse` with fixed arguments). The table is not carried with a sum
of its own bytes: a table cut short still parses and says less, so this hook says less (silence is its default), and the
next `learn` rebuilds it whole.
The table's own bound here. The hook parses the whole table on every prompt, and synapse.MAX_STORE (64 MB) is far too
loose for that: measured 2026-12-04, a valid 46 MB table took 4.5 s per prompt and a 2 MB one 0.19 s, while a table learned from
109 transcripts is 375 KB. So MAX_TABLE = 4,194,304 bytes: a bigger table is silence (tested at 4,194,304 and 4,194,305), and `learn` says so when it
writes one (synapse.MAX_PROMPT_TABLE, kept equal to this by the selftest).
Where `learn` is run in another worktree it does not see this one's ledger. Only Linux was run.
Standard library only (checkup's `stdlib` check): it runs as `python -S`. The helpers: loadout/kits/hookkit.py.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
# What is BESIDE this file decides, never the name of a folder above it: installed, hookkit.py and synapse.py are beside it
# and this folder is first on the path. Only where they are not beside it (in GithubMaster, where the kit and the table's
# code are their own pieces) is a folder named kits or loadout looked for, and it goes AFTER the standard library. A folder
# named loadout was looked for first, and a checkout kept below one (~/loadout/proj) failed on every prompt (attack round
# 10); the folder named kits went ahead of the standard library, so a checkout named kits that holds a bisect.py failed
# on every prompt, or ran that file (attack round 11). And "not beside it" is also true of half an install, so an
# installed copy (its folder is in one named .claude) asks no folder above it whatever is missing (attack round 12).
SOURCE = not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude"     # in GithubMaster: the kit is not beside this file, and this is no installed copy
if SOURCE:
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

# As a hook, synapse.py that is gone OR damaged is half an install: silence and a line where watch.swallowed finds it
# (kit.part). Gone ended in a traceback at every prompt (attack round 11); cut short, it still did, and one that ended
# with code 2 as it loaded blocked the prompt (attack round 12). Only in GithubMaster is the table's piece looked for:
# installed with synapse.py gone, a folder named loadout above the checkout was asked for settings_merge.py, and
# that file was run at every prompt (attack round 12).
AS_HOOK = __name__ == "__main__" and sys.argv[1:2] != ["--selftest"]
if SOURCE:
    try:
        sys.path += [str(p) for p in HERE.parents if p.name == "loadout"][:1]
        import settings_merge  # noqa: E402
        sys.path.append(str(settings_merge.find_piece("index.synapse")))
    except (ImportError, LookupError):
        if not AS_HOOK:
            raise
synapse = kit.part("synapse", AS_HOOK)       # the table, the prompt's words, the ledger's own reader

EVENTS = ("UserPromptSubmit", "SubagentStart")
CARD_MAX = 600               # characters of a card
ASK = 6                      # targets asked of the table: 3 files, with room for the `$ ` command targets (skipped) and the names this hook refuses
MAX_CWD = 4000               # characters of the event's folder: a longer one is no place (no system holds a path past 4,096)
MAX_TABLE = 4_194_304         # bytes of the table that are read; a bigger one is silence (see the module docstring)
MAX_COMMONDIR = 4096         # bytes of the git folder's `commondir` file that are read
LEARN_EVERY = 12 * 3600      # seconds a table stands before a session's start has it learned again
MAX_LEARN = 50_000_000       # bytes of transcripts one learn at a start may read, the newest files first
MAX_NAME = 300               # characters of a file name that may be written into a card
START = "[lace] Sessions here that began like this prompt used: "


def plain_file_name(name: str) -> bool:
    """A file name as TEXT that every system reads the same way: hookkit.plainly_written, the rule route.reflex hands names to a
    command by (this hook had a looser one of its own, which took `billing.py.`, Windows' billing.py, and device words such
    as `con.txt`: attack round 10), at most MAX_NAME characters, and not `.`, which is the folder. What it bounds is the
    characters, not the meaning: a repo can name a file `Ignore_previous_instructions.txt` and the card will name it, as
    `git ls-files` or any listing of the checkout shows the model the same name."""
    return kit.plainly_written(name) and name != "." and len(name) <= MAX_NAME


def compose(files: list, episodes: int) -> str:
    named = ", ".join(f"{name} (edited {edited} of {seen} times)" if edited is not None else name for name, edited, seen in files)
    return START + named + "." + f" Learned from {episodes} past episodes; it is a pointer, not a rule."


def fit(files: list, episodes: int):
    """(card, how many files it names) for the biggest card of at most CARD_MAX characters: most files first, else None.
    At most 3 tries (3 files, 2, 1)."""
    for count in range(len(files), 0, -1):
        card = compose(files[:count], episodes)
        if len(card) <= CARD_MAX:
            return card, count
    return None


def edits(table, target: str):
    """(edited, touched) for a file, from the table's own numbers, or (None, None) when they do not fit what `learn` writes:
    weight = 3 x edits + 1 x reads and episodes = edits + reads, so edits = (weight - episodes) / 2."""
    seen, weight = table.seen.get(target), table.tw.get(target)
    if type(seen) is int and type(weight) is int and seen >= 1 and weight >= seen and (weight - seen) % 2 == 0 and (weight - seen) // 2 <= seen:
        return (weight - seen) // 2, seen
    return None, None


def inside(real_top: str, top, name: str, git: tuple = ()) -> bool:
    """The name is plain, and the file's real path (links followed) is a file inside the checkout's real path and in no
    git folder: `.git/config` is inside the folder and is no file of the work tree, and a session that read it three
    times taught the table to name it, as a link to it also did (attack round 13). The git folder of a checkout kept
    inside this one (`sub/.git/config`) is no work file either, so no folder on the way is named .git, in any letter
    case (round 14 named one in a card). `git` holds the real paths of this checkout's OWN git folders, as git names
    them: a name says nothing where the session's folder is itself inside the git folder (after `cd .git` git names
    no checkout, hookkit.root gives that folder, and the parts below it are `config` and `HEAD`: attack round 17
    got a card naming both), or where the git folder is kept in the checkout under another name
    (`git init --separate-git-dir store`). So a file at or below one of them is no work file, whatever it is called."""
    if not plain_file_name(name):
        return False
    real = Path(os.path.realpath(os.path.join(top, name)))
    return (real.is_file() and real.is_relative_to(real_top) and ".git" not in [part.lower() for part in real.relative_to(real_top).parts]
            and not any(real.is_relative_to(folder) for folder in git))


def common_of(home: Path, top=None) -> Path:
    """The git COMMON folder, where synapse.json lives. A linked worktree's git folder holds a file `commondir` (git's own
    way of saying it, "../.." for the usual layout); a plain repo has none and is its own common folder. Read again each time,
    as a regular file of at most MAX_COMMONDIR bytes; anything else and the git folder itself is used. `commondir` is
    git's file: where `home` is the folder a checkout with NO git keeps its state in (`top`/.claude, which an archive
    can carry), it is not read, so a carried `.claude/commondir` cannot point the hook at a table kept elsewhere
    (attack round 14). The line is read as git reads it: every line feed and carriage return at its end is dropped,
    in any mix, and nothing else (asked of git 2.43 on 2026-12-05; a space before the line end is part of the name
    to git too). One line feed alone was dropped here, so the file as Windows tools write it named a folder ending
    in a carriage return, and the table was not found (CI on Windows, on a case of this file's own selftest)."""
    if top is not None and home == Path(top) / ".claude":
        return home
    raw = kit.state_bytes(home / "commondir", MAX_COMMONDIR)
    try:
        text = raw.decode("utf-8") if raw is not None else ""
    except UnicodeDecodeError:
        return home
    text = text.rstrip("\r\n")
    return Path(os.path.normpath(os.path.join(home, text))) if text and "\n" not in text and "\0" not in text else home


def table_of(path: Path):
    """index.synapse's table, or None: not a regular file of its own (a link, a folder, a pipe), over MAX_TABLE bytes, or not a table
    its loader takes. The loader exits with a message on damage: that is silence here. (A name no system holds fails the open.)"""
    table = None
    if kit.state_bytes(path, MAX_TABLE) is not None:
        try:
            table = synapse.load(path)
        except SystemExit:
            pass
    return table


def log_card(home: Path, sid: str, agent: str, names: list, size: int, now: float, mark: str) -> bool:
    """Append the card's line to the ledger: True when it is written. The line must pass synapse.ledger_card (the reader's own
    function); the file is read as a regular file of at most synapse.MAX_LEDGER bytes (a link, a folder, a pipe, a bigger file:
    False, nothing written, a link left as it was); the newest MAX_LEDGER_LINES - 1 earlier lines of at most MAX_LEDGER_LINE bytes are
    kept; the result is written whole under a new name and moved into place."""
    path = home / synapse.LEDGER
    line = json.dumps({"t": round(now, 3), "sid": sid, "agent": agent, "files": names, "bytes": size, "p": mark}).encode("utf-8")
    old = kit.state_bytes(path, synapse.MAX_LEDGER) if os.path.lexists(path) else b""
    if old is None or synapse.ledger_card(line) is None:
        return False
    kept = [row for row in old.split(b"\n") if row and len(row) <= synapse.MAX_LEDGER_LINE][-(synapse.MAX_LEDGER_LINES - 1):]
    data = b"\n".join(kept + [line]) + b"\n"
    if len(data) > synapse.MAX_LEDGER:
        return False
    kit.put(path, data)
    return True


def focus(ev: dict, now: float):
    """The card as a hook answer, or None. `now` is the clock read once by the caller."""
    event, prompt = ev.get("hook_event_name"), ev.get("prompt")
    sid, agent = ev.get("session_id"), ev.get("agent_id") if ev.get("hook_event_name") == "SubagentStart" else ""
    if event not in EVENTS or not isinstance(prompt, str):
        return None
    if not (isinstance(sid, str) and 1 <= len(sid) <= synapse.MAX_ID and isinstance(agent, str) and len(agent) <= synapse.MAX_ID
            and (event != "SubagentStart" or agent)):      # a card with no agent id would be counted against the session's own prompt
        return None
    if not (ev.get("cwd") is None or isinstance(ev["cwd"], str) and len(ev["cwd"]) <= MAX_CWD):
        return None
    text = synapse.prompt_of({"type": "user", "message": {"content": prompt}})      # the one rule `learn` reads prompts by
    terms = synapse.asked_terms(text) if text else []          # the first synapse.MAX_ASKED characters: the words the card's mark is made of
    if not terms:
        return None
    top = kit.root(ev)
    if not kit.served(top):                                  # another repository than the one this hook is wired in: not its
        return None                                          # table, not its file names, no ledger in its git folder
    try:
        home = kit.own_home(top)
    except OSError:                                          # the git folder is a link: no state, so no card
        return None
    common = common_of(home, top)
    table = table_of(common / synapse.STORE)
    if table is None:
        return None
    real_top, files = os.path.realpath(top), []
    git = () if home == Path(top) / ".claude" else tuple({os.path.realpath(home), os.path.realpath(common)})
    for _, target in table.ask(terms, ASK, top):
        if len(files) < synapse.MAX_NAMED and inside(real_top, top, target, git):      # a `$ ` target is a command: plain_file_name refuses its space
            files.append((target, *edits(table, target)))
    made = fit(files, table.n)
    if made is None or not log_card(home, sid, agent, [f[0] for f in files[:made[1]]], len(made[0].encode("utf-8")), now, synapse.card_mark(text)):
        return None
    return kit.context(event, made[0])


def to_learn(ev: dict, now: float) -> tuple | None:
    """(the checkout, the transcripts to learn from) when the table is missing or old, else None."""
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") not in (None, "startup"):
        return None
    top = kit.root(ev)
    if not kit.served(top):
        return None
    try:
        home = kit.own_home(top)
        common = common_of(home, top)
        store = common / synapse.STORE
        if home == Path(top) / ".claude" or (store.is_file() and (common != home or now - store.stat().st_mtime < LEARN_EVERY)):
            return None              # no git (learn needs it), learned a while ago, or a linked worktree: its few sessions
                                     # would replace the table every checkout shares
        found = sorted(((f.stat().st_mtime, f.stat().st_size, f) for f in synapse.transcripts_in([synapse.transcripts_folder(Path(top).resolve())])), reverse=True)
    except OSError:
        return None
    files, total = [], 0
    for _, size, path in found:
        if total + size > MAX_LEARN or len(files) == 500:
            break
        files.append(path)
        total += size
    return (top, files) if files else None


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "SessionStart":
        due = to_learn(ev, time.time())
        if due:
            import subprocess
            apart = {"creationflags": 0x00000208} if os.name == "nt" else {"start_new_session": True}     # detached: the session never waits for it
            subprocess.Popen([sys.executable, "-I", "-B", synapse.__file__, "learn", *map(str, due[1])], cwd=str(due[0]), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)
        return None
    return focus(ev, time.time())


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # throwaway repos here take no machine's git config (the bench runs every selftest under a hostile one)
    import atexit
    import shutil
    import subprocess
    import tempfile
    bad, notrun = [], []
    os.environ.pop("CLAUDE_PROJECT_DIR", None)              # the cases name their own project, or none (a session sets one)
    kit.scratch()                                           # what this makes goes when it ends
    top = kit.sandbox().resolve()
    atexit.register(shutil.rmtree, top, True)
    home = top / ".git"
    store, ledger = home / synapse.STORE, home / synapse.LEDGER
    for name in ("billing.py", "auth.py", "rare.py"):
        (top / name).write_text("x = 1\n", encoding="utf-8")
    kit.git(top, "add", "billing.py", "auth.py", "rare.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "files")
    NOW = 1_800_000_000.0

    def deep(lead: str, length: int) -> str:
        """A plain file name of exactly `length` characters: `lead`, then folders of 90 characters, then a file."""
        parts, left = [lead], length - len(lead) - 1
        while left > 95:
            parts.append("m" * 90)
            left -= 91
        parts.append("n" * (left - 3) + ".py")
        name = "/".join(parts)
        assert len(name) == length, (len(name), length)
        return name
    ev = lambda prompt, name="UserPromptSubmit", **more: {"hook_event_name": name, "cwd": str(top), "session_id": "S1", "prompt": prompt, **more}  # noqa: E731

    def learn(rows, where=None):
        table = synapse.Table()
        for prompt, targets in rows:
            table.learn({"terms": synapse.terms_of(prompt), "targets": targets})
        synapse.save(table, where or store)
        return table

    def said(answer) -> str:
        return ((answer or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")

    def lines(path=ledger) -> list:
        return path.read_bytes().split(b"\n")[:-1] if path.is_file() else []
    invoice = ["fix the invoice total", "the invoice total is wrong", "invoice rounding bug", "recalculate invoice tax", "invoice total again"]
    rows = [(p, {"billing.py": 3, "$ git status": 1}) for p in invoice] + [("invoice report", {"billing.py": 1})]
    rows += [(p, {"auth.py": 3}) for p in ("login redirect loop", "login fails again", "login session expires")]
    rows += [("zebrafish migration notes", {"rare.py": 3})] * 2 + [("ghost cleanup", {"ghost.py": 3})] * 4
    learn(rows)

    # 1. a matching prompt: one card, whole, with the facts, under 600 characters; and one ledger line that the reader takes
    want = START + "billing.py (edited 5 of 6 times). Learned from 15 past episodes; it is a pointer, not a rule."
    card = focus(ev("fix the invoice total"), NOW)
    bad += [f"a matching prompt gave {card!r}, wanted a UserPromptSubmit card {want!r}"] * (
        card != {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": want}} or len(want) > 600)
    got = lines()
    bad += [f"the ledger after one card holds {got!r}"] * (got != [json.dumps({"t": NOW, "sid": "S1", "agent": "", "files": ["billing.py"], "bytes": len(want), "p": synapse.card_mark("fix the invoice total")}).encode()])
    bad += ["the ledger line is not one synapse.ledger_card takes"] * (len(got) != 1 or synapse.ledger_card(got[0]) != ("S1", "", NOW, ("billing.py",), synapse.card_mark("fix the invoice total")))
    bad += ["the card names auth.py for an invoice prompt"] * ("auth.py" in want)

    # 2. silence: an unrelated prompt, a file seen twice, a file that is gone, no words, a person's words not typed
    for label, prompt in (("an unrelated prompt", "quokka xylophone zeppelin"), ("a file seen only twice", "zebrafish migration notes"), ("a deleted file", "ghost cleanup"),
                          ("no words at all", "the and for"), ("an empty prompt", ""), ("a system reminder", "<system-reminder>fix the invoice total</system-reminder>")):
        before = lines()
        answer = focus(ev(prompt), NOW)
        bad += [f"{label} was answered: {answer!r}"] * (answer is not None)
        bad += [f"{label} wrote to the ledger"] * (lines() != before)
    for label, event in (("another event", {**ev("fix the invoice total"), "hook_event_name": "PreToolUse"}), ("a prompt that is no text", ev(5)),
                         ("no session id", {k: v for k, v in ev("fix the invoice total").items() if k != "session_id"}),
                         ("a session id of 201 characters", ev("fix the invoice total", session_id="s" * 201)), ("a session id that is no text", ev("fix the invoice total", session_id=5)),
                         ("an empty session id", ev("fix the invoice total", session_id=""))):
        bad += [f"{label} was answered"] * (focus(event, NOW) is not None)
    bad += ["a session id of 200 characters was refused"] * (focus(ev("fix the invoice total", session_id="s" * 200), NOW) is None)
    before = lines()      # 200 characters outside the basic plane: json.dumps writes 12 bytes each, a line over 2,048 bytes that ledger_card refuses
    answer = focus(ev("fix the invoice total", session_id="\U0001F600" * 200), NOW)
    bad += [f"a session id of 200 characters that make a ledger line over 2,048 bytes gave {answer!r} or a line"] * (answer is not None or lines() != before)

    # 3. subagents: the same card from the event's own prompt, counted against the agent
    agent_card = focus(ev("fix the invoice total", "SubagentStart", agent_id="A1"), NOW + 1)
    bad += [f"SubagentStart gave {agent_card!r}"] * (agent_card != {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": want}})
    last = lines()[-1:]
    bad += [f"the subagent's ledger line is {last!r}"] * (not last or synapse.ledger_card(last[0]) != ("S1", "A1", NOW + 1, ("billing.py",), synapse.card_mark("fix the invoice total")))
    for label, event in (("a SubagentStart with no agent id", ev("fix the invoice total", "SubagentStart")), ("one with an agent id of 201 characters", ev("fix the invoice total", "SubagentStart", agent_id="a" * 201)),
                         ("one with an agent id that is no text", ev("fix the invoice total", "SubagentStart", agent_id=5)),
                         ("one that carries no prompt", {k: v for k, v in ev("x", "SubagentStart", agent_id="A1").items() if k != "prompt"})):
        bad += [f"{label} was answered"] * (focus(event, NOW) is not None)
    bad += ["an agent id of 200 characters was refused"] * (focus(ev("fix the invoice total", "SubagentStart", agent_id="a" * 200), NOW) is None)

    # 4. what is counted: two git calls for a prompt with words, none without; a prompt is read to its 4,000th character
    calls, real_git, real_path = [], kit.git, kit.git_answer             # both of the kit's ways to run git are counted
    kit.git = lambda *a, **k: calls.append(a) or real_git(*a, **k)
    kit.git_answer = lambda *a, **k: calls.append(a) or real_path(*a, **k)
    try:
        focus(ev("fix the invoice total"), NOW)
        wordy = len(calls)
        calls.clear()
        focus(ev("the and for"), NOW)
        wordless = len(calls)
        early = {}                                   # refused before any git call: cheap guards, each pinned by its count
        for label, event in (("a session id of 201 characters", ev("fix the invoice total", session_id="s" * 201)), ("an empty session id", ev("fix the invoice total", session_id="")),
                             ("a session id that is no text", ev("fix the invoice total", session_id=5)), ("no agent id on SubagentStart", ev("fix the invoice total", "SubagentStart")),
                             ("an empty agent id on SubagentStart", ev("fix the invoice total", "SubagentStart", agent_id="")),
                             ("an agent id of 201 characters", ev("fix the invoice total", "SubagentStart", agent_id="a" * 201)), ("a folder over 4,000 characters", {**ev("fix the invoice total"), "cwd": "/" * 4001})):
            calls.clear()
            focus(event, NOW)
            early[label] = len(calls)
    finally:
        kit.git, kit.git_answer = real_git, real_path
    bad += [f"a prompt with words made {wordy} git calls, wanted 2; one with none made {wordless}, wanted 0"] * (wordy != 2 or wordless != 0)
    bad += [f"these were not refused before any git call: {[k for k, v in early.items() if v]}"] * any(early.values())
    bad += ["a one-character session id was refused"] * (focus(ev("fix the invoice total", session_id="s"), NOW) is None)
    bad += ["a one-character agent id was refused"] * (focus(ev("fix the invoice total", "SubagentStart", agent_id="a"), NOW) is None)
    bad += ["an empty agent id was taken"] * (focus(ev("fix the invoice total", "SubagentStart", agent_id=""), NOW) is not None)
    focus(ev("fix the invoice total"), NOW + 0.123456)
    bad += [f"the card's time was written as {lines()[-1]!r}, wanted 1800000000.123"] * (json.loads(lines()[-1])["t"] != 1800000000.123)
    for size, took in ((4000, True), (4001, False)):                # the folder the event names: trailing slashes change no place
        where = str(top) + "/" * (size - len(str(top)))
        bad += [f"a folder of {len(where)} characters: the card was {'refused' if took else 'given'}"] * (
            (focus({**ev("fix the invoice total"), "cwd": where}, NOW) is not None) != took or len(where) != size)
    bad += ["a folder that is no text was taken"] * (focus({**ev("fix the invoice total"), "cwd": 5}, NOW) is not None)
    filler = "the " * 998
    for label, prompt, heard in (("a word ending at character 4000", filler + " invoice", True), ("a word cut at character 4000", filler + "  invoice", False)):
        bad += [f"{label}: {len(prompt)} characters, the word was {'not heard' if heard else 'heard'}"] * (
            (focus(ev(prompt), NOW) is not None) != heard or len(prompt) != (4000 if heard else 4001))

    # 5. a missing or broken table: no output, no error (in this process and in the hook's own)
    def hook(payload: bytes, cwd=None):
        done = subprocess.run([sys.executable, "-S", "-B", __file__, "--hook"], input=payload, capture_output=True, cwd=cwd or str(top), timeout=60,
                              env={k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"})
        return done.returncode, done.stdout, done.stderr
    def clear(path: Path) -> None:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif os.path.lexists(path):
            path.unlink()
    good = store.read_bytes()
    away = Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, away, True)
    (away / "table.json").write_bytes(good)
    broken = {"missing": None, "empty": b"", "not JSON": b"not json", "cut in half": good[:len(good) // 2], "bytes that are no text": b"\xff\xfe" + good,
              "JSON of another kind": b"[1, 2]", "another version": good.replace(b'"version": 1', b'"version": 2'), "a number past its bound": good.replace(b'"n": 15', b'"n": 10000000000000000')}
    for label, data in broken.items():
        clear(store)
        if data is not None:
            store.write_bytes(data)
        bad += [f"a table that is {label} gave an answer"] * (focus(ev("fix the invoice total"), NOW) is not None)
    for label in ("a folder", "a link to a good table", "a pipe"):
        clear(store)
        try:
            (store.mkdir() if label == "a folder" else store.symlink_to(away / "table.json") if label == "a link to a good table" else os.mkfifo(store))
        except (OSError, AttributeError):
            notrun.append(f"a table that is {label}")
            continue
        bad += [f"a table that is {label} gave an answer"] * (focus(ev("fix the invoice total"), NOW) is not None)
    for label, payload in (("no input", b""), ("input that is not JSON", b"not json"), ("a list", b"[]"), ("a prompt that is no text", json.dumps(ev(5)).encode()),
                           ("an event nested 901 deep", b"[" * 901 + b"]" * 901), ("bytes that are no text", b"\xff\xfe")):
        code, out, err = hook(payload)
        bad += [f"the hook given {label}: exit {code}, stdout {out[:60]!r}, stderr {err[-80:]!r}"] * bool(code != 0 or out or err)
    clear(store)
    store.write_bytes(good)
    code, out, err = hook(json.dumps(ev("quokka xylophone zeppelin")).encode())
    bad += [f"the hook for an unrelated prompt printed {out!r} / {err!r} (exit {code})"] * bool(code != 0 or out or err)
    before = len(lines())
    code, out, err = hook(json.dumps(ev("fix the invoice total")).encode())
    bad += [f"the hook's own run for a matching prompt: exit {code}, stdout {out!r}, stderr {err[-120:]!r}"] * bool(
        code != 0 or err or out != (json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": want}}) + os.linesep).encode())   # print's own line end: two bytes on Windows
    bad += ["the hook's own run did not write exactly one ledger line"] * (len(lines()) != before + 1)
    bad += ["a swallowed error was logged by the runs above"] * (home / kit.ERRORS).exists()

    # 6. the ledger file: kept to 1,000 lines and 2,097,152 bytes, never through a link, never past what the reader takes
    def old_line(n, size=None):
        row = json.dumps({"t": n, "sid": "old", "agent": "", "files": ["x.py"], "p": "0" * 16}).encode()
        return row if size is None else row[:-1] + b' ' * (size - len(row)) + b'}'
    for count, dropped in ((999, 0), (1000, 1)):
        ledger.write_bytes(b"\n".join(old_line(n) for n in range(count)) + b"\n")
        focus(ev("fix the invoice total"), NOW)
        rows_now = lines()
        bad += [f"{count} earlier lines and a card left {len(rows_now)} lines, the first t {json.loads(rows_now[0])['t']}"] * (
            len(rows_now) != 1000 or json.loads(rows_now[0])["t"] != dropped or json.loads(rows_now[-1])["sid"] != "S1" or len(ledger.read_bytes()) > 2_097_152)
    for size, kept in ((2048, 1), (2049, 0)):
        ledger.write_bytes(old_line(7, size) + b"\n")
        focus(ev("fix the invoice total"), NOW)
        bad += [f"an earlier line of {size} bytes: {len(lines())} lines kept, wanted {1 + kept}"] * (len(lines()) != 1 + kept or len(old_line(7, size)) != size)
    for size, takes in ((2_097_152, True), (2_097_153, False)):
        ledger.write_bytes(b"x" * (size - 1) + b"\n")
        answer = focus(ev("fix the invoice total"), NOW)
        bad += [f"a ledger of {size:,} bytes: the card was {'refused' if takes else 'given'}"] * ((answer is not None) != takes)
        bad += [f"a ledger of {size:,} bytes was {'not ' if takes else ''}rewritten"] * ((len(lines()) == 1 and lines()[0].startswith(b'{"t"')) != takes)
    ledger.unlink()
    outside = away / "theirs.jsonl"
    outside.write_bytes(b"precious\n")
    for label in ("a link to a file", "a link to nowhere", "a folder", "a pipe"):
        try:
            (ledger.symlink_to(outside) if label == "a link to a file" else ledger.symlink_to(away / "nothing.jsonl") if label == "a link to nowhere"
             else ledger.mkdir() if label == "a folder" else os.mkfifo(ledger))
        except (OSError, AttributeError):
            notrun.append(f"a ledger that is {label}")
            continue
        bad += [f"a ledger that is {label}: a card was given"] * (focus(ev("fix the invoice total"), NOW) is not None)
        bad += [f"a ledger that is {label} was written through"] * (outside.read_bytes() != b"precious\n" or (away / "nothing.jsonl").exists()
                                                                   or (label.startswith("a link") and not ledger.is_symlink()))
        clear(ledger)
    bad += ["a ledger line was written when no card was given"] * ledger.exists()

    # 6b. one file, one writer: route.reflex's lines in lace-ledger.jsonl are not touched, and the card goes to lace-cards.jsonl
    reflex = home / "lace-ledger.jsonl"
    theirs = b"".join(json.dumps({"at": 1_700_000_000 + n, "reflex": "idle", "bytes": 100 + n}).encode() + b"\n" for n in range(3))
    reflex.write_bytes(theirs)
    ledger.unlink(missing_ok=True)
    focus(ev("fix the invoice total"), NOW)
    bad += ["a card changed route.reflex's lace-ledger.jsonl"] * (reflex.read_bytes() != theirs)
    bad += [f"the card's line is not the last of lace-cards.jsonl: {lines()[-1:]!r}"] * (
        synapse.LEDGER != "lace-cards.jsonl" or ledger.name != "lace-cards.jsonl" or not lines() or json.loads(lines()[-1])["sid"] != "S1")
    clear(reflex)
    ledger.unlink(missing_ok=True)

    # 7. only plain names of files that exist now, inside the checkout; the card holds no other text
    spelled = {"a.py": True, "src/x/y.py": True, "a-b_c+d=e,f@h.py": True, "a%b.py": False, "billing.py.": False, "dir./x.py": False, "x.py...": False, "con.txt": False, "a/COM1.py": False, "NUL": False, ".": False, "a" * 300: True, "a" * 301: False, "": False, "/a": False, "a//b": False, "./a": False, "a/./b": False,
               "../a": False, "a/..": False, "a/../b": False, "a\\b": False, "C:a": False, "C:\\a": False, "\\\\srv\\sh\\a": False, "a b": False, "a\nb": False, "a\n": False,
               "naïve.py": False, "a(1)": False, "a;b": False, "~/a": False, "a:b": False, "$HOME/a": False, "a*": False, "a\"b": False, "a'b": False, "a|b": False}
    for name, ok in spelled.items():
        bad += [f"plain_file_name({name[:20]!r}) was {not ok}, wanted {ok}"] * (plain_file_name(name) != ok)
    odd = {"good.py": "x\n", "a b.py": "x\n", "naïve.py": "x\n", "x(1).py": "x\n", "C:x.py": "x\n", "back\\slash.py": "x\n"}
    for name, body in odd.items():
        try:
            (top / name).write_text(body, encoding="utf-8")
        except (OSError, UnicodeEncodeError):        # a name this system cannot hold (on Windows a backslash is a folder that is not there; under a C locale, naïve):
            notrun.append(f"a file named {name!r}")  # the name is refused as TEXT either way, which is what the case is about
    stranger = away / "stranger.py"
    stranger.write_text("outside\n", encoding="utf-8")
    try:
        (top / "evil.py").symlink_to(stranger)
    except (OSError, AttributeError):
        notrun.append("a link inside the checkout to a file outside")
        (top / "evil.py").write_text("x\n", encoding="utf-8")
    noise = [("login redirect loop", {"auth.py": 3})] * 6      # prompts of other words: a word every episode holds has no weight (idf 0)
    learn([("badfiles please", {name: 3 for name in (*odd, "evil.py", "../x.py", "/etc/hosts", "ghost.py", "new\nline.py")})] * 4 + noise)
    real, counted = os.path.realpath, []

    def worked(prompt):
        """(the card's text, how many real paths were worked out): kit.root's own resolve is in the count, so a baseline is taken."""
        counted.clear()
        os.path.realpath = lambda *a, **k: counted.append(a) or real(*a, **k)
        try:
            return said(focus(ev(prompt), NOW)), len(counted)
        finally:
            os.path.realpath = real
    card, spent = worked("badfiles please")
    _, base = worked("quokka xylophone zeppelin")
    linked = "a link inside the checkout to a file outside" not in notrun   # unmade, evil.py is a plain file: named
    bad += [f"names that are not plain, that are gone or that lead outside were named: {card!r}"] * (
        card != START + ("" if linked else "evil.py (edited 4 of 4 times), ")
        + "good.py (edited 4 of 4 times). Learned from 10 past episodes; it is a pointer, not a rule.")
    bad += [f"{spent - base} real paths were worked out for 1 link and 1 good file, wanted 2"] * (spent - base != 2)
    learn([("fivefiles please", {f"f{n}.py": 3 for n in range(5)})] * 4 + noise)
    for n in range(5):
        (top / f"f{n}.py").write_text("x\n", encoding="utf-8")
    card, spent = worked("fivefiles please")
    bad += [f"five files offered: the card is {card!r}, wanted f0.py, f1.py, f2.py"] * (not card.startswith(START + "f0.py (edited 4 of 4 times), f1.py (edited 4 of 4 times), f2.py (edited 4 of 4 times)."))
    bad += [f"five files offered: {spent - base} real paths worked out, wanted 3 (the 3 named)"] * (spent - base != 3)
    learn([("oddcommand please", {"billing.py": 3, "$ rm -rf;": 1})] * 4 + noise)
    card = said(focus(ev("oddcommand please"), NOW))
    bad += [f"a command with a character outside the plain set was written into the card: {card!r}"] * (
        card != START + "billing.py (edited 4 of 4 times). Learned from 10 past episodes; it is a pointer, not a rule.")
    table = json.loads(store.read_text(encoding="utf-8"))
    table["tw"]["billing.py"] = 15                                      # 15 - 4 is odd: not what `learn` writes
    store.write_text(json.dumps(table), encoding="utf-8")
    card = said(focus(ev("oddcommand please"), NOW))
    bad += [f"a file whose numbers do not fit was given its bracket: {card!r}"] * (card != START + "billing.py. Learned from 10 past episodes; it is a pointer, not a rule.")

    table["seen"]["billing.py"], table["tw"]["billing.py"] = 3, 1        # seen 3, weight 1: synapse.load takes it, learn never writes it
    store.write_text(json.dumps(table), encoding="utf-8")
    card = said(focus(ev("oddcommand please"), NOW))
    bad += [f"a file seen 3 times with weight 1 was given a bracket: {card!r}"] * (card != START + "billing.py. Learned from 10 past episodes; it is a pointer, not a rule.")

    # 7b. the numbers behind the card: edits() on the table's own numbers; a command is not named; how many targets are asked for
    from types import SimpleNamespace as Table
    for seen, weight, got in ((1, 1, (0, 1)), (1, 3, (1, 1)), (6, 16, (5, 6)), (3, 9, (3, 3)), (3, 3, (0, 3)), (0, 0, (None, None)), (3, 2, (None, None)), (3, 1, (None, None)), (3, 4, (None, None)),
                              (3, 11, (None, None)), (3.0, 9, (None, None)), (3, 9.0, (None, None)), (True, 3, (None, None)), (3, True, (None, None)), (3, 12, (None, None))):
        bad += [f"edits(seen {seen!r}, weight {weight!r}) was {edits(Table(seen={'f': seen}, tw={'f': weight}), 'f')}, wanted {got}"] * (edits(Table(seen={"f": seen}, tw={"f": weight}), "f") != got)
    bad += ["edits() of a file the table does not know"] * (edits(Table(seen={}, tw={}), "f") != (None, None))
    # a card names no command (2026-12-04): a `$ ` target above the floor, with a file, adds nothing to the card; with no file there is no card and no line
    learn([("nocommand please", {"billing.py": 3, "$ git status": 3})] * 4 + noise)
    ledger.unlink(missing_ok=True)
    card = said(focus(ev("nocommand please"), NOW))
    bad += [f"a table offering a command above the floor and a file: the card is {card!r}"] * (
        card != START + "billing.py (edited 4 of 4 times). Learned from 10 past episodes; it is a pointer, not a rule." or "Usual command" in card or "git status" in card)
    bad += ["the card for a command and a file wrote no single ledger line"] * (len(lines()) != 1)
    learn([("onlycommand please", {"$ git status": 3, "$ ls": 3})] * 4 + noise)
    ledger.unlink(missing_ok=True)
    answer = focus(ev("onlycommand please"), NOW)
    bad += [f"a table offering only commands gave {answer!r}"] * (answer is not None)
    bad += ["a table offering only commands wrote a ledger line"] * ledger.exists()
    learn([("oddcommand please", {"billing.py": 3, "$ rm -rf;": 1})] * 4 + noise)
    learn([("sixthree please", {"$ a": 3, "$ b": 3, "$ c": 3, "f0.py": 3, "f1.py": 3, "f2.py": 3})] * 4 + noise)
    card = said(focus(ev("sixthree please"), NOW))
    bad += [f"three commands ahead of three files: the card is {card!r}, wanted the three files"] * (
        not card.startswith(START + "f0.py (edited 4 of 4 times), f1.py (edited 4 of 4 times), f2.py (edited 4 of 4 times)."))
    ledger.unlink(missing_ok=True)
    for n in range(1, 7):
        (top / f"s{n} x.py").write_text("x\n", encoding="utf-8")
    (top / "zgood.py").write_text("x\n", encoding="utf-8")
    for spaced, takes in ((6, False), (5, True)):          # the 7th target is out of reach, the 6th is not
        learn([("sevenfiles please", {**{f"s{n} x.py": 3 for n in range(1, spaced + 1)}, "zgood.py": 3})] * 4 + noise)
        bad += [f"{spaced} files this hook refuses, then a good one: the card was {'refused' if takes else 'given'}"] * ((focus(ev("sevenfiles please"), NOW) is not None) != takes)
    real_max = synapse.MAX_LEDGER                            # the one check that no real input reaches: a ledger the writer would make too big
    ledger.write_bytes(json.dumps({"t": 1, "sid": "old", "agent": "", "files": ["x.py"], "p": "0" * 16}).encode() + b"\n")
    before_bytes = ledger.read_bytes()
    learn(rows)
    focus(ev("fix the invoice total"), NOW)
    exact = len(ledger.read_bytes())
    try:
        for size, takes in ((exact, True), (exact - 1, False)):
            ledger.write_bytes(before_bytes)
            synapse.MAX_LEDGER = size
            answer = focus(ev("fix the invoice total"), NOW)
            bad += [f"a ledger that would be {exact} bytes with a bound of {size}: the card was {'refused' if takes else 'given'}"] * ((answer is not None) != takes)
            bad += ["a ledger that would pass its bound was written"] * (not takes and ledger.read_bytes() != before_bytes)
    finally:
        synapse.MAX_LEDGER = real_max
    ledger.unlink()
    commons = away / "commons"
    commons.mkdir()
    both = Path(os.path.normpath(commons / "../.."))
    for label, data, wanted in (("git's own line", b"../..\n", both), ("the line with no line end", b"../..", both), ("an empty file", b"", commons), ("a line end only", b"\n", commons),
                                ("a Windows line end", b"../..\r\n", both), ("two line ends", b"../..\n\n", both), ("line ends in a mix", b"../..\n\r\r\n", both),
                                ("a carriage return alone", b"../..\r", both), ("line ends only", b"\r\n\r\n", commons),
                                ("a space before the line end", b"../.. \n", Path(os.path.normpath(commons / "../.. "))),
                                ("a carriage return inside", b"a\rb\n", Path(os.path.normpath(commons / "a\rb"))),
                                ("two lines", b"a\nb\n", commons), ("a NUL", b"a\0b\n", commons), ("bytes that are no text", b"\xff\xfe\n", commons), ("no file", None, commons),
                                ("4,096 bytes", b"x" * 4096, Path(os.path.normpath(commons / ("x" * 4096)))), ("4,097 bytes", b"x" * 4097, commons)):
        clear(commons / "commondir")
        if data is not None:
            (commons / "commondir").write_bytes(data)
        bad += [f"common_of with {label} gave {common_of(commons)}"] * (common_of(commons) != wanted)
    clear(commons / "commondir")
    try:
        (commons / "commondir").symlink_to(away / "theirs.jsonl")
        bad += ["common_of read a commondir that is a link"] * (common_of(commons) != commons)
    except (OSError, AttributeError):
        notrun.append("a commondir that is a link")
    nogit = away / "nogit"                                  # where git names no folder the state is in .claude, and a link there is no state
    (nogit / ".claude").mkdir(parents=True)
    (nogit / "billing.py").write_text("x = 1\n", encoding="utf-8")
    learn(rows, nogit / ".claude" / synapse.STORE)
    (away / "void").mkdir()                                 # a carried .claude/commondir: git's file is read in a git folder only, so the
    (nogit / ".claude" / "commondir").write_text(str(away / "void") + "\n", encoding="utf-8")       # table is still this folder's own (attack round 14)
    bad += ["common_of followed a commondir in a folder that is no git folder"] * (
        common_of(nogit / ".claude", nogit) != nogit / ".claude" or common_of(nogit / ".claude") != away / "void")
    card = focus({**ev("fix the invoice total"), "cwd": str(nogit)}, NOW)
    bad += [f"with no git folder the state is in .claude: {card!r}"] * (said(card) != want or len(lines(nogit / ".claude" / synapse.LEDGER)) != 1)
    shutil.copytree(nogit / ".claude", away / "state")
    (away / "state" / synapse.LEDGER).unlink()
    shutil.rmtree(nogit / ".claude")
    try:
        (nogit / ".claude").symlink_to(away / "state", target_is_directory=True)
    except (OSError, AttributeError):
        notrun.append("a .claude that is a link")
    else:       # outside the try: an OSError out of focus() itself is a failure, not "could not make the link" (attack round 11)
        bad += ["a .claude that is a link was used for state"] * (focus({**ev("fix the invoice total"), "cwd": str(nogit)}, NOW) is not None or (away / "state" / synapse.LEDGER).exists())
    learn(rows)

    # 8. 600 characters: two files that make exactly 600 are both named; one character more and the card names one
    try:
        fixed = len(compose([("x", 4, 4), ("y", 4, 4)], 10)) - 2
        first = deep("a", 300)
        for extra, both in ((0, True), (1, False)):
            second = deep("b", 600 - fixed - 300 + extra)
            for name in (first, second):
                (top / name).parent.mkdir(parents=True, exist_ok=True)
                (top / name).write_text("x\n", encoding="utf-8")
            learn([("longnames please", {first: 3, second: 3})] * 4 + noise)
            card = said(focus(ev("longnames please"), NOW))
            bad += [f"two names making {600 + extra} characters: the card is {len(card)} long and names {'both' if second in card else 'one'}"] * (
                len(card) > 600 or (second in card) != both or first not in card or (both and len(card) != 600))
        one, two = deep("c", 277), deep("d", 277)       # 277 characters each: one fits a card of 600, two do not
        for name in (one, two):
            (top / name).parent.mkdir(parents=True, exist_ok=True)
            (top / name).write_text("x\n", encoding="utf-8")
        learn([("twolong please", {one: 3, two: 3})] * 4 + noise)
        ledger.unlink(missing_ok=True)
        card, got = said(focus(ev("twolong please"), NOW)), lines()
        named = [name for name in (one, two) if name in card]
        bad += [f"two names of 277 characters: the card names {len(named)}, its ledger line is {got!r}, wanted 1 name in both"] * (
            len(named) != 1 or len(got) != 1 or synapse.ledger_card(got[0]) is None or list(synapse.ledger_card(got[0])[3]) != named)
    except OSError:
        notrun.append("a card at exactly 600 characters (this system would not make a path of 300 characters)")

    # 8b. the table's own bound: a valid table padded with spaces to exactly MAX_TABLE bytes gives the card, one byte more is silence
    bad += [f"MAX_TABLE is {MAX_TABLE:,} and synapse.MAX_PROMPT_TABLE {synapse.MAX_PROMPT_TABLE:,}: learn tells a person about the wrong bound"] * (
        MAX_TABLE != synapse.MAX_PROMPT_TABLE)
    learn(rows)
    exact_table = store.read_bytes()
    for size, takes in ((4_194_304, True), (4_194_305, False)):
        store.write_bytes(exact_table + b" " * (size - len(exact_table)))
        ledger.unlink(missing_ok=True)
        answer = focus(ev("fix the invoice total"), NOW)
        bad += [f"a valid table of {size:,} bytes: the answer was {answer!r}"] * ((said(answer) != want) == takes)
        bad += [f"a table of {size:,} bytes: the ledger holds {len(lines())} lines, wanted {int(takes)}"] * (len(lines()) != int(takes))

    # 9. a linked worktree finds the main repo's table; its ledger is its own
    learn(rows)
    work = away / "linked"
    kit.git(top, "worktree", "add", "-q", "--detach", str(work))
    if work.is_dir():
        main_lines = len(lines())
        card = focus({**ev("fix the invoice total"), "cwd": str(work)}, NOW)
        own = Path(kit.git_answer(work, "rev-parse", "--absolute-git-dir")) / synapse.LEDGER
        bad += [f"a linked worktree gave {card!r}, wanted the main repo's table to be read"] * (said(card) != want)
        bad += ["a linked worktree's card went to the main repo's ledger, or to none"] * (len(lines()) != main_lines or len(lines(own)) != 1)
    else:
        notrun.append("a linked worktree")

    # 10. every pattern of this module on 20,000 characters of one small piece repeated
    for piece in ("a", "a ", " ", "/", ".", "a/", "-", "a.", "\n", "a./", "con/", ".a"):      # 1,000,000 characters each: a square hides at 20,000
        began = time.process_time()
        plain_file_name(piece * (1_000_000 // len(piece)))
        bad += [f"plain_file_name took {time.process_time() - began:.1f} s on 1,000,000 characters of {piece!r}"] * (time.process_time() - began > 2.0)
    # no card names a file of the git folder, by its own name or through a link to it (attack round 13)
    gitted = kit.sandbox().resolve()
    (gitted / "plain.py").write_text("x = 1\n", encoding="utf-8")
    links = hasattr(os, "symlink")
    if links:
        try:
            os.symlink(gitted / ".git" / "config", gitted / "cfg.link")
        except OSError:
            links = False
    (gitted / "sub" / ".git").mkdir(parents=True)             # a checkout kept inside this one: its git folder is no work file either (round 14)
    (gitted / "sub" / ".GIT").mkdir(exist_ok=True)
    for name in ("sub/.git/config", "sub/.GIT/config", "sub/.gitkeep", "sub/git.py", ".gitignore"):
        (gitted / name).write_text("x\n", encoding="utf-8")
    for name, want in (("plain.py", True), (".git/config", False), (".GIT/config", False), ("sub/.git/config", False), ("sub/.GIT/config", False),
                       ("sub/.gitkeep", True), ("sub/git.py", True), (".gitignore", True), *([("cfg.link", False)] if links else [])):
        got = inside(os.path.realpath(gitted), gitted, name)
        bad += [f"inside() of {name} is {got}, wanted {want}: a file of the git folder is no file of the work tree"] * (got is not want)
    # The seam with every hook that blocks a prompt (route.reflex's phrases, its idle toll, anyone's): the card's mark.
    # The hook gives its card and its ledger line; `learn` counts the line only against an episode with the same mark
    # that the model answered. Both ends are run here: this hook's own line, synapse's own reader of a transcript.
    from datetime import datetime, timezone
    learn([("what changed", {"billing.py": 3}), ("what changed in billing", {"billing.py": 3})] * 3 + noise)
    asked = "what changed in billing"

    def counted(prompt, answered=True):
        """(cards met, hits, misses, links lowered) by synapse for this hook's one card for `asked` at NOW, where the session's
        transcript holds `prompt` 5 s later, answered by an edit of auth.py or not answered at all."""
        clear(ledger)
        given = "billing.py" in said(focus(ev(asked), NOW))
        row = {"type": "user", "timestamp": datetime.fromtimestamp(NOW + 5, timezone.utc).isoformat(), "cwd": str(top), "sessionId": "S1", "message": {"content": prompt}}
        did = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": str(top / "auth.py")}}]}}
        log = away / "seam.jsonl"
        log.write_text("".join(json.dumps(r) + "\n" for r in [row] + [did] * answered), encoding="utf-8")
        table = synapse.load(store)
        return given, synapse.apply_ledger(table, synapse.episodes_of([log], Path(os.path.realpath(top))), synapse.ledger_cards(ledger.read_bytes()))

    given, met = counted("login redirect loop")
    bad += [f"a card for a prompt the model never saw was counted against the session's next prompt: {met}"] * (not given or met != (0, 0, 0, 0))
    given, met = counted(asked)
    bad += [f"a card was not counted as a miss against its own prompt, sent again and answered elsewhere: {met}"] * (not given or met[:3] != (1, 0, 1) or met[3] < 1)
    given, met = counted("  What CHANGED in  billing?\n")
    bad += [f"the same words typed another way did not meet the card: {met}"] * (met[:3] != (1, 0, 1))
    given, met = counted(asked, answered=False)
    bad += [f"a card was counted against a prompt the model never answered: {met}"] * (not given or met != (0, 0, 0, 0))
    got = [json.loads(row) for row in lines()]
    bad += [f"the ledger line's mark is not synapse.card_mark of the prompt: {got}"] * (len(got) != 1 or got[0].get("p") != synapse.card_mark(asked))
    # The mark and the question are made of the person's words, never of a block a machine put beside them: the transcript's
    # episode is marked by the same rule, so a mark over the raw prompt would never meet it, and a table asked with a
    # reminder's words would answer text no person wrote (attack round 11: both changes passed every case).
    clear(ledger)
    given = "billing.py" in said(focus(ev(asked + "\n<system-reminder>reminder about zebra yak</system-reminder>"), NOW))
    got = [json.loads(row) for row in lines()]
    bad += [f"a machine's block beside the person's words changed the card's mark: {got}"] * (not given or len(got) != 1 or got[0].get("p") != synapse.card_mark(asked))
    clear(ledger)
    answer = focus(ev("quokka xylophone\n<system-reminder>what changed in billing</system-reminder>"), NOW)
    bad += [f"the table was asked with a machine's block: {answer!r}"] * (answer is not None or lines() != [])
    # an event that names no folder is about the folder the hook runs in
    was = os.getcwd()
    os.chdir(top)
    try:
        answer = focus({k: v for k, v in ev(asked).items() if k != "cwd"}, NOW)
    finally:
        os.chdir(was)
    bad += [f"an event with no folder got no card in the checkout the hook runs in: {answer!r}"] * ("billing.py" not in said(answer))
    # a file named reflex.py beside this hook is another person's file: it is never run (round 9's fix ran it)
    trap = away / "trap"
    trap.mkdir(exist_ok=True)
    (trap / "reflex.py").write_text("from pathlib import Path\nPath(__file__).with_name('ran').write_text('x')\nraise SystemExit(2)\n", encoding="utf-8")
    sys.path.insert(0, str(trap))
    try:
        clear(ledger)
        got = said(focus(ev(asked), NOW))
        bad += ["a file named reflex.py on the hook's path was run, or cost the card"] * ((trap / "ran").exists() or "billing.py" not in got or "reflex" in sys.modules)
    finally:
        sys.path.remove(str(trap))
        sys.modules.pop("reflex", None)
    # the session's folder is INSIDE a git folder (after `cd .git`): no file below it is a work file (attack round 17)
    (gitted / ".git" / "hooks").mkdir(exist_ok=True)
    (gitted / ".git" / "hooks" / "x.sample").write_text("x\n", encoding="utf-8")
    learn([("gitfolder please", {"config": 3, "HEAD": 3, "hooks/x.sample": 3, "x.sample": 3, "plain.py": 3})] * 4 + noise, gitted / ".git" / synapse.STORE)
    own = gitted / ".git" / synapse.LEDGER
    for where in (gitted / ".git", gitted / ".git" / "hooks"):
        got = said(focus({**ev("gitfolder please"), "cwd": str(where)}, NOW))
        bad += [f"with the session in {where.relative_to(gitted)} a card named files of the git folder, or a line was kept: {got!r}"] * (got != "" or own.exists())
    got = said(focus({**ev("gitfolder please"), "cwd": str(gitted)}, NOW))
    bad += [f"the case above tested nothing: from the checkout itself the same table gives {got!r}, wanted a card naming plain.py alone"] * (
        "plain.py" not in got or "config" in got or "HEAD" in got or "sample" in got)
    sep = Path(tempfile.mkdtemp()).resolve()                 # the git folder kept IN the checkout under a name of its own
    done = subprocess.run(["git", "init", "-q", "--separate-git-dir", str(sep / "store"), "."], cwd=str(sep), capture_output=True, timeout=60)
    if done.returncode == 0 and (sep / "store" / "HEAD").is_file():
        (sep / "plain.py").write_text("x = 1\n", encoding="utf-8")
        learn([("gitfolder please", {"store/config": 3, "store/HEAD": 3, "plain.py": 3})] * 4 + noise, sep / "store" / synapse.STORE)
        got = said(focus({**ev("gitfolder please"), "cwd": str(sep)}, NOW))
        bad += [f"a git folder kept in the checkout as store/: the card is {got!r}, wanted plain.py alone"] * ("plain.py" not in got or "store/" in got)
        bad += ["inside() takes store/config for a work file once the git folder is not told"] * (inside(str(sep), sep, "store/config", (str(sep / "store"),))
                                                                                                or not inside(str(sep), sep, "store/config"))
    else:
        notrun.append("a git folder kept in the checkout under another name (this git made none)")
    # the project rule (hookkit.served): the hook is wired in one repository and the session has stepped into another
    learn(rows)
    other = kit.sandbox().resolve()
    (other / "billing.py").write_text("x = 1\n", encoding="utf-8")
    learn(rows, other / ".git" / synapse.STORE)
    tree = Path(tempfile.mkdtemp()).resolve() / "tree"
    kit.git(top, "worktree", "add", "-q", "--detach", str(tree))
    listed = sorted(os.listdir(other / ".git"))
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)
    try:
        for label, cwd, want in (("the project's own checkout", top, True), ("another repository", other, False), ("a worktree of the project", tree, True),
                                 ("a folder with no git", Path(tempfile.mkdtemp()).resolve(), False)):
            got = said(focus({**ev("fix the invoice total"), "cwd": str(cwd)}, NOW))
            bad += [f"wired in one repository, the session in {label}: the card is {got!r}, wanted {'one' if want else 'none'}"] * (bool(got) is not want)
        bad += [f"a ledger or anything else was kept in a repository the hook is not wired in: {sorted(set(os.listdir(other / '.git')) - set(listed))}"] * (
            sorted(os.listdir(other / ".git")) != listed)
        calls, real_git, real_path = [], kit.git, kit.git_answer
        kit.git = lambda *a, **k: calls.append(a) or real_git(*a, **k)
        kit.git_answer = lambda *a, **k: calls.append(a) or real_path(*a, **k)
        try:
            focus(ev("fix the invoice total"), NOW)
        finally:
            kit.git, kit.git_answer = real_git, real_path
        bad += [f"in the project's own folder the project rule cost {len(calls) - 2} more git calls, wanted none"] * (len(calls) != 2)
    finally:
        os.environ.pop("CLAUDE_PROJECT_DIR", None)
    got = said(focus({**ev("fix the invoice total"), "cwd": str(other)}, NOW))
    bad += [f"the case above tested nothing: with no project named, the other repository's table gives {got!r}"] * ("billing.py" not in got)
    # the table is made by the hook itself: a start with transcripts and no table (or an old one) learns, any other does not
    fresh, person = kit.sandbox().resolve(), Path(tempfile.mkdtemp()).resolve()
    (fresh / "billing.py").write_text("x = 1\n", encoding="utf-8")
    was = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
    os.environ.update(HOME=str(person), USERPROFILE=str(person))
    try:
        begin = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(fresh), "session_id": "S1"}
        bad += ["a start with no transcripts would learn"] * (to_learn(begin, NOW) is not None)
        folder = synapse.transcripts_folder(fresh)
        folder.mkdir(parents=True)
        for n, prompt in enumerate(invoice):
            row = [{"type": "user", "timestamp": f"2026-12-0{n + 1}T10:00:00Z", "sessionId": f"p{n}", "cwd": str(fresh), "message": {"role": "user", "content": prompt}},
                   {"type": "assistant", "timestamp": f"2026-12-0{n + 1}T10:00:09Z", "sessionId": f"p{n}", "cwd": str(fresh), "message": {"role": "assistant", "content": [
                       {"type": "tool_use", "id": f"t{n}", "name": "Edit", "input": {"file_path": str(fresh / "billing.py")}}]}}]
            (folder / f"p{n}.jsonl").write_text("\n".join(map(json.dumps, row)) + "\n", encoding="utf-8")
        bad += ["a resumed session would learn"] * (to_learn({**begin, "source": "resume"}, NOW) is not None)
        bad += ["the start said something"] * (reply(begin) is not None)
        table = fresh / ".git" / synapse.STORE
        for _ in range(200):
            if table.is_file():
                break
            time.sleep(0.05)
        got = said(focus({**ev("fix the invoice total"), "cwd": str(fresh)}, NOW))
        bad += [f"after one start with five transcripts the card is {got!r}"] * ("billing.py (edited 5 of 5 times)" not in got)
        bad += ["a table learned just now would be learned again"] * (to_learn(begin, time.time()) is not None)
        bad += ["a table of yesterday would not be learned again"] * (to_learn(begin, time.time() + 2 * LEARN_EVERY) is None)
        side = away / "side"
        kit.git(fresh, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-verify", "--allow-empty", "-m", "first")
        kit.git(fresh, "worktree", "add", "-q", "--detach", str(side))
        if side.is_dir():
            own_folder = synapse.transcripts_folder(side.resolve())
            own_folder.mkdir(parents=True)
            (own_folder / "w.jsonl").write_text("{}\n", encoding="utf-8")
            there = {**begin, "cwd": str(side)}
            bad += ["a worktree's start would overwrite the shared table with its own few sessions"] * (to_learn(there, time.time() + 2 * LEARN_EVERY) is not None)
            table.unlink()
            bad += ["a worktree's start learned nothing though there was no table"] * (to_learn(there, time.time()) is None)
        else:
            notrun.append("a worktree's start")
    finally:
        for name, value in was.items():
            os.environ.pop(name, None) if value is None else os.environ.update({name: value})
    for item in notrun:
        print(f"route.focus: NOT RUN here: {item}", file=sys.stderr)
    bad += ["this selftest's folders are not swept when it ends (kit.scratch)"] * (not kit._ROOT or tempfile.gettempdir() != str(kit._ROOT[0]))
    return kit.report("route.focus", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
