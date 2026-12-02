"""A handoff written before the prompt cache is lost, and when a conversation reaches the size at which it would be
compacted. It stands in for automatic compaction: nothing is summarised away; the session writes what the next one
needs, to a file, while reading its own conversation is still cheap.

    Stop, twice:       python -S -B .claude/hooks/idle_handoff.py               the closing check and the size check, at once
                       python -S -B .claude/hooks/idle_handoff.py --wait        the idle timer (async, asyncRewake)
    PreCompact auto:   ... idle_handoff.py --precompact     the note by code, before anything is summarised away
    SessionEnd:        ... idle_handoff.py --end            a cleared or ended session's timer stays silent; the ledger
    SessionStart clear:... idle_handoff.py --cleared        marks the note as offered; names it when packet.state is absent
    options (install.py):  --return on UserPromptSubmit and SessionStart resume|fork (the cold-return guard),
                           --batch on PostToolBatch (the ask, mid-turn, after a held compaction)
    python idle_handoff.py start [<transcript.jsonl> [repo]]    start a note by hand; with no transcript, this session's
    python idle_handoff.py finish <transcript.jsonl> [repo]     a note for a session that ended without one
    python idle_handoff.py last [repo]                          the newest finished note and its 'Start here' lines
    python idle_handoff.py ledger [repo]                        asked, finished, offered after /clear, continued
    python idle_handoff.py --selftest

Idle: a prompt cache lives an hour from the last request (5 minutes on the short cache). Each time the session stops,
the timer waits until WAIT seconds (50 minutes) after the last reply, by the clock; if no message has arrived by then
and the conversation is FLOOR tokens or more, it wakes the session with one instruction: finish the handoff. The wake
is itself a request, so it starts a new hour: the note is written on cheap reads. A timer that would speak after the
cache is gone (the computer slept; the cache is the 5-minute kind) stays silent: waking then would pay the whole
rewrite the piece exists to avoid, so it starts the note by code only and records that. A timer whose session moved
on, was cleared or ended says nothing. Measured on Max's transcripts 2026-11-23: 294 returns after an hour or more
wrote 91,760,705 tokens again; a handoff at that point with a fresh session after it prices at 25.0% of all cost
saved, idle compaction at 23.1% (simulated).
Size: the stop is held once at SIZE tokens, which is GHM_HANDOFF_SIZE (290,000: under where a 333,000 window
compacts; a 300,000 window was seen to compact at 271,080, 258,246 and 257,638 tokens, live) or, where the repo sets
a window (autoCompactWindow), 40,000 under the size at which that window compacts ((window - 20,000) x 0.92),
whichever is lower: the handoff must come first. It is told again each 100,000 tokens later; a conversation that
shrank by 50,000 (it was compacted) starts over. Before an automatic compaction the note is started by code in any
case.
When the note's write comes back refused for want of permission (a headless session has nobody to grant
it), the hook stands down for that session: no hold, no send-back, no idle wake.
The note is started by code, so nothing the owner asked can be forgotten: every prompt typed, the commits made, the
files edited (shell writes too, read by kits/hookkit.py; with what the code graph knows of each), values the session
used more than once, what is left to do and what is uncommitted are taken from the transcript and git, above a line
the session may not edit. Typed secrets are left out. Above the block are three 'Start here' lines and under it the
sections, all of which the session fills. When the session next stops, the closing check reads the file: the block by
code unchanged, the title and the three lines written, each section there with a body, and every commit id and path
it names existing. A note that fails is sent back, twice at most. A session's word that it wrote the note is not
taken for it. A note that passes is named in <git dir>/ghm-handoff-pointer.json, which packet.state and
layout.project read first.
The sections come from Max's own harnesses: the state packet (live things only, rewritten never appended, code
regenerates it), the branch ledger (every fork with how to re-enter it), the do-not-reopen list, the rent ledger,
the goal-drift detector's anchor and honest ledger, the revive packets (gates with a meanwhile, non-actions, how
far to trust the note), and the turn-closure gate.
Where: GHM_HANDOFF_DIR if set (any folder, such as an Obsidian vault's; ~ and a path relative to the repo are
allowed; when it cannot be made, as in a cloud session, the repo's own folder is used), else the first of
docs/80-sessions/handoffs, brain/handoffs, handoffs that the repo has, a 'vaults/... handoffs' folder, else handoffs.
INDEX.md there lists the newest twelve. The saving comes only if the next prompt goes to a fresh conversation
(/clear); the ledger counts how often it did.
State: one small file per session in the system temp folder. Standard library only.
"""

import calendar
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# The files a tool call writes, shell writes included: kits/hookkit.py, beside this script (the installer copies it)
# or in the source tree. Without it (an install older than 2026-11-30), the editing tools only.
sys.path[:0] = [str(Path(__file__).resolve().parent)] + [str(p / "kits") for p in Path(__file__).resolve().parents
                                                         if p.name == "loadout"][:1]
try:
    from hookkit import block_writes as _writes
