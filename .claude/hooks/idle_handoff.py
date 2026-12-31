"""A handoff written before the prompt cache is lost, and when a conversation reaches the size at which it would be
compacted. It stands in for automatic compaction: nothing is summarised away; the session writes what the next one
needs, to a file, while reading its own conversation is still cheap.

    Stop hook, twice:  python -S -B .claude/hooks/idle_handoff.py           the size check and the closing check, at once
                       python -S -B .claude/hooks/idle_handoff.py --wait    the idle timer (async, asyncRewake)
    python idle_handoff.py start <transcript.jsonl> [repo]                  start a note by hand from any transcript
    python idle_handoff.py --selftest

Idle (only with GHM_HANDOFF_WAKE=1 since 2026-12-19; off, the timer exits at once): a prompt cache lives an hour. Each time the session stops, the timer waits WAIT seconds (50 minutes); if no
message has arrived by then and the conversation is FLOOR tokens or more, it wakes the session with one instruction:
finish the handoff. That leaves ten minutes of cheap reads to write it in. A timer whose session moved on ends in
silence, so only the last stop's timer can speak. A session that already has a note is not woken again while Max
has typed nothing since and the work outside the handoff folder has not moved (four notes in twelve hours were seen
from a session that only waited). Measured on Max's transcripts 2026-11-23: 294 returns after an hour
or more wrote 91,760,705 tokens again; a handoff at that point with a fresh session after it prices at 25.0% of all
cost saved, idle compaction at 23.1% (simulated).
Size: at SIZE tokens (290,000: under where a 333,000 window compacts; a 300,000 window was seen to compact at
271,080, 258,246 and 257,638 tokens, live: 29,000 to 42,000 under it) the stop is held once and the
session is told the same; it is told again each 100,000 tokens later. When the note's write comes back refused
for want of permission (a headless session has nobody to grant it), the hook stands down for that session.
The note is started by code, so nothing Max asked can be forgotten: every prompt he typed, the commits made, the
files edited and what is uncommitted are taken from the transcript and git, into a block the session may not edit.
The note opens with what a next session acts on in one glance: right after the front matter a line `Next: <the
exact first command>`, then the "First commands" section, then the title and the other sections; the block by code
comes last (measured 2026-12-15 by the hospitalist: next sessions used 14% of the names a note held, and of a
167-line note 2 of 12, its first commands). When the session next stops, the closing check reads the file: the
block by code unchanged, the `Next:` line written and still first, no section left empty. A note that fails is sent back once. A session's word that it
wrote the note is not taken for it.
The sections come from Max's own harnesses: the state packet (live things only, rewritten never appended, code
regenerates it), the branch ledger (every fork with how to re-enter it), the do-not-reopen list, the rent ledger,
the goal-drift detector's anchor and honest ledger, the revive packets (gates with a meanwhile, non-actions, how
far to trust the note), and the turn-closure gate.
Where: GHM_HANDOFF_DIR if set (any folder, such as an Obsidian vault's; a relative one is read from the repo), else the first of docs/80-sessions/handoffs,
brain/handoffs, handoffs that the repo has, else handoffs: the folders layout.project prints the newest handoff from
when a session starts. The note is never committed for the handoff to work: the session prints it as one block and
Max pastes that into a fresh conversation (his ruling, 2026-12-25). The saving comes only if he does.
State: one small file per session in the system temp folder. Standard library only.
"""
from __future__ import annotations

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
sys.path[:0] = [str(Path(__file__).resolve().parent)]
if not (Path(__file__).resolve().parent / "hookkit.py").is_file():      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in Path(__file__).resolve().parents if p.name == "loadout"][:1]
try:
    from hookkit import block_writes as _writes