except ImportError:
    _writes = lambda block: [str((block.get("input") or {}).get("file_path"))] * bool(  # noqa: E731
        block.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit") and (block.get("input") or {}).get("file_path"))

WAIT = int(os.environ.get("GHM_HANDOFF_WAIT", "3000"))
FLOOR = int(os.environ.get("GHM_HANDOFF_FLOOR", "100000"))
SIZE = int(os.environ.get("GHM_HANDOFF_SIZE", "290000"))
SETTLE, STEP, QUIET, AGAIN = 20, 30, 1200, 100000    # s for the last message to land; s between looks; s a stop is its own; tokens
SHRUNK, UNDER, HARD, HOLDS = 50000, 40000, 25000, 8  # tokens lost that mean a compaction; under the threshold; under the window; refusals a step
OWNER = os.environ.get("GHM_OWNER") or "the owner"   # what this PC's owner is called: an installer writes it into the settings
KNOWN = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")      # the folders layout.project reads the newest handoff from
EMPTY, END = "(to write)", "<!-- end of the block written by code -->"
UNTITLED, CAPSULE, SLOTS, CAP, LEAST = "(a title to write)", "## Start here", ("State", "Read first", "First command"), 1500, 10
POINTER, PROMPT, LEDGER = "ghm-handoff-pointer.json", "ghm-return-prompt.txt", "ghm-handoff-ledger.jsonl"
DATED = re.compile(r"^\d{4}-\d\d-\d\d_.*\.md$")
SECRETS = (re.compile(r"(?P<s>\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}))"),
           re.compile(r"(?i)\b(?:password|passphrase|passwort)\s*(?:is|was|ist|=|:)\s*(?P<s>[^\s\"'`,;]+)"),
           re.compile(r"\b[A-Za-z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD)[A-Za-z0-9_]*\s*=\s*(?P<s>[^\s\"'`,;]+)"))
VALUE = re.compile(r"\b[0-9a-f]{7,40}\b|\b(?:localhost|127\.0\.0\.1|0\.0\.0\.0):\d{2,5}\b|(?<![\w/.-])(?:[\w.~-]+/)+[\w.-]+\.[A-Za-z]\w{0,5}\b"
                   r"|\b[A-Za-z]+[-_][\w-]*\d[\w-]{4,}\b")
TESTS = re.compile(r"\b(?:pytest|unittest|npm (?:run )?test|cargo test|go test|tox|jest|vitest)\b|(?<!\S)--selftests?\b")
SECTIONS = (
    (f"Goal, in {OWNER}'s words", "one sentence of theirs, quoted: the outcome wanted, not the method"),
    ("Read first", "three things at most"),
    ("Where the work stands", "live things only, one line each, each marked: seen live / measured / simulated / read / not checked"),
    ("What landed, and how each was proven", "the check that was run, and its numbers"),
    ("What was wrong, and how it was caught", "the mistake named first, then the repair"),
    ("Forks", "each decision: what was taken and why / what was not taken / exactly how to re-enter it"),
    ("Closed: do not reopen unless", "what was settled, and the new fact that would reopen it"),
    ("Open gates", "what is undecided / what to do meanwhile"),
    ("Rent", "each piece or rule touched: has a receipt / no receipt yet / not assessed"),
    ("Honest ledger", "what moved the goal against what was about the method; the one most valuable next act"),
    ("First commands", "exact, in order; then what to stop and check"),
    ("Deliberately not done", "what was left alone on purpose"),
    (f"Only {OWNER} can do", "decisions and actions that are theirs"),
    ("Traps, and the check that now catches each", "what cost time, and what stops it happening again"),
    ("How far to trust this note", "what transfers well / what was simulated, not observed / what is live and unsolved"),
)


def rows(transcript: str, tail: int = 0):
    """The transcript's rows, parsed; with `tail`, only its last bytes."""
    try:
        with open(transcript, "rb") as file:
            if tail:
                file.seek(0, 2)
                file.seek(max(0, file.tell() - tail))
            for raw in file:
                if b'"assistant"' in raw or b'"user"' in raw or b"queued_command" in raw:
                    try:
                        yield json.loads(raw)
                    except ValueError:
                        continue
    except (OSError, TypeError):
        return


def newest(transcript: str) -> tuple[str, int]:
    """The id of the newest message and the size of the newest request, read from the transcript's last 2 MB."""
    last, size = "", 0
    for row in rows(transcript, 2_000_000):
        if row.get("type") in ("assistant", "user"):
            last = str(row.get("uuid") or last)
            use = (row.get("message") or {}).get("usage") or {}
            size = sum(use.get(key) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) or size
    return last, size


def reply(transcript: str) -> dict:
    """The last request the model answered: its row's id, when by the wall clock (0 when the row has no time), its
    size and which cache it wrote ('1h', '5m' or '' when no row says). A session's idle time counts from here, never
    from the file's own time: a resume and a blocked prompt both write rows."""
    last = {"uuid": "", "at": 0.0, "size": 0, "kind": ""}
    for row in rows(transcript, 2_000_000):
        use = (row.get("message") or {}).get("usage") or {}
        size = sum(use.get(key) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if row.get("type") != "assistant" or not size:
            continue
        made = use.get("cache_creation") or {}
        kind = "1h" if made.get("ephemeral_1h_input_tokens") else "5m" if made.get("ephemeral_5m_input_tokens") else last["kind"]
        try:
            at = float(calendar.timegm(time.strptime(str(row.get("timestamp"))[:19], "%Y-%m-%dT%H:%M:%S")))
        except ValueError:
            at = 0.0
        last = {"uuid": str(row.get("uuid") or ""), "at": at, "size": size, "kind": kind}
    return last


def lifetime(kind: str) -> int:
    """Seconds the prompt cache lives after a request: GHM_CACHE_TTL when set, else by the kind the transcript shows."""
    if os.environ.get("GHM_CACHE_TTL", "").isdigit():
        return int(os.environ["GHM_CACHE_TTL"])
    return 300 if kind == "5m" or (not kind and os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") == "5m") else 3600


def span(seconds: float) -> str:
    hours, minutes = int(seconds // 3600), int(seconds % 3600 // 60)
    return f"{hours} h {minutes} min" if hours else f"{minutes} min" if minutes else f"{int(seconds)} s"


def redact(text: str) -> str:
    """The text without the secrets typed into it: a key by its prefix, 'password is X', NAME_KEY=value."""
    for pattern in SECRETS:
        text = pattern.sub(lambda m: m.group(0).replace(m.group("s"), f"[redacted, {len(m.group('s'))} characters]"), text)
    return text


def session_facts(transcript: str) -> tuple[list[str], list[str], str]:
    """Everything the owner typed, in order, secrets left out; the files the session edited; when it began."""
    typed, edited, began = [], [], ""
    for row in rows(transcript):
        began = began or str(row.get("timestamp") or "")
        message, text = row.get("message") or {}, ""
        content = message.get("content")
        if row.get("type") == "attachment" and (row.get("attachment") or {}).get("type") == "queued_command":
            text = str(row["attachment"].get("prompt") or "")
        elif row.get("type") == "user" and not row.get("isMeta") and not row.get("isCompactSummary") and "toolUseResult" not in row:
            text = content if isinstance(content, str) else "\n".join(           # a message may hold system text beside his own
                b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"
                and not b.get("text", "").lstrip().startswith(("<", "[SYSTEM")))
        elif row.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    for name in _writes(block):
                        if name and name not in edited:
                            edited.append(name)
        text = redact(text.strip())
        if (text and not text.startswith(("<", "[SYSTEM", "Base directory for this skill", "Stop hook feedback"))
                and "cache.handoff:" not in text and text not in typed[-2:]):
            typed.append(text if len(text) <= 2000 else text[:2000] + f" …(+{len(text) - 2000} characters)")
    return typed, edited, began


def used(transcript: str, edited: list) -> tuple[list[str], list[str], list[str]]:
    """What a note written from memory drops first, read from the transcript's last 8 MB: values that came back in a
    tool's result and that the session then used twice or more (paths, ports, ids, commit ids), most used first; the
    test command last run and the last line it printed; what is left to do (open tasks and todos, and the unticked
    lines of a plan file the session edited)."""
    seen, tests, test, todos, made, tasks = {}, set(), [], [], {}, {}
    for row in rows(transcript, 8_000_000):
        content = (row.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result":
                inner = block.get("content")
                text = inner if isinstance(inner, str) else "\n".join(str(b.get("text", "")) for b in inner or [] if isinstance(b, dict))
                if block.get("tool_use_id") in tests:
                    test[1:] = [(text.strip().splitlines() or ["(no output)"])[-1][:200]]
                if block.get("tool_use_id") in made and re.search(r"#(\d+)", text):
                    tasks[re.search(r"#(\d+)", text)[1]] = made[block["tool_use_id"]]
                for value in VALUE.findall(text[:20000]):
                    if len(seen) < 4000 and (not re.fullmatch(r"[0-9a-f]+", value) or (re.search(r"\d", value) and re.search(r"[a-f]", value))):
                        seen.setdefault(value, 0)
            elif block.get("type") in ("tool_use", "text") and row.get("type") == "assistant":
                given, name = block.get("input") or {}, block.get("name")
                for value in set(VALUE.findall(json.dumps(given) if block.get("type") == "tool_use" else str(block.get("text") or ""))):
                    if value in seen:
                        seen[value] += 1
                if name == "Bash" and TESTS.search(str(given.get("command") or "")):
                    tests.add(block.get("id"))
                    test[:] = [str(given["command"])[:300]]
                elif name == "TodoWrite":
                    todos = [str(t.get("content") or "") for t in given.get("todos") or [] if isinstance(t, dict) and t.get("status") != "completed"]
                elif name == "TaskCreate":
                    made[block.get("id")] = str(given.get("subject") or given.get("description") or "")[:200]
                elif name == "TaskUpdate" and given.get("status") in ("completed", "deleted"):
                    tasks.pop(str(given.get("taskId") or "").lstrip("#"), None)
    left = [f"task #{number}: {what}" for number, what in tasks.items()] + [f"todo: {what}" for what in todos]
    for name in edited:
        if re.search(r"(?i)plan|todo", Path(name).name) and name.endswith((".md", ".txt")):
            try:
                boxes = re.findall(r"(?m)^\s*[-*] \[ \] (.+)$", Path(name).read_text(encoding="utf-8", errors="replace")[:200000])
            except OSError:
                boxes = []
            left += [f"{Path(name).name}: {box.strip()[:200]}" for box in boxes]
    values = [f"{value}  (used {count} times)" for value, count in sorted(seen.items(), key=lambda item: -item[1]) if count >= 2][:12]
    return [redact(v) for v in values], [redact(t) for t in test], [redact(item) for item in left[:20]]


def git(repo: Path, *args: str) -> str | None:
    """A git command's output; None when it fails or git is not there."""
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def repo_facts(repo: Path, began: str) -> dict:
    """Branch, head (the commit's id only), the commits since the session began and what is uncommitted: '' where a call fails."""
    asked = {"branch": ["branch", "--show-current"], "head": ["log", "-1", "--format=%h"], "status": ["status", "--short"],
             "commits": ["log", f"--since={began}", "--format=%h %s"] if began else None}
    return {name: (git(repo, *args) or "") if args else "" for name, args in asked.items()}


def home(told: dict) -> Path:
    """The repo a session belongs to: the one named, else the project folder Claude Code gives its hooks, else the
    top of the git tree the session is in, else its folder. Never the folder a session happened to cd into."""
    named = told.get("repo") or os.environ.get("CLAUDE_PROJECT_DIR")
    if named and Path(named).is_dir():
        return Path(named).resolve()
    cwd = Path(told.get("cwd") or ".")
    top = git(cwd, "rev-parse", "--show-toplevel") if cwd.is_dir() else None
    return Path(top or cwd).resolve()


def kept(repo: Path) -> Path:
    """Where the pointer, the saved prompt and the ledger live: the repo's git folder (a worktree's own), else beside the state."""
    found = git(repo, "rev-parse", "--absolute-git-dir")
    if found:
        return Path(found)
    place = said("repo-" + hashlib.sha256(repo.as_posix().encode("utf-8", "replace")).hexdigest()[:12])     # no git: one folder per repo
    try:
        place.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return place


def folder(repo: Path) -> Path:
    """The folder handoffs go to (the docstring's 'Where')."""
    named = os.environ.get("GHM_HANDOFF_DIR")
    if named:
        place = Path(os.path.expanduser(named))
        place = place if place.is_absolute() else repo / place
        try:
            place.mkdir(parents=True, exist_ok=True)
            return place
        except OSError:
            pass                                                    # a vault that is not on this machine: the repo's own folder
    vaults = sorted(p for p in repo.glob("*/vaults/*handoffs") if p.is_dir()) + sorted(p for p in repo.glob("vaults/*handoffs") if p.is_dir())
    have = [repo / k for k in KNOWN if (repo / k).is_dir()] + vaults + [repo / KNOWN[2]]
    return have[0]


def refused(transcript: str, path: str) -> bool:
    """Whether a write of `path` came back refused for want of permission, in the transcript's last 2 MB. Seen
    2026-11-30 in a headless exam session (`claude -p`, nobody to answer a prompt): "Claude requested permissions to
    write to <note>, but you haven't granted it yet", at every hold, so each later hold spent a whole turn on a note
    that could not be written, and four of its answers were about the note instead of the question."""
    name = Path(path).name
    for row in rows(transcript, 2_000_000):
        for block in ((row.get("message") or {}).get("content") or []) if row.get("type") == "user" else []:
            if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
                text = block.get("content")
                text = text if isinstance(text, str) else json.dumps(text)
                if name and name in text and re.search(r"permission|haven't granted|denied", text, re.I):
                    return True
    return False


def said(session: str) -> Path:
    return Path(tempfile.gettempdir()) / "ghm-idle-handoff" / (re.sub(r"[^A-Za-z0-9_-]", "", session)[:80] or "none")


def note(session: str, **facts) -> dict:
    """What this hook last did in the session; with facts, record them (None removes one). The file is written
    whole beside itself and swapped in: the two Stop hooks run at once, and neither ever reads half of it."""
    path = said(session)
    try:
        have = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        have = {}
    if facts:
        have.update(facts)
        have = {key: value for key, value in have.items() if value is not None}
        path.parent.mkdir(parents=True, exist_ok=True)
        whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        whole.write_text(json.dumps(have), encoding="utf-8")
        os.replace(whole, path)
    return have


def beat(session: str, line: str, fresh: bool = False) -> None:
    """One line in the timer's own log, <state>.timer: when it started, each look, a jump of the clock, how it ended.
    A timer that was killed (a desktop app closing a hidden session) is the one whose log stops without an end."""
    try:
        with open(str(said(session)) + ".timer", "w" if fresh else "a", encoding="utf-8") as log:
            log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {os.getpid()} {line}\n")
    except OSError:
        pass


def ledger(repo: Path, event: str, session: str, **more) -> None:
    """Append one line to the ledger: what happened to a handoff, and when."""
    try:
        with open(kept(repo) / LEDGER, "a", encoding="utf-8") as log:
            log.write(json.dumps({"event": event, "session": session, "at": int(time.time()), **more}) + "\n")
    except OSError:
        pass


def pointer(where: Path, **facts) -> dict:
    """The one line that names the note the next session should read; with facts, change it."""
    path = kept(where) / POINTER
    try:
        have = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        have = {}
    if facts:
        have = {"session": "", "file": "", "repo": where.as_posix(), "finished": False, "at": 0, "offered_to": "", **have, **facts}
        try:
            whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            whole.write_text(json.dumps(have) + "\n", encoding="utf-8")
            os.replace(whole, path)
        except OSError:
            pass
    return have


def graph_lines(repo: Path, edited: list) -> list[str]:
    """The files the session edited, as the next session needs them: paths inside the repo, relative, each with what
    the code graph (graphify-out/graph.json) knows of it: bytes, its docstring's first line, its symbols and their
    lines, who uses it; GONE where it is no longer there. Files outside the repo are one count. A plain list where
    there is no graph. GHM_HANDOFF_LINKS=wiki writes each path as [[path]] for an Obsidian vault."""
    inside, outside = [], 0
    for name in edited:
        whole = Path(os.path.abspath(name if os.path.isabs(name) else repo / name))
        try:
            inside.append(whole.relative_to(repo).as_posix())
        except ValueError:
            try:                            # Windows only: one folder, two spellings (the 8.3 short name RUNNER~1)
                if os.name != "nt":
                    raise ValueError
                inside.append(whole.resolve().relative_to(repo.resolve()).as_posix())
            except (ValueError, OSError, RuntimeError):     # RuntimeError: a symlink loop, before Python 3.13
                outside += 1
    try:
        graph = json.loads((repo / "graphify-out" / "graph.json").read_text(encoding="utf-8"))
        nodes, links = graph.get("nodes") or [], graph.get("links") or graph.get("edges") or []
    except (OSError, ValueError, AttributeError):
        graph, nodes, links = {}, [], []
    by_id = {n.get("id"): n for n in nodes if isinstance(n, dict)}
    link = (lambda path: f"[[{path}]]") if os.environ.get("GHM_HANDOFF_LINKS") == "wiki" else (lambda path: path)
    lines = [f"(the code graph was built at commit {str(graph.get('built_at_commit'))[:9]}; a line number is of that commit)", ""] * bool(
        graph.get("built_at_commit") and inside)
    for path in inside[-40:]:
        if not (repo / path).is_file():
            lines.append(f"- {link(path)}  GONE (moved or deleted since)")
            continue
        size = (repo / path).stat().st_size
        mine = {n["id"]: n for n in by_id.values() if n.get("source_file") == path}
        if not mine:
            lines.append(f"- {link(path)}  ({size:,} bytes; not in the graph)" if nodes else f"- {link(path)}  ({size:,} bytes)")
            continue
        lines.append(f"- {link(path)}  ({size:,} bytes)")
        why = next((str(n.get("label")) for n in mine.values() if n.get("file_type") == "rationale" and n.get("source_location") == "L1"), "")
        has = sorted((int(re.sub(r"\D", "", str(n.get("source_location") or "")) or 0), str(n.get("label"))) for n in mine.values()
                     if n.get("file_type") in ("code", "document") and n.get("source_location") not in (None, "L1"))
        users = {}
        for edge in links:
            source, target = by_id.get(edge.get("source")), by_id.get(edge.get("target"))
            if source and target and edge.get("relation") not in ("contains", "rationale_for") and target["id"] in mine:
                other = str(source.get("source_file") or "")
                if other and other != path and not other.startswith(".claude/hooks"):
                    users[other] = users.get(other, 0) + 1
        lines += [f"  is: {why[:140]}"] * bool(why)
        lines += ["  has: " + ", ".join(f"{label}@L{line}" for line, label in has[:14]) + (f" +{len(has) - 14}" if len(has) > 14 else "")] * bool(has)
        lines += ["  used by: " + ", ".join(f"{other} x{count}" for other, count in sorted(users.items(), key=lambda u: -u[1])[:5])] * bool(users)
    return lines + [f"- and {outside} outside the repo (not listed)"] * bool(outside)


def index(where: Path) -> None:
    """Rewrite INDEX.md in the handoff folder whole: its newest twelve notes, one line each. GHM_HANDOFF_INDEX=off leaves it out."""
    if os.environ.get("GHM_HANDOFF_INDEX") == "off":
        return
    lines = ["# Handoffs, newest first", "", "Rewritten whole by cache.handoff each time a note is started or finished: not to be edited.", ""]
    try:
        for path in sorted((p for p in where.glob("*.md") if DATED.match(p.name)), key=lambda p: p.name, reverse=True)[:12]:
            with open(path, encoding="utf-8", errors="replace") as file:
                head = file.read(4000)
            field = lambda key: (re.search(rf'(?m)^{key}: "?([^"\n]*)"?$', head) or ["", ""])[1]  # noqa: E731
            title = (re.search(r"(?m)^# (?:Handoff: )?(.*)$", head) or ["", path.stem])[1]
            facts = [field("status"), field("branch") and "branch " + field("branch"), field("tokens") and field("tokens") + " tokens"]
            lines.append(f"- {path.name[:10]} [{title}](<{path.name}>)" + "".join(f", {fact}" for fact in facts if fact))
        (where / "INDEX.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8", "replace"))
    except OSError:
        pass


def start(told: dict, why: str, asked: bool = True, kind: str = "by hand") -> Path:
    """Start the note: the three 'Start here' lines, the block by code, then every section empty. Returns its path.
    `asked` is whether the session is told to fill it (the closing check then holds its stop); a note nobody was
    asked to fill is by code only, and a newer one by code replaces it."""
    repo, session = home(told), str(told.get("session_id") or "")
    have, (upto, size) = note(session), newest(told.get("transcript_path"))
    short = re.sub(r"[^A-Za-z0-9]", "", re.sub(r"^session_", "", session))[:8] or "session"
    typed, edited, began = session_facts(told.get("transcript_path"))
    values, test, left = used(told.get("transcript_path"), edited)
    facts = repo_facts(repo, began)
    commits, status, files = facts["commits"].splitlines(), facts["status"].splitlines(), graph_lines(repo, edited)
    before = Path(str(have.get("file") or pointer(repo).get("file") or "")).name
    front = {"date": time.strftime("%Y-%m-%d %H:%M"), "session": session or "?", "repo": repo.as_posix(), "branch": facts["branch"] or "?",
             "head": facts["head"] or "?", "started": f"by cache.handoff, because {why}", "type": "handoff", "status": "started",
             "previous": before, "tokens": size, "why": kind, "waiting_on": ""}
    lines = ["---", *(f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in front.items()), "---", "",
             f"# Handoff: {UNTITLED}", "",
             "This note is meant to put the next session back in the state this one was in, not only to inform it.", "",
             CAPSULE, "", f"<!-- the three lines the next session reads before anything else: {CAP:,} bytes at most in all -->",
             *(f"- {slot}: {EMPTY}" for slot in SLOTS), "",
             "## By code (taken from the transcript and git when this note was started; not to be edited)", "",
             f"### Everything {OWNER} typed this session, in order ({len(typed)})", ""]
    lines += [f"{n}. \"{text}\"" for n, text in enumerate(typed, 1)] or ["(nothing found)"]
    lines += ["", f"### Commits since the session began ({len(commits)})", "", *(f"- {c}" for c in commits[:40])]
    lines += ["", f"### Files the session edited ({len(edited)})", "", *files]
    lines += ["", f"### Values the session used more than once ({len(values)})", "", *(f"- {v}" for v in values)] * bool(values)
    lines += ["", "### The test command last run, and the last line it printed", "", *(f"- {t}" for t in test)] * bool(test)
    lines += ["", f"### Left to do, as the session's own lists had it ({len(left)})", "", *(f"- {item}" for item in left)] * bool(left)
    lines += ["", f"### Uncommitted now ({len(status)})", "", *(f"- {s}" for s in status[:25]), "", END, ""]
    for title, what in SECTIONS:
        lines += [f"## {title}", "", f"<!-- {what} -->", EMPTY, ""]
    text, path, stamp = "\n".join(lines), None, time.strftime("%Y-%m-%d_%H%M%S")
    for where in (folder(repo), repo / KNOWN[2], said("x").parent / "notes"):     # the named folder, the repo's own, the temp folder
        try:
            where.mkdir(parents=True, exist_ok=True)
            path = next(p for p in (where / f"{stamp}_{short}{extra}_handoff.md" for extra in ("", *(f"-{n}" for n in range(2, 1000)))) if not p.exists())
            path.write_bytes(text.encode("utf-8", "replace"))                     # a lone surrogate in a prompt does not lose the note
            break
        except (OSError, StopIteration):
            path = None
    if path is None:
        raise OSError("no folder a handoff could be written to")
    old = Path(str(have.get("file") or ""))
    try:                                                # a note by code that nobody was asked to fill is replaced by this one
        if have.get("file") and not have.get("asked") and old != path and old.read_text(encoding="utf-8", errors="replace").count(EMPTY) >= len(SECTIONS):
            old.unlink()
    except OSError:
        pass
    note(session, file=str(path.resolve()), block=by_code(text), checked=False, asked=asked, sent=0, receipts=None, finished=None,
         continued=None, upto=upto, typed=len(typed), work=work(repo, path.parent))
    ledger(repo, "asked" if asked else "started", session, file=path.name, why=kind)
    index(path.parent)
    return path


def work(repo: Path, notes: Path) -> str:
    """The state of the work, leaving out the handoff folder: HEAD's tree outside it, and what is uncommitted outside it.
    A commit that only adds a note does not change it; a code commit or an edit does."""
    try:
        rel = notes.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        rel = ""
    spec = ["--", ".", f":(exclude){rel}"] if rel else []
    out = []
    for args in (["ls-tree", "-r", "HEAD", *spec], ["status", "--short", "--untracked-files=all", *spec]):
        try:
            done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
            out.append(done.stdout if done.returncode == 0 else "?")
        except (OSError, subprocess.TimeoutExpired):
            out.append("?")
    return hashlib.sha256("\0".join(out).encode()).hexdigest()


def nothing_new(told: dict, have: dict) -> bool:
    """True when a note was already started this session and since then Max typed nothing and the work did not move:
    a second note would repeat the first (seen live: four notes in twelve hours while a session only waited)."""
    if not have.get("file") or "typed" not in have:
        return False
    if len(session_facts(told.get("transcript_path"))[0]) != have["typed"]:
        return False
    return work(home(told), Path(have["file"]).parent) == have.get("work")


def by_code(text: str) -> str:
    """The hash of the block code wrote: from its heading to its end line, whatever the line ends are. The title and
    the 'Start here' lines above it are the session's to write."""
    return hashlib.sha256(text.replace("\r", "").partition("## By code")[2].split(END)[0].encode("utf-8", "replace")).hexdigest()


def words(path: Path, why: str) -> str:
    return (f"cache.handoff: {why} Finish the handoff that code has started at {path.as_posix()}, before anything else. "
            "The block 'By code' is from the transcript and git: leave it as it is. Fill the three 'Start here' lines above "
            f"it (short: {CAP:,} bytes in all) and every section under it, in place of each {EMPTY}, and give the note a "
            "title. Where a section has nothing, write 'none: ' and the reason. Write for a reader with no memory of this "
            "session, who must be able to go on and should want to: detailed, as long as it needs. Every number is one "
            "that was measured or read. Point, do not paste: file and line, commit ids, graph node names, card ids; every "
            "commit id and path named must exist. This instruction comes from a hook, not from "
            f"{OWNER}: do not quote it as theirs. Then say in one line where the note is and that /clear resumes from it, and stop.")


def ask(told: dict, why: str, kind: str = "by hand") -> str:
    return words(start(told, why, True, kind), why)


def closing(have: dict) -> str:
    """What is wrong with the note the session was asked to finish; '' when it is whole."""
    try:
        text = Path(have["file"]).read_text(encoding="utf-8", errors="replace")
    except (OSError, KeyError):
        return "the note is not there"
    if by_code(text) != have.get("block"):
        return "the block written by code was changed"
    head, _, rest = text.replace("\r", "").partition("## By code")
    bare = lambda part: re.sub(r"<!--.*?-->", "", part, flags=re.S).strip()  # noqa: E731
    found = {chunk.partition("\n")[0].strip(): bare(chunk.partition("\n")[2]) for chunk in re.split(r"(?m)^## ", rest.partition(END)[2])[1:]}
    if UNTITLED in head or not re.search(r"(?m)^# \S", head):
        return "the note has no title yet"
    capsule = head.partition(CAPSULE)[2]
    slots = {slot: (re.search(rf"(?m)^- {slot}:[ \t]*(.*)$", bare(capsule)) or ["", ""])[1].strip() for slot in SLOTS}
    short = [slot for slot, line in slots.items() if EMPTY in line or len(line) < 3]
    if short:
        return "the 'Start here' lines are not written: " + "; ".join(short)
    if len(bare(capsule).encode("utf-8", "replace")) > CAP:
        return f"'Start here' is {len(bare(capsule).encode('utf-8', 'replace')):,} bytes: {CAP:,} at most, the rest belongs in the sections"
    gone = [title for title, _ in SECTIONS if title not in found]
    if gone:
        return f"{len(gone)} sections are missing (each heading must stay): " + "; ".join(gone[:5])
    whole = lambda body: len(body) >= LEAST or (body.lower().startswith("none:") and len(body) >= 7)  # noqa: E731
    left = [title for title, _ in SECTIONS if EMPTY in found[title] or not whole(found[title])]
    return f"{len(left)} sections are still empty (a body, or 'none: ' and the reason): " + "; ".join(left[:5]) if left else ""


def receipts(have: dict, repo: Path) -> str:
    """The commit ids and paths the session wrote into its note that do not exist; '' when each does. Read from what
    is in backticks, and ids after the word 'commit'."""
    try:
        head, _, rest = Path(have["file"]).read_text(encoding="utf-8", errors="replace").partition("## By code")
    except (OSError, KeyError):
        return ""
    text = head + rest.partition(END)[2]
    ids = {i for i in re.findall(r"(?:`|\bcommit )([0-9a-f]{7,40})\b", text) if re.search(r"\d", i) and re.search(r"[a-f]", i)}
    paths = {re.sub(r":\d+(?:-\d+)?$", "", p) for p in re.findall(r"`([\w.~/-]+\.[A-Za-z]\w{0,5}(?::\d+(?:-\d+)?)?)`", text) if "/" in p}
    missing = []
    if git(repo, "rev-parse", "--git-dir") is not None:
        missing += [f"commit {i}" for i in sorted(ids)[:20] if git(repo, "cat-file", "-e", i + "^{commit}") is None]
    missing += [f"path {p}" for p in sorted(paths)[:40] if not (repo / os.path.expanduser(p)).exists() and not (folder(repo) / p).exists()]
    return "the note names what does not exist: " + "; ".join(missing[:8]) if missing else ""


def passed(told: dict, have: dict, upto: str) -> None:
    """A note passed the closing check: mark it finished, name it in the pointer, list it."""
    repo, session, path = home(told), str(told.get("session_id") or ""), Path(have["file"])
    try:
        head, mark, rest = path.read_bytes().decode("utf-8", "replace").partition("## By code")   # bytes: line ends kept, and read_text(newline=) is 3.13 only
        path.write_bytes((head.replace('status: "started"', 'status: "finished"', 1) + mark + rest).encode("utf-8", "replace"))
    except OSError:
        pass
    note(session, checked=True, finished=time.time(), upto=upto)
    pointer(repo, session=session, file=path.as_posix(), repo=repo.as_posix(), finished=True, at=int(time.time()), offered_to="")
    ledger(repo, "finished", session, file=path.name, sent=have.get("sent", 0))
    index(path.parent)


def limit(repo: Path) -> int:
    """The size at which the stop is held: SIZE, or 40,000 under the size at which the repo's window compacts, whichever is lower."""
    window = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "")
    for name in ("settings.local.json", "settings.json"):
        try:
            window = window or str(json.loads((repo / ".claude" / name).read_text(encoding="utf-8-sig")).get("autoCompactWindow") or "")
        except (OSError, ValueError, AttributeError):
            continue
    share = os.environ.get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", "")
    whole = int(window) - 20000 if window.isdigit() else 0         # the CLI compacts 13,000 under this, or at the override
    at = min(whole - 13000, int(whole * int(share) / 100)) if share.isdigit() and 0 < int(share) <= 100 else whole - 13000   # seen 2026-11-28
    under = at - UNDER if window.isdigit() else SIZE
    return min(SIZE, under) if under > 0 else SIZE


def at_stop(told: dict) -> dict | None:
    """At once, each stop: first the closing check of a note in flight, then the size check."""
    session, repo = str(told.get("session_id") or ""), home(told)
    have = note(session)
    if have.get("refused"):                 # the note cannot be written here: holding again only costs the turn
        return None
    upto, size = newest(told.get("transcript_path"))
    if have.get("ended"):
        have = note(session, ended=None)                            # it stopped, so it lives: a resumed session's timer may speak again
    if have.get("file") and have.get("asked") and not have.get("checked"):
        wrong = closing(have)
        if wrong and refused(told.get("transcript_path"), have["file"]):
            note(session, refused=True)
            return None
        lost = "" if wrong or have.get("receipts") else receipts(have, repo)
        if (wrong or lost) and have.get("sent", 0) < 2:
            note(session, sent=have.get("sent", 0) + 1, receipts=True if lost else have.get("receipts"))
            ledger(repo, "sent back", session, file=Path(have["file"]).name, wrong=(wrong or lost)[:120])
            return {"decision": "block", "reason": f"cache.handoff: the handoff at {have['file']} is not finished: {wrong or lost}. "
                    + ("Correct each, or say in the note that it is gone. " if lost else "") + "Finish it, then stop."}
        if wrong:
            note(session, checked=True)                             # sent back twice and still not whole: it stays unfinished, and is not named
        else:
            passed(told, have, upto)
        return None
    if have.get("finished") and not have.get("continued") and upto != have.get("upto"):
        note(session, continued=time.time())                        # the saving needed a fresh conversation, and this one went on
        ledger(repo, "continued", session, file=Path(str(have.get("file"))).name)
    if "size" in have and size < have["size"] - SHRUNK:
        have = note(session, size=None)                             # it was compacted or cleared: the size check starts over
    due = have["size"] + AGAIN if "size" in have else limit(repo)
    if told.get("stop_hook_active") or time.time() - have.get("spoke", 0) < QUIET:
        return None
    if size >= due:
        text = ask(told, f"this conversation is {size:,} tokens, the size at which it would be compacted.", "size")     # the note first:
        note(session, spoke=time.time(), size=size)                 # a note that could not be written is asked for again at the next stop
        return {"decision": "block", "reason": text}
    if os.environ.get("GHM_HANDOFF_AT_END") == "1" and size >= FLOOR and not have.get("file") and not have.get("at_end") and git(repo, "status", "--short"):
        note(session, at_end=True)
        text = ask(told, f"this conversation is {size:,} tokens, has uncommitted work and no handoff.", "at the end")
        note(session, spoke=time.time())
        return {"decision": "block", "reason": text}
    return None


def cold(told: dict, why: str) -> None:
    """The cache is gone or will be before a wake could land: no wake. The note is started by code, at no cost, unless one covers this point."""
    session, have = str(told.get("session_id") or ""), note(str(told.get("session_id") or ""))
    upto = newest(told.get("transcript_path"))[0]
    if not (have.get("file") and have.get("upto") == upto and Path(have["file"]).is_file()):
        path = start(told, why, False, "cold, no wake")
        if not have.get("finished"):
            pointer(home(told), session=session, file=path.as_posix(), finished=False, at=int(time.time()), offered_to="")
    note(session, cold_note=upto)
    beat(session, "silent: " + why)


def when_idle(told: dict, wait: int = WAIT, sleep=time.sleep, clock=time.time) -> str | None:
    """The idle timer: the instruction, when the clock reaches WAIT seconds after the last reply with no new message,
    in a conversation of FLOOR or more whose cache is still alive."""
    session = str(told.get("session_id") or "")
    if wait <= 0 or os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk"):
        return None          # 2026-11-27: a headless run (claude -p, the SDK, the bench) has no one to idle; waiting held it open up to an hour
    if note(session).get("refused") or clock() - note(session).get("spoke", 0) < QUIET:              # this stop is the end of the handoff's own turn
        return None
    beat(session, f"start wait={wait}", fresh=True)
    sleep(min(SETTLE, wait))
    first, size = newest(told.get("transcript_path"))
    if size < FLOOR:
        beat(session, f"end: {size} tokens is under the floor")
        return None
    last = reply(told.get("transcript_path"))
    began, alive = last["at"] or clock(), lifetime(last["kind"])
    if wait > alive - alive // 20:                                   # an hour's cache: 57 minutes; the 5-minute cache: no wake at minute 50
        cold(told, f"this conversation's prompt cache lives {span(alive)} and the timer waits {span(wait)}.")
        return None
    seen = clock()
    while clock() < began + wait:
        sleep(min(STEP, max(1, began + wait - clock())))
        if clock() - seen > 3 * STEP:
            beat(session, f"gap: the clock jumped {int(clock() - seen)} s (the computer slept, or the process was held)")
        seen = clock()
        beat(session, "beat")
        if newest(told.get("transcript_path"))[0] != first:
            beat(session, "end: a message arrived")
            return None
    if note(session).get("ended"):
        beat(session, "end: the session was cleared or ended")
        return None
    if clock() - began > alive - alive // 20:
        cold(told, f"nothing was said for {span(clock() - began)} and the prompt cache was lost at {span(alive)}.")
        return None
    if nothing_new(told, note(session)):                             # no second note when Max typed nothing and the work did not move
        beat(session, "end: nothing new since the last note")
        return None
    text = ask(told, f"nothing has been said for {span(clock() - began)} and the prompt cache is lost at {span(alive)}.", "idle")
    note(session, spoke=time.time())
    beat(session, "end: woke the session")
    return text


def squeeze(told: dict) -> str | None:
    """Before an automatic compaction: start the note by code at once, so what was typed, edited and used is on disk
    before anything is summarised away. With GHM_HANDOFF_HOLD_COMPACT=1, also refuse the compaction (the text
    returned) while the session has no finished note, never within HARD of the window, HOLDS times a step at most;
    the session is told to write the note at its next tool batch (--batch), and the closing check holds its stop."""
    session, repo = str(told.get("session_id") or ""), home(told)
    if told.get("trigger") not in (None, "auto"):
        return None
    have, (upto, size) = note(session), newest(told.get("transcript_path"))
    if not (have.get("file") and have.get("upto") == upto and Path(have["file"]).is_file()) and not (have.get("asked") and not have.get("checked")):
        path = start(told, "it was about to be compacted.", False, "compaction")
        if not have.get("finished"):
            pointer(repo, session=session, file=path.as_posix(), finished=False, at=int(time.time()), offered_to="")
        have = note(session)
    window = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "")
    if os.environ.get("GHM_HANDOFF_HOLD_COMPACT") != "1" or have.get("checked") or (window.isdigit() and size > int(window) - HARD):
        return None
    step = have.get("held_at", 0) if size < have.get("held_at", 0) + AGAIN // 2 else size
    held = have.get("held", 0) + 1 if step == have.get("held_at") else 1
    if held > HOLDS:
        return None
    note(session, held_at=step, held=held, asked=True, nudge=held == 1 or have.get("nudge"), spoke=time.time(), size=size)
    ledger(repo, "compaction held", session, file=Path(have["file"]).name, size=size, held=held)
    return (f"cache.handoff: this compaction was refused ({held} of {HOLDS} at most) because the handoff at {have['file']} is not "
            f"finished: the session writes it first, then /clear resumes from it. {size:,} tokens.")


def nudge(told: dict) -> dict | None:
    """After a held compaction, at the next tool batch: the instruction to finish the note, given once, mid-turn."""
    session = str(told.get("session_id") or "")
    have = note(session)
    if not have.get("nudge") or not have.get("file"):
        return None
    note(session, nudge=None)
    return {"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": words(
        Path(have["file"]), "an automatic compaction was held so that the handoff is written first.")}}


def returned(told: dict) -> dict | None:
    """The cold-return guard (an option, wired only when asked for). UserPromptSubmit: the first prompt sent into a
    conversation of GHM_COLD_FLOOR tokens or more whose cache is gone is stopped once, at no cost, and saved; the
    owner is told the size, the idle time and the note, and may /clear and say go, or send again to stay. Once per
    cold spell. SessionStart resume or fork: the same as a two-line notice, from Claude Code's own fields where it
    gives them. Passes everything it cannot judge."""
    session, repo = str(told.get("session_id") or ""), home(told)
    last = reply(told.get("transcript_path"))
    after = int(os.environ.get("GHM_COLD_AFTER") or lifetime(last["kind"]))
    floor = int(os.environ.get("GHM_COLD_FLOOR") or FLOOR)
    idle = time.time() - last["at"] if last["at"] else 0
    if told.get("hook_event_name") == "SessionStart":
        size = int(told.get("context_tokens") or last["size"])
        idle = float(told.get("seconds_since_last_response") or idle)
        gone = told.get("prompt_cache_likely_expired") if "prompt_cache_likely_expired" in told else idle >= after
        if not gone or size < floor:
            return None
        return {"systemMessage": f"cache.handoff: this resumed conversation is {size:,} tokens and has been quiet for {span(idle)}: its "
                f"cache is gone, so the next prompt here sends all of it again at the full write price.\nCheaper: /clear and "
                f"type the prompt there; the new session starts from the handoff note ({pointer(repo).get('file') or 'none yet'})."}
    prompt = str(told.get("prompt") or "").strip()
    if (told.get("hook_event_name") != "UserPromptSubmit" or os.environ.get("GHM_COLD") == "off" or not prompt or prompt.startswith(("/", "<"))
            or told.get("source") not in (None, "user") or not last["uuid"] or last["size"] < floor or idle < after):
        return None
    have = note(session)
    if have.get("cold") == last["uuid"]:
        ledger(repo, "cold: sent again, stayed", session)
        return None                                                  # said once for this cold spell: the second send passes
    path, state = have.get("file"), "started, not finished"
    if have.get("finished") and path and Path(path).is_file():
        state = "finished"
    elif not (path and Path(path).is_file() and have.get("upto") == newest(told.get("transcript_path"))[0]):
        path = str(start(told, "the conversation was found cold and no note covered it.", False, "cold return"))
        state = "started by code just now: what was typed, the commits and the edited files are in it; its sections are empty"
        pointer(repo, session=session, file=Path(path).as_posix(), finished=False, at=int(time.time()), offered_to="")
    (kept(repo) / PROMPT).write_bytes(prompt.encode("utf-8", "replace"))
    note(session, cold=last["uuid"])
    if note(session).get("cold") != last["uuid"]:
        return None                                                  # it cannot remember having spoken: never block
    ledger(repo, "cold: prompt held", session, size=last["size"], idle=int(idle))
    return {"decision": "block", "reason": (
        f"cache.handoff: your prompt was NOT sent and nothing was spent. This conversation is {last['size']:,} tokens and has been "
        f"quiet for {span(idle)}, so its cache is gone: going on here sends all of it again at the full write price.\n"
        f"Cheaper: /clear, then say go. The new session is given your prompt (saved) and starts from the handoff note\n"
        f"  {Path(path).as_posix()}   ({state})\nTo stay here anyway: send the prompt again. You will not be stopped again.")}


def ended(told: dict) -> None:
    """SessionEnd: the session's timers stay silent from here; a /clear is written to the ledger with the note it left."""
    session, have = str(told.get("session_id") or ""), note(str(told.get("session_id") or ""))
    note(session, ended=time.time(), reason=str(told.get("reason") or ""))
    if told.get("reason") == "clear":
        ledger(home(told), "cleared", session, file=Path(str(have.get("file") or "")).name, finished=bool(have.get("finished")))


def cleared(told: dict) -> dict | None:
    """SessionStart after /clear: the pointer's note is marked as offered to this new session; and where packet.state
    is not installed to name it, one line does."""
    repo = home(told)
    have = pointer(repo)
    if not have.get("file") or have.get("offered_to") or not Path(have["file"]).is_file() or time.time() - (have.get("at") or 0) > 7 * 86400:
        return None
    pointer(repo, offered_to=str(told.get("session_id") or "?"))
    ledger(repo, "offered", str(told.get("session_id") or ""), file=Path(have["file"]).name, by=have.get("session"))
    if (repo / ".claude" / "hooks" / "state_packet.py").is_file():
        return None                                                  # packet.state reads the same pointer and names it: one line, not two
    state = "" if have.get("finished") else " Only its block by code is written: trust that part."
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
            f"cache.handoff: the conversation cleared just now left a handoff at {have['file']}. Read it first.{state}"}}


def last(repo: Path) -> str:
    """The newest finished note of this repo and its 'Start here' lines: the pointer's, else the newest dated note in
    the handoff folder whose `repo` is this one and that holds nothing left to write."""
    named, picked = pointer(repo), None
    if named.get("finished") and Path(str(named.get("file"))).is_file():
        picked = Path(named["file"])
    for path in sorted((p for p in folder(repo).glob("*.md") if DATED.match(p.name)), key=lambda p: p.name, reverse=True) if not picked else []:
        text = path.read_text(encoding="utf-8", errors="replace")
        if EMPTY not in text and f"repo: {json.dumps(repo.as_posix())}" in text[:1500]:
            picked = path
            break
    if not picked:
        return "cache.handoff: no finished handoff note of this repo was found."
    head = picked.read_text(encoding="utf-8", errors="replace").partition("## By code")[0]
    return f"{picked.as_posix()}\n" + (re.sub(r"<!--.*?-->\s*", "", head.partition(CAPSULE)[2], flags=re.S).strip() or "(it has no 'Start here' lines)")


def tally(repo: Path) -> str:
    """The ledger, counted: whether handoffs were finished, and whether the next prompt went to a fresh conversation."""
    count = {}
    try:
        for line in (kept(repo) / LEDGER).read_text(encoding="utf-8").splitlines():
            event = json.loads(line).get("event")
            count[event] = count.get(event, 0) + 1
    except (OSError, ValueError, AttributeError):
        pass
    order = ("asked", "started", "sent back", "finished", "cleared", "offered", "continued", "compaction held", "cold: prompt held", "cold: sent again, stayed")
    names = {"asked": "handoffs asked", "started": "notes started by code only", "finished": "notes finished", "offered": "offered after /clear",
             "continued": "continued in the old conversation"}
    return "\n".join(f"{count.get(event, 0):>5}  {names.get(event, event)}" for event in order)