except ImportError:
    _writes = lambda block: [str((block.get("input") or {}).get("file_path"))] * bool(  # noqa: E731
        block.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit") and (block.get("input") or {}).get("file_path"))

def number(name: str, usual: int) -> int:
    """A limit from the environment; words in its place keep the usual one (a hook that ends in a traceback guards nothing)."""
    try:
        return int(os.environ.get(name) or usual)
    except ValueError:
        return usual


WAIT = number("GHM_HANDOFF_WAIT", 3000)
FLOOR = number("GHM_HANDOFF_FLOOR", 100000)
SIZE = number("GHM_HANDOFF_SIZE", 290000)
SETTLE, STEP, QUIET, AGAIN = 20, 30, 1200, 100000    # s for the last message to land; s between looks; s a stop is its own; tokens
KNOWN = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")      # the folders layout.project reads the newest handoff from
EMPTY, END = "(to write)", "<!-- end of the block written by code -->"
NEXT = "Next: "
SECTIONS = (
    ("First commands", "exact, in order; then what to stop and check"),
    ("Goal, in Max's words", "one sentence of his, quoted: the outcome wanted, not the method"),
    ("Read first", "three things at most"),
    ("Where the work stands", "live things only, one line each, each marked: seen live / measured / simulated / read / not checked"),
    ("What landed, and how each was proven", "the check that was run, and its numbers"),
    ("What was wrong, and how it was caught", "the mistake named first, then the repair"),
    ("Forks", "each decision: what was taken and why / what was not taken / exactly how to re-enter it"),
    ("Closed: do not reopen unless", "what was settled, and the new fact that would reopen it"),
    ("Open gates", "what is undecided / what to do meanwhile"),
    ("Rent", "each piece or rule touched: has a receipt / no receipt yet / not assessed"),
    ("Honest ledger", "what moved the goal against what was about the method; the one most valuable next act"),
    ("Deliberately not done", "what was left alone on purpose"),
    ("Only Max can do", "decisions and actions that are his"),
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
            use = {} if row.get("isSidechain") else (row.get("message") or {}).get("usage") or {}   # a helper's context is not this one
            size = sum(use.get(key) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) or size
    return last, size


def typed_no(content) -> str:
    """What the owner typed while turning down a tool or a plan: it arrives inside that tool's error, not as a message."""
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
            text = block.get("content")
            if isinstance(text, list):
                text = "\n".join(str(b.get("text") or "") for b in text if isinstance(b, dict))
            head, _, words = str(text or "").partition("To tell you how to proceed, the user said:\n")
            if head.startswith("The user doesn't want to proceed with this tool use.") and not words.startswith("[From the app, not the user"):
                return words.partition("\n\nNote: The user's next message may contain")[0]
    return ""


def session_facts(transcript: str) -> tuple[list[str], list[str], str]:
    """Everything Max typed, in order, his reasons for a No included; the files the session edited; when it began."""
    typed, edited, began = [], [], ""
    for row in rows(transcript):
        began = began or str(row.get("timestamp") or "")
        message, text = row.get("message") or {}, ""
        content = message.get("content")
        if row.get("type") == "attachment" and (row.get("attachment") or {}).get("type") == "queued_command":
            text = str(row["attachment"].get("prompt") or "")
        elif row.get("type") == "user" and typed_no(content):
            text = typed_no(content)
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
        text = text.strip()
        if text and not text.startswith(("<", "[SYSTEM", "Base directory for this skill")) and "cache.handoff:" not in text and text not in typed[-2:]:
            typed.append(text if len(text) <= 2000 else text[:2000] + f" …(+{len(text) - 2000} characters)")
    return typed, edited, began


def repo_facts(repo: Path, began: str) -> dict:
    """Branch, head, the commits since the session began and what is uncommitted: four git calls, '' where one fails."""
    asked = {"branch": ["branch", "--show-current"], "head": ["log", "-1", "--format=%h %s"], "status": ["status", "--short"],
             "commits": ["log", f"--since={began}", "--format=%h %s"] if began else None}
    facts = {}
    for name, args in asked.items():
        try:
            done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=20) if args else None
            facts[name] = done.stdout.strip() if done and done.returncode == 0 else ""
        except (OSError, subprocess.TimeoutExpired):
            facts[name] = ""
    return facts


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
    """What this hook last did in the session; with facts, record them."""
    path = said(session)
    try:
        have = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        have = {}
    if facts:
        have.update(facts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(have), encoding="utf-8")
    return have


def contestants(repo: Path) -> list[str]:
    """Every contestant the repo holds now: the preset names under loadout/presets/experiments/race and loadout/presets/use,
    sorted, so a handoff names them all (Max, 2026-11-24: "I need the /handoff to contain all the contestants we have right now")."""
    names = []
    for folder in ("experiments/race", "use"):
        names += sorted(f"{folder.split('/')[-1]}/{p.stem}" for p in (repo / "loadout" / "presets" / folder).glob("*.json"))
    return names


def start(told: dict, why: str) -> Path:
    """Start the note: the block by code, then every section empty. Returns its path."""
    repo = Path(told.get("cwd") or ".")
    where = repo / (os.environ.get("GHM_HANDOFF_DIR") or next((repo / k for k in KNOWN if (repo / k).is_dir()), repo / KNOWN[-1]))
    session = re.sub(r"[^0-9a-f]", "", str(told.get("session_id") or "").lower())[:8] or "session"
    path = where / f"{time.strftime('%Y-%m-%d_%H%M')}_{session}_handoff.md"
    typed, edited, began = session_facts(told.get("transcript_path"))
    facts = repo_facts(repo, began)
    scratch = Path(tempfile.gettempdir()).as_posix().rstrip("/") + "/"     # scratch files and shell variables: not the work
    edited = [f for f in edited if not f.replace("\\", "/").startswith((scratch, "/tmp/", "$"))]
    commits, status = facts["commits"].splitlines(), facts["status"].splitlines()
    lines = ["---", f"date: {time.strftime('%Y-%m-%d %H:%M')}", f"session: {told.get('session_id') or '?'}", f"repo: {repo.resolve().as_posix()}",
             f"branch: {facts['branch'] or '?'}", f"head: {facts['head'][:100] or '?'}",
             f"started: by cache.handoff, because {why}", "---", NEXT + EMPTY, ""]
    for n, (title, what) in enumerate(SECTIONS):
        lines += [f"## {title}", "", f"<!-- {what} -->", EMPTY, ""]
        lines += ["# Handoff: (a title to write)", ""] * (n == 0)
    lines += ["## By code (taken from the transcript and git when this note was started; not to be edited)", "",
              f"### Everything Max typed this session, in order ({len(typed)})", ""]
    lines += [f"{n}. \"{text}\"" for n, text in enumerate(typed, 1)] or ["(nothing found)"]
    lines += ["", f"### Commits since the session began ({len(commits)})", "", *(f"- {c}" for c in commits[:20])]
    lines += [f"- (+{len(commits) - 20} more: git log)"] * (len(commits) > 20)
    lines += ["", f"### Files the session edited ({len(edited)})", "", *(f"- {f}" for f in edited[-12:])]
    lines += [f"- (+{len(edited) - 12} earlier: git log --stat)"] * (len(edited) > 12)
    lines += ["", f"### Uncommitted now ({len(status)})", "", *(f"- {s}" for s in status[:15])]
    held = contestants(repo)
    lines += ["", f"### Contestants now ({len(held)})", "", *(f"- {c}" for c in held), "", END, ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    path.write_text(text, encoding="utf-8")
    note(str(told.get("session_id") or ""), file=str(path.resolve()), block=by_code(text), checked=False,
         typed=len(typed), work=work_state(repo, path.parent))
    return path


def work_state(repo: Path, notes: Path) -> str:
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
    return work_state(Path(told.get("cwd") or "."), Path(have["file"]).parent) == have.get("work")


def by_code(text: str) -> str:
    """The hash of the block code wrote: from its heading to its end line. The title above it is the session's to write."""
    return hashlib.sha256(text.partition("## By code")[2].split(END)[0].encode()).hexdigest()


def ask(told: dict, why: str) -> str:
    path = start(told, why)
    return (f"cache.handoff: {why} Finish the handoff that code has started at {path.as_posix()}, before anything else. "
            "The block above its line is from the transcript and git: leave it as it is. Fill every section under it, in "
            f"place of each {EMPTY}, and give the note a title. First the line at the top, `{NEXT}` and the one exact command "
            "a next session runs first; then First commands. Keep the rest to what a next session would act on. Write for a reader with no memory of this session, who must "
            "be able to go on and should want to: detailed, as long as it needs. Every number is one that was measured or "
            "read. Point, do not paste: file and line, commit ids, graph node names, card ids. This instruction comes from "
            "a hook, not from Max: do not quote it as his. Then hand it over in your reply: everything in the note above "
            "`## By code`, front matter included, in one fenced block opened and closed with four backticks, for Max to "
            "copy and paste into a new session. The block must work alone, in a session that cannot open this file: name "
            "the repo and the branch, say what is not pushed, and quote what Max typed that still binds. Do not commit or "
            "push the note, and do not start a session. Nothing after the block; then stop.")


def first_line(text: str) -> str:
    """The first line that is not front matter and not blank."""
    body = text.split("\n---\n", 1)[1] if text.startswith("---\n") and "\n---\n" in text else text
    return next((line.strip() for line in body.splitlines() if line.strip()), "")


def closing(have: dict) -> str:
    """What is wrong with the note the session was asked to finish; '' when it is whole."""
    try:
        text = Path(have["file"]).read_text(encoding="utf-8", errors="replace")
    except (OSError, KeyError):
        return "the note is not there"
    if by_code(text) != have.get("block"):
        return "the block written by code was changed"
    left = [title for title, _ in SECTIONS if re.search(r"## " + re.escape(title) + r"\s*\n(?:\s*<!--(?:(?!-->).)*-->\s*)?\s*" + re.escape(EMPTY), text, re.S)]
    if first_line(text) == NEXT + EMPTY:
        left.insert(0, f"the `{NEXT.strip()}` line at the top")
    elif not first_line(text).startswith(NEXT):
        return f"the line right after the front matter is not `{NEXT.strip()}` with the first command: put it back first"
    return f"{len(left)} sections are still empty: " + "; ".join(left[:5]) if left else ""


def at_stop(told: dict) -> dict | None:
    """At once, each stop: first the closing check of a note in flight, then the size check."""
    session = str(told.get("session_id") or "")
    have = note(session)
    if have.get("refused"):                 # the note cannot be written here: holding again only costs the turn
        return None
    if have.get("file") and not have.get("checked") and time.time() - have.get("spoke", 0) < QUIET:
        note(session, checked=True)
        wrong = closing(have)
        if wrong and refused(told.get("transcript_path"), have["file"]):
            note(session, refused=True)
            return None
        if wrong:
            return {"decision": "block", "reason": f"cache.handoff: the handoff at {have['file']} is not finished: {wrong}. Finish it, then stop."}
        return None
    _, size = newest(told.get("transcript_path"))
    due = have["size"] + AGAIN if "size" in have else SIZE
    if told.get("stop_hook_active") or time.time() - have.get("spoke", 0) < QUIET or size < due:
        return None
    note(session, spoke=time.time(), size=size)
    return {"decision": "block", "reason": ask(told, f"this conversation is {size:,} tokens, the size at which it would be compacted.")}


def when_idle(told: dict, wait: int = WAIT, sleep=time.sleep) -> str | None:
    """The idle timer: the instruction, when WAIT seconds pass with no new message in a conversation of FLOOR or more."""
    session = str(told.get("session_id") or "")
    if note(session).get("refused") or time.time() - note(session).get("spoke", 0) < QUIET:          # this stop is the end of the handoff's own turn
        return None
    sleep(min(SETTLE, wait))
    first, size = newest(told.get("transcript_path"))
    if size < FLOOR:
        return None
    waited = min(SETTLE, wait)
    while waited < wait:
        sleep(min(STEP, wait - waited))
        waited += STEP
        if newest(told.get("transcript_path"))[0] != first:
            return None
    if nothing_new(told, note(session)):
        return None
    note(session, spoke=time.time())
    return ask(told, f"nothing has been said for {wait // 60} minutes and the prompt cache is lost at 60.")


def selftest() -> int:
    os.environ.pop("GHM_HANDOFF_DIR", None)      # the session's own folder must not steer the test (as in a gate)
    bad, tmp = [], Path(tempfile.mkdtemp())
    log = tmp / "t.jsonl"
    row = lambda uuid, size: json.dumps({"type": "assistant", "uuid": uuid, "message": {"usage": {"cache_read_input_tokens": size}}}) + "\n"  # noqa: E731
    asked = json.dumps({"type": "user", "uuid": "u", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": "keep the red one"}}) + "\n"
    noise = json.dumps({"type": "user", "uuid": "n", "message": {"content": "<system-reminder>not his</system-reminder>"}}) + "\n" + json.dumps(
        {"type": "user", "uuid": "m", "message": {"content": [{"type": "text", "text": "<system-reminder>nor this</system-reminder>"},
                                                              {"type": "text", "text": "and the green one"}]}}) + "\n"
    noise += json.dumps({"type": "assistant", "uuid": "w", "message": {"content": [{"type": "tool_use", "name": "Write", "input": {
        "file_path": (Path(tempfile.gettempdir()) / "scratch.txt").as_posix()}}, {"type": "tool_use", "name": "Write",
        "input": {"file_path": "$S/items.txt"}}]}}) + "\n"
    told = {"session_id": "selftest-" + tmp.name, "transcript_path": str(log), "cwd": str(tmp)}
    no = lambda uuid, words, **more: json.dumps({"type": "user", "uuid": uuid, "toolUseResult": "Error", "message": {"content": [{  # noqa: E731
        "type": "tool_result", "tool_use_id": "t", "is_error": True, "content": "The user doesn't want to proceed with this tool use. The tool "
        "use was rejected. To tell you how to proceed, the user said:\n" + words, **more}]}}) + "\n"
    noise += no("r", "not in blue, ever") + no("s", "[From the app, not the user: a chat message closed these questions]") + no("q", "a file that quotes one", is_error=False)
    log.write_text(asked + noise + row("a", 50000), encoding="utf-8")
    bad += ["a small conversation was held at the size check"] * (at_stop(told) is not None)
    bad += ["a small idle conversation was woken"] * (when_idle(told, 60, lambda s: None) is not None)
    log.write_text(asked + noise + row("a", 50000) + row("b", 300000), encoding="utf-8")
    moved = lambda s: log.open("a", encoding="utf-8").write(row(f"c{time.perf_counter_ns()}", 300100))  # noqa: E731
    bad += ["a timer spoke although a message had arrived"] * (when_idle(told, 60, moved) is not None)
    text = when_idle(told, 60, lambda s: None)
    made = Path(note(told["session_id"]).get("file", tmp / "none"))
    body = made.read_text(encoding="utf-8") if made.is_file() else ""
    bad += ["an idle conversation over the floor was not woken"] * (not text or "handoffs/" not in text)
    bad += ["the note does not hold what Max typed"] * ('1. "keep the red one"' not in body)
    bad += ["a system notice was listed as Max's words"] * ("not his" in body or "nor this" in body)
    bad += ["his words beside a system notice were lost"] * ('2. "and the green one"' not in body)
    bad += ["what he typed with a No was lost"] * ('3. "not in blue, ever"' not in body)
    bad += ["words that were not typed with a No were listed as his"] * ("From the app" in body or "quotes one" in body)
    bad += ["the first line after the front matter does not start `Next:`"] * (not first_line(body).startswith("Next:"))
    bad += ["a scratch file was listed as edited work"] * ("scratch.txt" in body or "$S/" in body)
    bad += ["First commands is not the first section"] * (body.find("## ") != body.find("## First commands"))
    bad += ["it spoke twice in one idle spell"] * (when_idle(told, 60, lambda s: None) is not None)
    held = at_stop(told)
    bad += ["an unfinished note was let through"] * (not held or "still empty" not in held.get("reason", ""))
    bad += ["an unfinished note was sent back twice"] * (at_stop(told) is not None)
    note(told["session_id"], checked=False)
    made.write_text(body.replace(EMPTY, "done").replace("(a title to write)", "the red one"), encoding="utf-8")
    bad += ["a finished note with its title written was sent back"] * (at_stop(told) is not None)
    note(told["session_id"], checked=False)
    lone = SECTIONS[-1][0]                                   # one empty section: the filled ones before it are not named
    made.write_text(re.sub(r"(?s)(.*)" + re.escape(EMPTY), r"\1(LAST)", body).replace(EMPTY, "done").replace("(LAST)", EMPTY), encoding="utf-8")
    wrong = (at_stop(told) or {}).get("reason", "")
    bad += [f"filled sections were called empty: {wrong[-160:]}"] * ("1 sections are still empty: " + lone not in wrong)
    note(told["session_id"], checked=False)
    made.write_text(body.replace(NEXT + EMPTY, "").replace(EMPTY, "done"), encoding="utf-8")
    bad += ["a note with no `Next:` line first was let through"] * ("Next:" not in (at_stop(told) or {}).get("reason", ""))
    note(told["session_id"], checked=False)
    made.write_text(body.replace(EMPTY, "done").replace("keep the red one", "keep the blue one"), encoding="utf-8")
    bad += ["a changed block by code was let through"] * ("was changed" not in (at_stop(told) or {}).get("reason", ""))
    said(told["session_id"]).unlink()
    held = at_stop(told)
    bad += ["a conversation at the size was not held"] * (not held or held.get("decision") != "block")
    said(told["session_id"]).unlink()
    log.write_text(row("a", SIZE + 5), encoding="utf-8")
    bad += ["a conversation just over the size was not held"] * (at_stop(told) is None)
    (tmp / "docs" / "80-sessions" / "handoffs").mkdir(parents=True)
    bad += ["the repo's own handoff folder was not used"] * ("docs/80-sessions/handoffs/" not in ask(told, "x"))
    text = ask(told, "x")
    bad += ["the handoff was not asked for as a block to paste, with no commit"] * (
        "copy and paste" not in text or "Do not commit or push the note" not in text)
    said(told["session_id"]).unlink(missing_ok=True)
    held = at_stop(told)                    # a hold whose note the session may not write: it stands down
    file = note(told["session_id"]).get("file", "")
    denied = json.dumps({"type": "user", "uuid": "d", "message": {"content": [{"type": "tool_result", "is_error": True,
        "content": f"Claude requested permissions to write to {file}, but you haven't granted it yet."}]}}) + "\n"
    log.write_text(row("a", SIZE + 5) + denied + row("e", SIZE + AGAIN + 5), encoding="utf-8")
    bad += ["a note refused for permission was sent back"] * (at_stop(told) is not None)
    note(told["session_id"], spoke=0)
    bad += ["it held again after its note was refused"] * (at_stop(told) is not None)
    bad += ["the idle timer spoke after its note was refused"] * (when_idle(told, 60, lambda s: None) is not None)
    log.write_text(row("a", SIZE + 5), encoding="utf-8")
    said(told["session_id"]).unlink(missing_ok=True)
    os.environ["GHM_HANDOFF_DIR"] = "vault/perm handoffs"
    ask(told, "x")       # a relative folder is the repo's, whatever folder the hook runs in
    bad += ["a relative GHM_HANDOFF_DIR was not read from the repo"] * (not list((tmp / "vault" / "perm handoffs").glob("*.md")))
    os.environ.pop("GHM_HANDOFF_DIR")
    said(told["session_id"]).unlink(missing_ok=True)
    subprocess.run(["git", "init", "-q", str(tmp)], capture_output=True)      # the repeat check: a note, then idle again
    log.write_text(asked + row("a", 300000), encoding="utf-8")
    quiet = lambda: note(told["session_id"], spoke=0)  # noqa: E731     the earlier note's turn is long over
    bad += ["the first idle spell wrote no note"] * (when_idle(told, 60, lambda s: None) is None)
    quiet()
    bad += ["a second note was started with nothing new"] * (when_idle(told, 60, lambda s: None) is not None)
    (Path(note(told["session_id"])["file"]).parent / "extra.md").write_text("another note", encoding="utf-8")
    bad += ["a new note in the handoff folder counted as work"] * (when_idle(told, 60, lambda s: None) is not None)
    (tmp / "code.py").write_text("x = 1", encoding="utf-8")
    bad += ["an idle session whose work moved was not woken"] * (when_idle(told, 60, lambda s: None) is None)
    quiet()
    log.write_text(asked + row("a", 300000) + json.dumps({"type": "user", "uuid": "v", "message": {"content": "now the blue one"}}) + "\n" + row("d", 300000), encoding="utf-8")
    bad += ["an idle session where Max spoke again was not woken"] * (when_idle(told, 60, lambda s: None) is None)
    said(told["session_id"]).unlink(missing_ok=True)
    for item in bad:
        print("  " + item)
    print("CACHE HANDOFF FAILED" if bad else f"CACHE HANDOFF OK (idle after {WAIT} s over {FLOOR:,} tokens; held at {SIZE:,}; {len(SECTIONS)} sections)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["start"]:
        log = Path(sys.argv[2])
        print(start({"session_id": log.stem, "transcript_path": str(log), "cwd": sys.argv[3] if len(sys.argv) > 3 else "."}, "it was asked for by hand."))
        sys.exit(0)
    try:
        told = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        sys.exit(0)
    if not isinstance(told, dict):
        sys.exit(0)
    if sys.argv[1:2] == ["--wait"]:
        # Off unless asked: a wake is a model turn nobody typed (Max, 2026-12-19: "cut down on what claude can use
        # automatically with no user command"). GHM_HANDOFF_WAKE=1 brings the idle timer back.
        if os.environ.get("GHM_HANDOFF_WAKE") != "1":
            sys.exit(0)
        text = when_idle(told)
        if text:
            sys.stderr.write(text)
            sys.exit(2)                                             # asyncRewake: exit 2 wakes the idle session with this text
    else:
        answer = at_stop(told)
        if answer:
            print(json.dumps(answer))