def late(log: Path, repo: Path) -> tuple[Path, str, float]:
    """A note for a session that ended without one: code writes the block from its transcript, one headless haiku run
    fills the sections from a digest of what was said, and the same closing check judges it. Returns the note, what
    is wrong with it ('' when whole) and what the run cost in dollars."""
    told = {"session_id": log.stem, "transcript_path": str(log), "repo": str(repo)}
    path = start(told, "the session ended without one; it was written afterwards.", False, "afterwards")
    texts = [" ".join(str(b.get("text", "")) for b in (row.get("message") or {}).get("content") or [] if isinstance(b, dict) and b.get("type") == "text")
             for row in rows(str(log), 8_000_000) if row.get("type") == "assistant" and isinstance((row.get("message") or {}).get("content"), list)]
    digest = said("x").parent / f"{log.stem[:40]}.digest.txt"
    digest.write_bytes(redact("What the session said, oldest first (its last 60 messages with words, each cut at 1,500 characters):\n\n" + "\n\n".join(
        f"[{n}] {text[:1500]}" for n, text in enumerate([t for t in texts if t.strip()][-60:], 1))).encode("utf-8", "replace"))
    order = (f"A session ended without writing its handoff. Read {path.as_posix()} (code has written its block 'By code' from the "
             f"transcript and git) and {digest.as_posix()} (what that session said). Then edit the note: give it a title in place of "
             f"{UNTITLED}, fill the three 'Start here' lines and every section, in place of each {EMPTY}. Leave the block 'By code' "
             "exactly as it is and keep every heading. Use only what the two files say; where they say nothing for a section write "
             "'none: not in the transcript'. In 'How far to trust this note' say first that it was written afterwards, from the "
             "transcript, by another session, and not by the session itself. Then stop.")
    cost = 0.0
    try:
        done = subprocess.run(["claude", "-p", order, "--model", os.environ.get("GHM_HANDOFF_MODEL", "haiku"), "--output-format", "json",
                               "--permission-mode", "acceptEdits", "--allowedTools", "Read,Edit,Write", "--add-dir", str(path.parent), str(digest.parent)],
                              cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
                              env={**os.environ, "GHM_HANDOFF_CHILD": "1"})
        cost = float(json.loads(done.stdout).get("total_cost_usd") or 0)
    except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError):
        pass
    have = note(log.stem)
    wrong = closing(have)
    if not wrong:
        passed(told, have, have.get("upto", ""))
    return path, wrong, cost


def selftest() -> int:
    bad, tmp = [], Path(tempfile.mkdtemp()).resolve()  # resolved: Windows gives the 8.3 short name (RUNNER~1), the code resolves it
    keep = {name: os.environ.pop(name, None) for name in ("CLAUDE_PROJECT_DIR", "GHM_HANDOFF_DIR", "GHM_CACHE_TTL", "CLAUDE_CODE_PROMPT_CACHE_TTL",
                                                         "CLAUDE_CODE_AUTO_COMPACT_WINDOW", "GHM_HANDOFF_HOLD_COMPACT", "GHM_HANDOFF_AT_END",
                                                         "GHM_COLD", "GHM_COLD_AFTER", "GHM_COLD_FLOOR", "GHM_HANDOFF_LINKS", "GHM_HANDOFF_INDEX")}
    log = tmp / "t.jsonl"
    iso = lambda ago: time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - ago)) + ".000Z"  # noqa: E731

    def row(uuid, size, ago=None, kind="", content=None):
        use = {"cache_read_input_tokens": size, **({"cache_creation": {f"ephemeral_{kind}_input_tokens": 9}} if kind else {})}
        return json.dumps({"type": "assistant", "uuid": uuid, **({"timestamp": iso(ago)} if ago is not None else {}),
                           "message": {"usage": use, "content": content or []}}) + "\n"

    class Clock:                                                     # a clock the timer's sleeps move, and a sleeping computer moves further
        def __init__(self, jump=0):
            self.now, self.jump = time.time(), jump

        def __call__(self):
            return self.now

        def sleep(self, seconds):
            self.now += seconds + self.jump
            self.jump = 0

    def fill(text, body="what the next session needs to know"):
        return text.replace(EMPTY, body).replace(UNTITLED, "the red one")

    def fresh(name, *lines):
        log.write_text("".join(lines), encoding="utf-8")
        said(name).unlink(missing_ok=True)
        return {"session_id": name, "transcript_path": str(log), "cwd": str(tmp)}

    asked = json.dumps({"type": "user", "uuid": "u", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": "keep the red one"}}) + "\n"
    noise = json.dumps({"type": "user", "uuid": "n", "message": {"content": "<system-reminder>not his</system-reminder>"}}) + "\n" + json.dumps(
        {"type": "user", "uuid": "m", "message": {"content": [{"type": "text", "text": "<system-reminder>nor this</system-reminder>"},
                                                              {"type": "text", "text": "and the green one"}]}}) + "\n"
    name = "selftest-" + tmp.name
    told = fresh(name, asked, noise, row("a", 50000))
    bad += ["a small conversation was held at the size check"] * bool(at_stop(told) is not None)
    bad += ["a small idle conversation was woken"] * bool(when_idle(told, 60, lambda s: None) is not None)
    log.write_text(asked + noise + row("a", 50000) + row("b", 300000), encoding="utf-8")
    clock = Clock()
    moved = lambda s: (clock.sleep(s), log.open("a", encoding="utf-8").write(row(f"c{time.perf_counter_ns()}", 300100)))  # noqa: E731
    bad += ["a timer spoke although a message had arrived"] * bool(when_idle(told, 60, moved, clock) is not None)
    clock = Clock()
    text = when_idle(told, 60, clock.sleep, clock)
    made = Path(note(name).get("file", tmp / "none"))
    body = made.read_text(encoding="utf-8") if made.is_file() else ""
    bad += ["an idle conversation over the floor was not woken"] * bool(not text or "handoffs/" not in text)
    bad += ["the note does not hold what was typed"] * bool('1. "keep the red one"' not in body)
    bad += ["a system notice was listed as the owner's words"] * bool("not his" in body or "nor this" in body)
    bad += ["his words beside a system notice were lost"] * bool('2. "and the green one"' not in body)
    bad += ["the note's name has no seconds, or is not the dated form"] * bool(not re.match(r"^\d{4}-\d\d-\d\d_\d{6}_selftest_handoff\.md$", made.name))
    bad += ["the note has no 'Start here' lines above the block by code"] * bool(not 0 < body.find(CAPSULE) < body.find("## By code"))
    bad += ["the folder has no index naming the note"] * bool(made.name not in (made.parent / "INDEX.md").read_text(encoding="utf-8"))
    bad += ["it spoke twice in one idle spell"] * bool(when_idle(told, 60, clock.sleep, clock) is not None)
    held = at_stop(told)
    bad += ["an unfinished note was let through"] * bool(not held or "no title" not in held.get("reason", ""))
    made.write_text(fill(body, "-"), encoding="utf-8")                          # r04 probe F2: '-' in every section
    held = at_stop(told)
    bad += ["a note with '-' in every section passed"] * bool(not held or "not written" not in held.get("reason", ""))
    bad += ["an unfinished note was sent back a third time"] * bool(at_stop(told) is not None or note(name).get("finished") is not None)
    bad += ["a note that never passed was named in the pointer"] * bool(pointer(tmp).get("file"))
    note(name, checked=False, sent=0)
    made.write_text(fill(body.split(END)[0] + END + "\n"), encoding="utf-8")    # r04 probe F: every section deleted
    bad += ["a note with every section deleted passed"] * bool("missing" not in (at_stop(told) or {}).get("reason", ""))
    note(name, sent=0)
    one = fill(body).replace("## Forks\n\n<!-- " + SECTIONS[5][1] + " -->\nwhat the next session needs to know", "## Forks\n\n<!-- x -->\n" + EMPTY)
    made.write_text(one, encoding="utf-8")                                      # r04 probe E: one section empty, the comments kept
    bad += ["one empty section was not counted as one"] * bool("1 sections are still empty" not in (at_stop(told) or {}).get("reason", ""))
    note(name, sent=0)
    made.write_text(fill(body).replace("- State: what", "- State: " + "long " * 400 + "what"), encoding="utf-8")
    bad += ["'Start here' lines over the cap passed"] * bool("at most" not in (at_stop(told) or {}).get("reason", ""))
    note(name, sent=0)
    made.write_text(fill(body).replace("keep the red one", "keep the blue one"), encoding="utf-8")
    bad += ["a changed block by code was let through"] * bool("was changed" not in (at_stop(told) or {}).get("reason", ""))
    note(name, sent=0)
    made.write_text(fill(body, "none: nothing of this kind happened"), encoding="utf-8")
    bad += ["a finished note with its title written was sent back"] * bool(at_stop(told) is not None)
    bad += ["'checked' was not set after the check, or the note not marked finished"] * bool(not note(name).get("checked") or not note(name).get("finished"))
    named = pointer(tmp)
    bad += ["a note that passed was not named in the pointer, with its six keys"] * bool(
        named.get("file") != made.as_posix() or set(named) != {"session", "file", "repo", "finished", "at", "offered_to"} or named["finished"] is not True)
    bad += ["the passed note's front matter still says started"] * bool('status: "finished"' not in made.read_text(encoding="utf-8"))
    log.open("a", encoding="utf-8").write(row("later", 300200))
    at_stop(told)
    bad += ["work that went on after a finished note was not written to the ledger"] * bool("    1  continued in the old conversation" not in tally(tmp))
    bad += ["`last` does not give the finished note and its three lines"] * bool(made.as_posix() not in last(tmp) or "- State: none:" not in last(tmp))
    ended({**told, "reason": "clear"})
    after = cleared({"session_id": "new-one", "cwd": str(tmp)})
    bad += ["after /clear the note was not named in one line, or not marked as offered"] * bool(
        not after or made.as_posix() not in json.dumps(after) or pointer(tmp).get("offered_to") != "new-one" or cleared({"session_id": "x", "cwd": str(tmp)}) is not None)
    note(name, spoke=0)
    clock = Clock()
    bad += ["a cleared session's timer spoke"] * bool(when_idle(told, 60, clock.sleep, clock) is not None)
    bad += ["the timer left no log of its beats"] * bool("beat" not in Path(str(said(name)) + ".timer").read_text(encoding="utf-8"))

    told = fresh(name, asked, row("a", 300000))
    held = at_stop(told)
    bad += ["a conversation at the size was not held"] * bool(not held or held.get("decision") != "block")
    log.write_text(asked + row("a", 40000), encoding="utf-8")                   # r04 probe G: held at 300,000, then compacted
    note(name, spoke=0, checked=True)
    at_stop(told)
    log.write_text(asked + row("a", SIZE + 10000), encoding="utf-8")
    bad += ["after a compaction the size check never spoke again"] * bool(at_stop(told) is None)
    told = fresh(name, row("a", SIZE + 5))
    bad += ["a conversation just over the size was not held"] * bool(at_stop(told) is None)
    (tmp / ".claude").mkdir()
    (tmp / ".claude" / "settings.json").write_text('{"autoCompactWindow": 300000}', encoding="utf-8")
    share = os.environ.pop("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", None)
    bad += ["with a 300,000 window and no override the size is not 40,000 under 267,000"] * bool(limit(tmp) != min(SIZE, 227000))
    os.environ["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = "92"
    bad += ["with a 300,000 window at 92% the size is not 40,000 under 257,600"] * bool(limit(tmp) != min(SIZE, 217600))
    os.environ["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = "60"
    (tmp / ".claude" / "settings.json").write_text('{"autoCompactWindow": 100000}', encoding="utf-8")
    bad += ["with a 100,000 window at 60% the size is not 40,000 under 48,000"] * bool(limit(tmp) != 8000)
    os.environ.pop("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE")
    if share is not None:
        os.environ["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = share
    (tmp / ".claude" / "settings.json").unlink()

    told = fresh(name, asked, row("b", 300000, ago=10))                          # r04 probe H: the computer slept inside the wait
    clock = Clock(jump=5 * 3600)
    spoke = when_idle(told, 60, clock.sleep, clock)
    bad += ["a timer that slept past the cache's life woke the session"] * bool(spoke is not None)
    bad += ["the cold timer did not start the note by code, or asked for it to be filled"] * bool(
        not Path(note(name).get("file", tmp / "none")).is_file() or note(name).get("asked") is not False or not note(name).get("cold_note"))
    told = fresh(name, asked, row("b", 300000, ago=10, kind="5m"))
    clock = Clock()
    bad += ["a session on the 5-minute cache was woken at minute 50"] * bool(when_idle(told, 3000, clock.sleep, clock) is not None or clock.now - time.time() > 600)
    told = fresh(name, asked, row("b", 300000, ago=10, kind="1h"))
    clock = Clock()
    bad += ["an idle session on the hour's cache was not woken at 50 minutes"] * bool(not when_idle(told, 3000, clock.sleep, clock))

    told = fresh(name, json.dumps({"type": "user", "uuid": "u", "message": {"content": "first line\r\nsecond line"}}) + "\n", row("a", 300000))
    at_stop(told)                                                               # r04 probe B: \r\n in a prompt
    made = Path(note(name)["file"])
    made.write_text(fill(made.read_text(encoding="utf-8")), encoding="utf-8")
    bad += ["a prompt with \\r\\n made an honest note fail the block's hash"] * bool(at_stop(told) is not None or not note(name).get("finished"))
    told = fresh(name, json.dumps({"type": "user", "uuid": "u", "message": {"content": "a lone \ud83d surrogate"}}) + "\n", row("a", 300000))
    try:                                                                        # r04 probe C
        held = at_stop(told)
    except UnicodeError:
        held = None
    bad += ["a lone surrogate in a prompt lost the handoff"] * bool(not held or not Path(note(name).get("file", tmp / "none")).is_file())
    told = fresh(name, asked, row("a", 300000))
    (tmp / "blocker").write_text("a file, so no folder can be made under it", encoding="utf-8")
    os.environ["GHM_HANDOFF_DIR"] = str(tmp / "blocker" / "handoffs")          # r04 probe N: a folder that cannot be made
                                                                               # (/proc/nope is not even absolute on Windows)
    held = at_stop(told)
    bad += ["a handoff folder that cannot be made lost the handoff"] * bool(not held or tmp not in Path(note(name).get("file", "/none")).parents)
    os.environ["GHM_HANDOFF_DIR"], os.environ["CLAUDE_PROJECT_DIR"] = "notes/kept", str(tmp)
    (tmp / "docs").mkdir(exist_ok=True)
    told = fresh(name, asked, row("a", 300000))
    at_stop({**told, "cwd": str(tmp / "docs")})                                 # the hook runs from a subfolder: the repo is the project's
    bad += ["a relative GHM_HANDOFF_DIR was not taken from the repo"] * bool(Path(note(name).get("file", "/none")).parent != (tmp / "notes" / "kept").resolve())
    del os.environ["GHM_HANDOFF_DIR"], os.environ["CLAUDE_PROJECT_DIR"]
    spoke = note(name).get("spoke")
    with open(said(name), "w", encoding="utf-8") as half:
        half.write('{"spoke": 1')
    bad += ["a half-written state file was not read as empty, or a write is not swapped in whole"] * bool(
        note(name) != {} or note(name, spoke=spoke) != {"spoke": spoke} or list(said(name).parent.glob(said(name).name + ".*.tmp")))

    secret = ("my key is sk-ant-api03-abcdefghijklmnop0123456789 and the password is hunter2, token ghp_abcdefghijklmnopqrstuvwx0123, "
              "AKIAABCDEFGHIJKLMNOP, API_KEY=zzz999 ok")
    told = fresh("session_01ABCdefGHIJ", json.dumps({"type": "user", "uuid": "u", "message": {"content": secret}}) + "\n", row("a", 300000))
    made = start(told, "x: y", True)                                            # r20 p.py: secrets; r21: ': ' in front matter; the cloud's session id
    body = made.read_text(encoding="utf-8")
    bad += ["a typed secret is in the note"] * any(s in body for s in ("abcdefghijklmnop0123456789", "hunter2", "qrstuvwx0123", "AKIAABCDEF", "zzz999"))
    bad += ["a redaction does not say how long the secret was"] * bool("password is [redacted, 7 characters]" not in body)
    bad += ["a cloud session's id was mangled in the note's name"] * bool("_01ABCdef_handoff.md" not in made.name)
    front = body.split("---")[1].strip().splitlines()
    bad += ["a front matter value is not quoted, so ': ' breaks its YAML"] * bool(
        any(not re.match(r'^\w+: (".*"|\d+)$', line) for line in front) or 'started: "by cache.handoff, because x: y"' not in front)
    bad += ["the front matter lacks type, status, previous, tokens, why or waiting_on"] * bool(
        not {"type", "status", "previous", "tokens", "why", "waiting_on"} <= {line.split(":")[0] for line in front})
    again = start(told, "x", True)
    bad += ["two notes in one second share a name"] * bool(again == made or not made.is_file())
    said("session_01ABCdefGHIJ").unlink(missing_ok=True)

    repo = tmp / "repo"
    (repo / "src").mkdir(parents=True)
    if git(repo, "init", "-q") is not None:                                     # r04 probe D: the session cd'ed into a subfolder
        (repo / "src" / "a.py").write_bytes(b"x = 1\n")         # bytes: write_text makes it 7 on Windows (\r\n)
        git(repo, "add", "src/a.py")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "first: a subject with a colon")
        sha = git(repo, "log", "-1", "--format=%h") or ""
        (repo / "graphify-out").mkdir()
        (repo / "graphify-out" / "graph.json").write_text(json.dumps({"built_at_commit": "abcdef0123456", "nodes": [
            {"id": "a", "label": "a.py", "file_type": "code", "source_file": "src/a.py", "source_location": "L1"},
            {"id": "r", "label": "What a.py is for.", "file_type": "rationale", "source_file": "src/a.py", "source_location": "L1"},
            {"id": "f", "label": "fetch()", "file_type": "code", "source_file": "src/a.py", "source_location": "L7"},
            {"id": "u", "label": "main()", "file_type": "code", "source_file": "src/b.py", "source_location": "L3"}],
            "links": [{"source": "u", "target": "f", "relation": "calls"}, {"source": "a", "target": "f", "relation": "contains"}]}), encoding="utf-8")
        (repo / "PLAN.md").write_text("- [x] done already\n- [ ] wire the second hook\n", encoding="utf-8")
        tool = lambda i, n, given: {"type": "tool_use", "id": i, "name": n, "input": given}  # noqa: E731
        result = lambda i, text: json.dumps({"type": "user", "uuid": "r" + i, "toolUseResult": {}, "message": {"content": [  # noqa: E731
            {"type": "tool_result", "tool_use_id": i, "content": text}]}}) + "\n"
        told = fresh(name, asked, row("a", 300000, content=[
            tool("e1", "Edit", {"file_path": str(repo / "src" / "a.py")}), tool("e2", "Write", {"file_path": str(repo / "src" / "gone.py")}),
            tool("e3", "Write", {"file_path": "/elsewhere/x.py"}), tool("e4", "Edit", {"file_path": str(repo / "PLAN.md")}),
            tool("b1", "Bash", {"command": "cat config"}), tool("t1", "TaskCreate", {"subject": "prove the timer"}),
            tool("t2", "TaskCreate", {"subject": "write the docs"})]),
            result("b1", "server on localhost:8431 with id run-20261124-xk7 and nothing else"), result("t1", "Task #1 created"), result("t2", "Task #2 created"),
            row("b", 300000, content=[tool("b2", "Bash", {"command": "curl localhost:8431/a"}), tool("b3", "Bash", {"command": "curl localhost:8431/b"}),
                                      tool("b4", "Bash", {"command": "python -B x.py --selftest"}), tool("t3", "TaskUpdate", {"taskId": "2", "status": "completed"})]),
            result("b4", "line one\nALL OK (12 checks)"))
        held = at_stop({**told, "cwd": str(repo / "src")})
        made = Path(note(name).get("file", "/none"))
        body = made.read_text(encoding="utf-8") if made.is_file() else ""
        bad += ["from a subfolder the note did not go to the repo's top"] * bool(made.parent != (repo / "handoffs").resolve())
        bad += ["head is not the commit's id alone"] * bool(f'head: "{sha}"' not in body)
        bad += ["an edited file is not listed by its path in the repo with what the graph knows"] * bool(
            "- src/a.py  (6 bytes)\n  is: What a.py is for.\n  has: fetch()@L7\n  used by: src/b.py x1" not in body)
        bad += ["a file that is gone is not marked, or files outside the repo are listed"] * bool(
            "- src/gone.py  GONE" not in body or "/elsewhere/x.py" in body or "and 1 outside the repo" not in body or "commit abcdef012" not in body)
        bad += ["a value the session used twice is not in the block"] * bool("- localhost:8431  (used 2 times)" not in body or "run-20261124-xk7" in body)
        bad += ["the test command and its last line are not in the block"] * bool("- python -B x.py --selftest\n- ALL OK (12 checks)" not in body)
        bad += ["what is left to do is not in the block"] * bool("- task #1: prove the timer" not in body or "write the docs" in body
                                                             or "- PLAN.md: wire the second hook" not in body or "done already" in body)
        made.write_text(fill(body, f"see commit `{'0' * 6}a1` and `src/a.py:1`, `src/never.py`, commit {sha}"), encoding="utf-8")
        held = at_stop(told | {"cwd": str(repo)})
        bad += ["a made-up commit id and a path that is not there passed"] * bool(
            not held or f"commit {'0' * 6}a1" not in held["reason"] or "path src/never.py" not in held["reason"] or "src/a.py" in held["reason"] or sha in held["reason"])
        bad += ["the receipts were asked for twice"] * bool(at_stop(told | {"cwd": str(repo)}) is not None or not note(name).get("finished"))
        bad += ["the pointer is not in the git folder"] * bool(not (repo / ".git" / POINTER).is_file())
        os.environ["GHM_HANDOFF_LINKS"] = "wiki"
        bad += ["GHM_HANDOFF_LINKS=wiki does not write [[path]]"] * bool("- [[src/a.py]]  (6 bytes)" not in "\n".join(graph_lines(repo, [str(repo / "src" / "a.py")])))
        del os.environ["GHM_HANDOFF_LINKS"]
        (repo / "workshop" / "vaults" / "perm handoffs").mkdir(parents=True)
        bad += ["a handoff folder the repo has did not win over a vault"] * bool(folder(repo) != repo / "handoffs")
        (repo / "handoffs").rename(repo / "old")
        bad += ["a 'vaults/... handoffs' folder was not found"] * bool(folder(repo) != repo / "workshop" / "vaults" / "perm handoffs")

        told = fresh(name, asked, row("a", 60000, ago=30))                      # before a compaction; the hold; the nudge
        told["cwd"], told["trigger"] = str(repo), "auto"
        bad += ["before a compaction the hook spoke although no hold was asked for"] * bool(squeeze(told) is not None)
        made = Path(note(name).get("file", "/none"))
        bad += ["before a compaction no note was started by code"] * bool(not made.is_file() or note(name).get("asked") is not False)
        bad += ["a note by code is not named in the pointer as unfinished"] * bool(pointer(repo).get("file") != made.as_posix() or pointer(repo)["finished"])
        os.environ["GHM_HANDOFF_HOLD_COMPACT"], os.environ["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = "1", "100000"
        refused = [squeeze(told) for _ in range(HOLDS + 1)]
        bad += ["with the hold on, a compaction with no finished note was not refused, or without end"] * bool(not all(refused[:HOLDS]) or refused[HOLDS] is not None)
        bad += ["after a held compaction the ask is not given once at the next tool batch"] * bool(
            made.as_posix() not in json.dumps(nudge(told) or {}) or nudge(told) is not None)
        bad += ["a held compaction's note is not checked at the stop"] * bool("not finished" not in (at_stop(told) or {}).get("reason", ""))
        said(name).unlink()
        log.write_text(asked + row("a", 90000, ago=30), encoding="utf-8")
        bad += ["a compaction near the window's end was refused"] * bool(squeeze(told) is not None)
        del os.environ["GHM_HANDOFF_HOLD_COMPACT"], os.environ["CLAUDE_CODE_AUTO_COMPACT_WINDOW"]

        told = fresh(name, asked, row("a", 150000, ago=7200))                   # the cold-return guard (r28)
        told.update(cwd=str(repo), hook_event_name="UserPromptSubmit", prompt="and now the blue one")
        held = returned(told)
        made = Path(note(name).get("file", "/none"))
        bad += ["a prompt into a cold conversation was not held, with its size, idle time and note"] * bool(
            not held or held.get("decision") != "block" or "150,000" not in held["reason"] or "2 h 0 min" not in held["reason"] or made.as_posix() not in held["reason"])
        bad += ["the held prompt was not saved"] * bool((repo / ".git" / PROMPT).read_text(encoding="utf-8") != "and now the blue one" if held else True)
        bad += ["the same prompt sent again was held again"] * bool(returned(told) is not None)
        log.open("a", encoding="utf-8").write(row("b", 150000, ago=4000))
        bad += ["a new cold spell was not held"] * bool(returned(told) is None)
        for change, what in (({"prompt": "/clear"}, "a command"), ({"source": "task"}, "a prompt nobody typed"), ({"hook_event_name": "Stop"}, "another event")):
            said(name).unlink(missing_ok=True)
            bad += [f"the cold-return guard held {what}"] * bool(returned({**told, **change}) is not None)
        os.environ["GHM_COLD"] = "off"
        bad += ["GHM_COLD=off did not turn the guard off"] * bool(returned(told) is not None)
        del os.environ["GHM_COLD"]
        log.write_text(asked + row("a", 150000, ago=60), encoding="utf-8")
        bad += ["a prompt into a warm conversation was held"] * bool(returned(told) is not None)
        resumed = returned({**told, "hook_event_name": "SessionStart", "source": "resume", "prompt_cache_likely_expired": True,
                            "context_tokens": 180000, "seconds_since_last_response": 9000})
        bad += ["a cold resume got no two-line notice from the CLI's own fields"] * bool(
            not resumed or "180,000" not in resumed.get("systemMessage", "") or "2 h 30 min" not in resumed["systemMessage"] or resumed["systemMessage"].count("\n") != 1)
        os.environ["GHM_HANDOFF_AT_END"] = "1"
        (repo / "src" / "a.py").write_text("x = 2\n", encoding="utf-8")
        told = fresh(name, asked, row("a", 150000))
        told["cwd"] = str(repo)
        bad += ["the end-of-session option did not hold a large session with uncommitted work once"] * bool(at_stop(told) is None)
        del os.environ["GHM_HANDOFF_AT_END"]
    bad += ["the last reply's time, size and cache kind are not read"] * bool(
        (lambda r: abs(time.time() - r["at"] - 30) > 5 or r["size"] != 7 or r["kind"] != "5m")(
            (log.write_text(row("x", 7, ago=30, kind="5m") + json.dumps({"type": "assistant", "uuid": "s", "message": {"usage": {"input_tokens": 0}}}) + "\n",
                            encoding="utf-8"), reply(str(log)))[1]))
    bad += ["the cache's life is not an hour, or 5 minutes for the short kind"] * bool(lifetime("1h") != 3600 or lifetime("5m") != 300 or lifetime("") != 3600)
    told = fresh(name, asked, row("a", 300000))                                  # from #64/#81: the repo's own folder, the repeat check, a relative cwd
    (tmp / "docs" / "80-sessions" / "handoffs").mkdir(parents=True, exist_ok=True)
    bad += ["the repo's own handoff folder was not used"] * ("docs/80-sessions/handoffs/" not in ask(told, "x"))
    said(name).unlink(missing_ok=True)
    held = at_stop(told)                    # a hold whose note the session may not write: it stands down
    file = note(name).get("file", "")
    denied = json.dumps({"type": "user", "uuid": "d", "message": {"content": [{"type": "tool_result", "is_error": True,
        "content": f"Claude requested permissions to write to {file}, but you haven't granted it yet."}]}}) + "\n"
    log.write_text(row("a", SIZE + 5) + denied + row("e", SIZE + AGAIN + 5), encoding="utf-8")
    bad += ["a note refused for permission was sent back"] * (at_stop(told) is not None)
    note(name, spoke=0)
    bad += ["it held again after its note was refused"] * (at_stop(told) is not None)
    bad += ["the idle timer spoke after its note was refused"] * (when_idle(told, 60, lambda s: None) is not None)
    log.write_text(row("a", SIZE + 5), encoding="utf-8")
    said(name).unlink(missing_ok=True)
    os.environ["GHM_HANDOFF_DIR"] = "vault/perm handoffs"
    ask(told, "x")       # a relative folder is the repo's, whatever folder the hook runs in
    bad += ["a relative GHM_HANDOFF_DIR was not read from the repo"] * (not list((tmp / "vault" / "perm handoffs").glob("*.md")))
    os.environ.pop("GHM_HANDOFF_DIR")
    said(name).unlink(missing_ok=True)
    subprocess.run(["git", "init", "-q", str(tmp)], capture_output=True)      # the repeat check: a note, then idle again
    log.write_text(asked + row("a", 300000), encoding="utf-8")
    idle = lambda: (lambda c: when_idle(told, 60, c.sleep, c))(Clock())  # noqa: E731
    quiet = lambda: note(name, spoke=0)  # noqa: E731     the earlier note's turn is long over
    bad += ["the first idle spell wrote no note"] * (idle() is None)
    quiet()
    bad += ["a second note was started with nothing new"] * (idle() is not None)
    (Path(note(name)["file"]).parent / "extra.md").write_text("another note", encoding="utf-8")
    bad += ["a new note in the handoff folder counted as work"] * (idle() is not None)
    (tmp / "code.py").write_text("x = 1", encoding="utf-8")
    bad += ["an idle session whose work moved was not woken"] * (idle() is None)
    quiet()
    log.write_text(asked + row("a", 300000) + json.dumps({"type": "user", "uuid": "v", "message": {"content": "now the blue one"}}) + "\n" + row("d", 300000), encoding="utf-8")
    bad += ["an idle session where Max spoke again was not woken"] * (idle() is None)
    said(name).unlink(missing_ok=True)
    here = os.getcwd()                                       # a relative cwd: the folder must be joined once
    os.chdir(tmp.parent)
    try:
        named = start({"session_id": "012R3Cnab4fVap", "transcript_path": str(log), "cwd": tmp.name}, "x").resolve()
    finally:
        os.chdir(here)
    bad += ["a relative cwd doubled the handoff folder"] * (named.parent != (tmp / "docs" / "80-sessions" / "handoffs").resolve())
    bad += ["the session id lost its letters"] * ("_012R3Cna_" not in named.name)
    said("012R3Cnab4fVap").unlink(missing_ok=True)
    for item in said("x").parent.glob(name + "*"):
        item.unlink()
    os.environ.update({key: value for key, value in keep.items() if value is not None})
    import shutil
    for gone in (kept(tmp), tmp):                                    # its own temp repo and the state folder kept for it
        shutil.rmtree(gone, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("CACHE HANDOFF FAILED" if bad else f"CACHE HANDOFF OK (idle after {WAIT} s over {FLOOR:,} tokens; held at {SIZE:,}; {len(SECTIONS)} sections)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["start"]:
        if len(args) > 1:
            print(start({"session_id": Path(args[1]).stem, "transcript_path": args[1], "repo": args[2] if len(args) > 2 else None}, "it was asked for by hand.", False))
        else:                                                       # /handoff: this session's own note, and the instruction to fill it
            mine, where = os.environ.get("CLAUDE_CODE_SESSION_ID", ""), Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
            logs = sorted(where.glob(f"*/{mine}.jsonl")) if mine else []
            if not logs:                                            # no id given: the newest transcript of this folder's project
                logs = sorted((where / re.sub(r"[^A-Za-z0-9]", "-", str(Path.cwd()))).glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-1:]
                mine = logs[0].stem if logs else ""
            if not logs:
                sys.exit("cache.handoff: this session's transcript was not found (CLAUDE_CODE_SESSION_ID); give it: idle_handoff.py start <transcript.jsonl>")
            print(ask({"session_id": mine, "transcript_path": str(logs[-1]), "cwd": "."}, "a handoff was asked for by hand."))
            note(mine, spoke=time.time())
        sys.exit(0)
    if args[:1] == ["finish"] and len(args) > 1:
        made, wrong, cost = late(Path(args[1]), home({"repo": args[2] if len(args) > 2 else None, "cwd": "."}))
        print(f"{made}\n{'not whole: ' + wrong if wrong else 'whole: it passed the closing check'}; the run cost ${cost:.4f} (list price)")
        sys.exit(1 if wrong else 0)
    if args[:1] in (["last"], ["ledger"]):
        where = home({"repo": args[1] if len(args) > 1 else None, "cwd": "."})
        print(last(where) if args[0] == "last" else tally(where))
        sys.exit(0)
    if os.environ.get("GHM_HANDOFF_CHILD"):                          # the headless run that writes a late note starts no handoff of its own
        sys.exit(0)
    try:
        told = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        sys.exit(0)
    try:
        if args[:1] in (["--wait"], ["--precompact"]):
            text = when_idle(told) if args[0] == "--wait" else squeeze(told)
            if text:
                sys.stderr.write(text)
                sys.exit(2)                                         # asyncRewake: exit 2 wakes the idle session; PreCompact: exit 2 refuses it
        else:
            answer = {"--end": ended, "--cleared": cleared, "--return": returned, "--batch": nudge}.get(args[0] if args else "", at_stop)(told)
            if answer:
                print(json.dumps(answer))
    except Exception as error:                                       # a hook that fails says so on stderr and never holds a session
        sys.stderr.write(f"cache.handoff: {type(error).__name__}: {error}\n")
