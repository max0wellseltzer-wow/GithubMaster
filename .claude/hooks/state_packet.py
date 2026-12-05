"""The state packet: where the work stands, written by code at every reply's end and given back after a /clear.

    Stop and SessionStart hook:  python -S -B .claude/hooks/state_packet.py
    python state_packet.py now [repo]                  print the packet as it would be given
    python state_packet.py section <note> "<title>"    print one section of a handoff note
    python state_packet.py --selftest

Max's STATE_PACKET rule, made a hook: "AUTO-REGENERATED, never hand-append". No model writes or reads a summary to
carry work across a /clear: at every Stop this hook writes, from the repo and the transcript, the task as Max last
typed it, what the session last said, the files it edited, git's branch, status and diff size, the last test run
(trim.pointer records its tally in scratch/out/last-test.txt; anything that is not a tally is left out), the plan's
open items, and the handoff note of this repo under a week old. It goes in the git folder (ghm-packet.md), never in
the tree.

What counts as typed: rows a person wrote, and prompts queued while the session worked. Not hook feedback ('Stop hook
feedback'), a compaction summary, a skill's body ('Base directory for this skill'), tool results, meta rows or text
that starts with '<'. The transcript is read from its end: from where the last stop left off (the edited files so
far are kept in ghm-packet-reader.json beside the packet), or on a first stop walking back from the end until the
last typed prompt is found, never the whole file each time.

The repo is the one Claude Code names (CLAUDE_PROJECT_DIR), else the top of the git tree the session is in, else
its folder. A folder of repos with no commit of its own (a session with several repos starts there: presetGHM
apply --local) gets one git, uncommitted and diff line per repo in it. A compaction's summary is never the task: on
the 10 real transcripts here with a /compact, read as they stood before the next prompt, the task was the summary
in 10 of 10 until it was skipped, and is the last typed prompt in 10 of 10 now. The handoff note is the one cache.handoff names in <git dir>/ghm-handoff-pointer.json; else the newest
dated note (YYYY-MM-DD_...md) in GHM_HANDOFF_DIR or a known handoffs folder whose front matter names this repo and
that holds nothing left '(to write)'; else the newest *handoff*.md under scratch/. A note with sections still empty is said to be unfinished, with how many.

SessionStart gives back, after a /clear, a compaction (rebuilt from the transcript first) or at a fresh start: the
packet (at a fresh start only while the tree has uncommitted changes and the packet is under two hours old), and,
from the note, its resume sections whole (Start here, Read first, Where the work stands, Open gates, First
commands, Only <owner> can do, Closed: do not reopen) with the last 3 typed prompts, and one line naming every
other section by size and lines, so the session reads one section rather than the whole note. A note is named at a
fresh start at any age under a week, stale packet or clean tree. The pointer is marked offered_to this session, so
layout.project's guard prints no second copy. After a /clear, a prompt cache.handoff held at a cold return
(<git dir>/ghm-return-prompt.txt) is handed over when under 15 minutes old, then deleted. Every line from code.
Standard library only; copied alone into a repo, so it asks git for its folder itself.

With GHM_PACKET=brief in the settings' env (the piece packet.handbrief sets it) the same facts are laid out as ops-lean's handbrief: L0, Now, Changed,
Open, Files, Do not redo. Each part has its own byte allowance, so the last part is never the one cut off, and the
whole stays under 1,470 bytes: 600 tokens at 2.45 bytes a token, the densest this repo has measured. "Do not
redo" is the commits made since the session began, worded "closed" and "never": in Max's fresh-reader test those
words were read right 14 times of 14 where "seal" and "refuse" were read right 12 of 14.
"""

import json
import os
import re
import shutil
import subprocess
import sys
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

FRESH, CAP, WEEK, PACK, RETURNED = 2 * 3600, 2000, 7 * 86400, 6000, 15 * 60
HANDOFFS = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")     # where cache.handoff writes and layout.project reads
PARTS = {"L0": 120, "Now": 520, "Changed": 180, "Open": 300, "Files": 150, "Do not redo": 200}     # bytes; 1,470 together
POINTER, PROMPT, READER = "ghm-handoff-pointer.json", "ghm-return-prompt.txt", "ghm-packet-reader.json"
DATED, EMPTY = re.compile(r"^\d{4}-\d\d-\d\d_.*\.md$"), "(to write)"
NOT_TYPED = ("<", "[SYSTEM", "Base directory for this skill", "Stop hook feedback")
TALLY = re.compile(r"\b\d+ (passed|failed|errors?|skipped|xfailed|xpassed)\b|\bRan \d+ tests?\b")
RESUME = ("Start here", "Read first", "Where the work stands", "Open gates", "First commands", "Only * can do", "Closed: do not reopen*")


def git(repo: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def home(told: dict) -> Path:
    """The repo a session belongs to: the project folder Claude Code names, else the top of the git tree the
    session is in, else its folder. Never the folder a session happened to cd into."""
    named = os.environ.get("CLAUDE_PROJECT_DIR")
    if named and Path(named).is_dir():
        return Path(named).resolve()
    cwd = Path(told.get("cwd") or ".")
    top = git(cwd, "rev-parse", "--show-toplevel") if cwd.is_dir() else ""
    return Path(top or cwd).resolve()


def saved_at(repo: Path) -> Path | None:
    """Where the packet lives: ghm-packet.md in the repo's git folder (a worktree's own), or None outside git."""
    found = git(repo, "rev-parse", "--absolute-git-dir")
    return Path(found) / "ghm-packet.md" if found else None


def typed(row: dict) -> str:
    """What a person typed in this row, or '' when the row is a hook's, a summary's, a skill's or a tool's."""
    if row.get("type") == "attachment" and (row.get("attachment") or {}).get("type") == "queued_command":
        text = str(row["attachment"].get("prompt") or "")
    elif row.get("type") == "user" and not row.get("isMeta") and not row.get("isCompactSummary") and "toolUseResult" not in row:
        content = (row.get("message") or {}).get("content")
        text = content if isinstance(content, str) else "\n".join(
            b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"
            and not b.get("text", "").lstrip().startswith(("<", "[SYSTEM")))
    else:
        return ""
    text = text.strip()
    return "" if text.startswith(NOT_TYPED) or "cache.handoff:" in text else text


def lines_from(path: str, start: int) -> tuple[list[dict], int]:
    """The whole rows from byte `start` on, and the byte after the last whole one. A start inside a row skips it.
    A last row with no newline after it is read when it parses whole, but `end` stays before it, so the next stop
    reads it again (it may still be being written)."""
    rows, end = [], start
    try:
        with open(path, "rb") as file:
            file.seek(max(0, start - 1))
            if start:
                file.readline()                      # the rest of the row the start fell in ('' when it fell on a row's end)
            end = file.tell()
            for raw in file:
                last = not raw.endswith(b"\n")      # a row still being written, or a file with no final newline
                end += 0 if last else len(raw)
                if b'"user"' in raw or b'"assistant"' in raw or b"queued_command" in raw:
                    try:
                        rows.append(json.loads(raw))
                    except ValueError:
                        pass
    except (OSError, TypeError):
        pass
    return rows, end


def mark(path: str, offset: int) -> str:
    """The 64 bytes before `offset`: a transcript rewritten since the last stop no longer has them there."""
    try:
        with open(path, "rb") as file:
            file.seek(max(0, offset - 64))
            return file.read(min(64, offset)).decode("utf-8", "replace")
    except OSError:
        return ""


def scan(rows: list[dict], facts: dict) -> dict:
    for row in rows:
        text = typed(row)
        if text:
            facts["asked"] = text
            before = facts.get("typed", [])
            facts["typed"] = (before + [text] * (not before or before[-1] != text))[-3:]   # a row read again is one prompt
        content = (row.get("message") or {}).get("content")
        if row.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and block.get("text", "").strip():
                    facts["said"] = block["text"]
                if block.get("type") == "tool_use":
                    for name in _writes(block):
                        if name and name not in facts["edited"]:
                            facts["edited"].append(name)
    return facts


def session(path: str | None, keep: Path | None = None) -> dict:
    """The last prompt typed, the last thing said, the files edited (in order) and the last 3 prompts typed: read on
    from where `keep` says the last stop stopped, or walking back from the end to the last typed prompt."""
    blank = {"asked": "", "said": "", "edited": [], "typed": []}
    if not path:
        return blank
    try:
        size = os.path.getsize(path)
    except OSError:
        return blank
    try:
        have = json.loads(keep.read_text(encoding="utf-8")) if keep and keep.is_file() else {}
    except (OSError, ValueError):
        have = {}
    offset = int(have.get("offset") or 0) if have.get("transcript") == str(path) else 0
    if 0 < offset <= size and have.get("mark") == mark(path, offset):
        rows, end = lines_from(path, offset)
        facts = scan(rows, {**blank, **{k: have[k] for k in blank if k in have}})
    else:
        tail = 1 << 20
        while True:
            rows, end = lines_from(path, max(0, size - tail))
            facts = scan(rows, {**blank, "edited": [], "typed": []})
            if facts["asked"] or tail >= size:
                break
            tail *= 8
    if keep:
        try:
            whole = keep.with_name(f"{keep.name}.{os.getpid()}.tmp")
            whole.write_text(json.dumps({"transcript": str(path), "offset": end, "mark": mark(path, end), **facts}), encoding="utf-8")
            os.replace(whole, keep)
        except OSError:
            pass
    return facts


def transcript(path: str | None) -> tuple[str, str, list[str]]:
    """(the last prompt typed, the last thing said, the files edited in order): session()'s facts, read whole, for the
    pieces that call state_packet as a library (packet.delta, packet.receipts)."""
    facts = session(path)
    return facts["asked"], facts["said"], facts["edited"]


def began(path: str | None) -> str:
    """When the session began, as its transcript's first line says; '' when it cannot be read."""
    try:
        with open(path, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if '"timestamp"' in line:
                    return str(json.loads(line).get("timestamp") or "")
    except (OSError, TypeError, ValueError):
        pass
    return ""


def repos(repo: Path) -> list[Path]:
    """The repos the packet speaks for: the repo itself, or, for a folder of repos with no commit of its own (a
    session with several repos starts there: presetGHM apply --local), each repo in it."""
    inner = sorted(c for c in repo.iterdir() if (c / ".git").exists()) if repo.is_dir() else []
    return inner if inner and not git(repo, "log", "-1", "--format=%h") else [repo]


def state(repo: Path, since: str = "") -> dict:
    """Per repo: one line each for where it stands, what is uncommitted, what differs, what was closed."""
    out = {"at": [], "open": [], "diff": [], "done": []}
    for one in repos(repo):
        name = f"{one.name}: " if one != repo else ""
        status = git(one, "status", "--short").splitlines()
        out["at"].append(f"{name}{git(one, 'branch', '--show-current') or '?'} at {git(one, 'log', '-1', '--format=%h %s')[:90]}")
        out["open"].append(f"{name}uncommitted ({len(status)}): {'; '.join(status[:15])}{' …' if len(status) > 15 else ''}")
        out["diff"].append(f"{name}{git(one, 'diff', '--shortstat') or 'none'}")
        if since:
            out["done"] += [name + line for line in git(one, "log", f"--since={since}", "--format=%h %s").splitlines()]
    return out


def last_test(repo: Path) -> str:
    """The last test run's tally as trim.pointer saved it; '' when the saved text is not a test tally."""
    test = repo / "scratch" / "out" / "last-test.txt"
    try:
        text = test.read_text(encoding="utf-8", errors="replace") if test.is_file() else ""
    except OSError:
        text = ""
    return text if TALLY.search(text) else ""


def brief(repo: Path, transcript_path: str | None = None, keep: Path | None = None) -> str:
    """The same facts as packet(), in the handbrief's six parts, each cut to its own allowance."""
    facts = session(transcript_path, keep)
    root = repo.resolve()
    names = [Path(p).resolve().relative_to(root).as_posix() if Path(p).resolve().is_relative_to(root) else p for p in facts["edited"]]
    now = state(repo, began(transcript_path))
    done = now["done"]
    test = last_test(repo)
    said_parts = {
        "L0": f"{root.name} on " + " | ".join(now["at"]),
        "Now": f"task as last typed: {facts['asked'] or '(none found)'} / last said: {facts['said'] or '(none)'}",
        "Changed": " | ".join(now["diff"]).replace("none", "nothing uncommitted differs") if len(now["diff"]) == 1
                   else " | ".join(now["diff"]),
        "Open": " | ".join(now["open"]) + (f"; last test run: {test}" if test else ""),
        "Files": f"{', '.join(names[-8:]) or 'none edited'} (the tree is the authority, not this note)",
        "Do not redo": ("closed, never do again: " + "; ".join(done)) if done else "nothing closed by a commit yet",
    }
    head = f"# Handbrief (by code, {time.strftime('%Y-%m-%d %H:%M')}; nothing in it is a model's claim)"
    return "\n".join([head] + [f"{name}: {short(said_parts[name], size - len(name) - 6)}" for name, size in PARTS.items()])


def short(text: str, size: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= size else text[:size] + " …"


def ends(text: str, size: int, where: str | None = None) -> str:
    """`text` in `size` characters, its start and its end: a long task's last lines are most often what to do now
    and where to leave the rest ("Do 1 and 2 now; leave a handoff in scratch/"), and a cut at the start alone lost
    them (the wide-resume task, 3,000 characters, kept its first change only). Says where the whole text is."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= size:
        return text
    tail = size * 2 // 5
    return (f"{text[:size - tail]} … [{len(text) - size} characters left out"
            f"{f'; the whole task is in {where}' if where else ''}] … {text[-tail:]}")


def same(a, b) -> bool:
    """Whether two paths name one folder, links and letter case (where the system ignores it) aside."""
    return os.path.normcase(os.path.realpath(str(a))) == os.path.normcase(os.path.realpath(str(b)))


def front(text: str) -> dict:
    """A note's front matter, its values read as JSON where quoted."""
    found = {}
    if text.startswith("---"):
        for line in text[3:].split("\n---", 1)[0].splitlines():
            key, colon, value = line.partition(":")
            if colon and key.strip():
                try:
                    found[key.strip()] = json.loads(value.strip())
                except ValueError:
                    found[key.strip()] = value.strip()
    return found


def folders(repo: Path) -> list[Path]:
    """Where handoff notes may be: GHM_HANDOFF_DIR (~ and a path relative to the repo allowed), the known folders, vaults."""
    named = os.environ.get("GHM_HANDOFF_DIR")
    place = Path(os.path.expanduser(named)) if named else None
    have = [place if place.is_absolute() else repo / place] if place else []
    have += [repo / known for known in HANDOFFS]
    have += sorted(repo.glob("*/vaults/*handoffs")) + sorted(repo.glob("vaults/*handoffs"))
    return [p for p in have if p.is_dir()]


def handoff(repo: Path) -> tuple[Path, dict] | None:
    """This repo's handoff note under a week old, and the pointer when the pointer named it: the pointer's note, else
    the newest finished dated note naming this repo, else the newest *handoff*.md in scratch/."""
    keep = saved_at(repo)
    try:
        named = json.loads((keep.parent / POINTER).read_text(encoding="utf-8")) if keep else {}
    except (OSError, ValueError):
        named = {}
    path = Path(str(named.get("file") or "")) if isinstance(named, dict) else Path("")
    if named and path.name and path.is_file() and (not named.get("repo") or same(named["repo"], repo)) \
            and time.time() - (named.get("at") or path.stat().st_mtime) < WEEK:
        return path, named
    picked = []
    for place in folders(repo):
        picked += [p for p in place.glob("*.md") if DATED.match(p.name)]
    for path in sorted(picked, key=lambda p: p.name, reverse=True):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if EMPTY not in text and same(front(text).get("repo") or "/nowhere/at/all", repo) and time.time() - path.stat().st_mtime < WEEK:
            return path, {}
    # else any *handoff*.md a session left in scratch/, where tasks often ask for it (before 2026-11-30 never named)
    left = sorted((n for n in (repo / "scratch").rglob("*.md") if "handoff" in n.name.lower()),
                  key=lambda n: n.stat().st_mtime) if (repo / "scratch").is_dir() else []
    return (left[-1], {}) if left and time.time() - left[-1].stat().st_mtime < WEEK else None


def sections(text: str) -> list[tuple[str, str, int, int]]:
    """A note cut at its `## ` headings: (title, body without comments, first line, last line), lines counted from 1."""
    found, title, body, first = [], None, [], 0
    lines = text.replace("\r", "").split("\n")
    for n, line in enumerate(lines + ["## "], 1):
        if line.startswith("## ") or n == len(lines) + 1:
            if title is not None:
                found.append((title, re.sub(r"<!--.*?-->", "", "\n".join(body), flags=re.S).strip(), first, n - 1))
            title, body, first = line[3:].strip(), [], n
        elif title is not None:
            body.append(line)
    return found


def unwritten(body: str) -> bool:
    return not body or body == EMPTY


def unfinished(text: str) -> str:
    """'unfinished: N sections empty', or '' for a note with every section written."""
    empty = sum(EMPTY in body for _, body, *_ in sections(text))
    return f"unfinished: {empty} section{'s' * (empty != 1)} empty" if empty else ""


def resume(path: Path, named: dict) -> str:
    """The note's resume sections whole, its last 3 typed prompts, and one line naming the rest by size and lines."""
    import fnmatch
    text = path.read_text(encoding="utf-8", errors="replace")
    parts = sections(text)
    written = unfinished(text) or "finished"
    out = [f"# Handoff note {path.as_posix()} ({written}; {int((time.time() - path.stat().st_mtime) // 3600)} h old)"]
    used, rest, prompts = 0, [], []
    for title, body, first, last in parts:
        if title.startswith("By code"):
            listed = body.split("### ", 2)
            asked = listed[1] if len(listed) > 1 and listed[1].startswith("Everything") else ""
            prompts = [line for line in asked.splitlines() if re.match(r"^\d+\. ", line)]
        elif any(fnmatch.fnmatchcase(title, want) for want in RESUME):
            if unwritten(body) or (title == "Start here" and body.count(EMPTY) >= 3):
                continue
            room = PACK - used - 900
            piece = f"## {title}\n{body}" if len(body) <= room else f"## {title}\n{body[:max(room, 200)]} … (cut; lines {first}-{last} of the note)"
            out.append(piece)
            used += len(piece)
        elif not unwritten(body):
            rest.append(f"{title} ({len(body.encode()):,} B, lines {first}-{last})")
    if prompts:
        out.append(f"Last {min(3, len(prompts))} prompts typed (of {len(prompts)}):\n" + "\n".join(short(p, 300) for p in prompts[-3:]))
    if rest:
        out.append("Other sections, read one only when needed (Read the note with offset and limit): " + "; ".join(rest))
    whole = "\n".join(out)
    return whole if len(whole) <= PACK else whole[:PACK] + " …"


def packet(repo: Path, transcript_path: str | None = None, keep: Path | None = None) -> str:
    facts = session(transcript_path, keep)
    now = state(repo)
    root = repo.resolve()
    rel = lambda p: Path(p).resolve().relative_to(root).as_posix() if Path(p).resolve().is_relative_to(root) else p  # noqa: E731
    lines = [f"# State packet (by code, {time.strftime('%Y-%m-%d %H:%M')}; not a summary, nothing in it is a model's claim)",
             # 500 lost the task's later half (ticket 21-e1); 1200 from the start alone lost its end (2026-11-30)
             f"task, as last typed: {ends(facts['asked'], 1200, transcript_path) or '(none found)'}",
             f"last said: {short(facts['said'], 400) or '(none)'}",
             f"edited this session: {', '.join(rel(p) for p in facts['edited'][-15:]) or 'nothing'}",
             *[f"git: {line}" for line in now["at"]], *now["open"], *[f"diff: {line}" for line in now["diff"]]]
    test = last_test(repo)
    if test:
        lines.append("last test run: " + short(test, 300))
    plan = repo / "docs" / "60-plans" / "ACTIVE.md"
    if plan.is_file():
        open_items = [l.strip() for l in plan.read_text(encoding="utf-8", errors="replace").splitlines()
                      if l.strip().startswith("- [ ]")][:6]
        if open_items:
            lines.append("plan, open: " + " | ".join(short(i[5:], 90) for i in open_items))
    found = handoff(repo)
    if found:                                                         # second line, so the cap never cuts it
        empty = unfinished(found[0].read_text(encoding="utf-8", errors="replace"))
        lines.insert(1, f"handoff note ({int((time.time() - found[0].stat().st_mtime) // 3600)} h old"
                        f"{'; ' + empty if empty else ''}): {found[0].as_posix()} ; read it first.")
    lines.append("Go on from here: check the files named above, not the whole repo.")
    text = "\n".join(lines)
    return text if len(text) <= CAP else text[:CAP] + " …"


def offered(keep: Path, named: dict, who: str) -> None:
    """Mark the pointer's note as offered to this session, so no other start hook prints it again."""
    if not named or named.get("offered_to") == who:
        return
    try:
        path = keep.parent / POINTER
        whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        whole.write_text(json.dumps({**named, "offered_to": who}) + "\n", encoding="utf-8")
        os.replace(whole, path)
    except OSError:
        pass


def reply(told: dict, as_brief: bool = False) -> dict | None:
    repo = home(told)
    saved = saved_at(repo)
    if saved is None:
        return None
    keep = saved.with_name(READER)
    write = lambda: saved.write_text((brief if as_brief else packet)(repo, told.get("transcript_path"), keep), encoding="utf-8",
                                         errors="replace")  # noqa: E731   a lone surrogate typed is written as '?', not lost with the rest
    event, source = told.get("hook_event_name"), told.get("source")
    if event == "Stop":
        write()
        return None
    if event != "SessionStart" or source not in ("clear", "compact", "startup"):
        return None
    if source == "compact" and told.get("transcript_path"):
        write()                                                       # the summary is not the task: rebuild from the rows
    given = []
    fresh = saved.is_file() and time.time() - saved.stat().st_mtime < FRESH and any(git(one, "status", "--short") for one in repos(repo))
    found = handoff(repo)
    if saved.is_file() and (source in ("clear", "compact") or fresh):
        text = saved.read_text(encoding="utf-8", errors="replace")
        given.append("\n".join(l for l in text.splitlines() if not (found and l.startswith("handoff note ("))))
    if found:
        given.append(resume(*found))
        offered(saved, found[1], str(told.get("session_id") or "?"))
    held = saved.with_name(PROMPT)
    if source == "clear" and held.is_file():
        try:
            age, prompt = time.time() - held.stat().st_mtime, held.read_text(encoding="utf-8", errors="replace").strip()
            held.unlink()
        except OSError:
            age, prompt = RETURNED, ""
        if prompt and age < RETURNED:
            given.append(f"The prompt cache.handoff held before this /clear ({int(age // 60)} min ago), not yet acted on. "
                         f"When the user says go, act on it:\n{prompt}")
    if not given:
        return None
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n\n".join(given)}}


def section(note: str, title: str) -> str:
    """One section of a note, whole: the fetch the resume line offers."""
    for name, body, first, last in sections(Path(note).read_text(encoding="utf-8", errors="replace")):
        if name.lower().startswith(title.lower()):
            return f"## {name}  (lines {first}-{last})\n{body}"
    return f"no section starting {title!r} in {note}"


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    held_env = {k: os.environ.pop(k) for k in ("CLAUDE_PROJECT_DIR", "GHM_HANDOFF_DIR") if k in os.environ}    # each case names its own
    run = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True)  # noqa: E731
    run("init", "-q"); run("config", "user.email", "t@t"); run("config", "user.name", "t")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    run("add", "a.py"); run("commit", "-q", "-m", "start")
    (repo / "a.py").write_text("x = 2\n", encoding="utf-8")
    log = repo.parent / (repo.name + ".jsonl")
    events = [{"type": "user", "message": {"content": "Add rsi to bars.py and make the tests pass"}},
              {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit",
                                                            "input": {"file_path": str(repo / "a.py")}}]}},
              {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}, "toolUseResult": {}},
              {"type": "assistant", "message": {"content": [{"type": "text", "text": "rsi done; streak next."}]}}]
    log.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    stop = lambda **more: reply({"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log), **more})  # noqa: E731
    stop()
    saved = saved_at(repo)
    text = saved.read_text(encoding="utf-8") if saved and saved.is_file() else ""
    for want in ("Add rsi to bars.py", "streak next", "a.py", "M a.py", "1 file changed"):
        bad += [f"the packet lacks {want!r}"] * (want not in text)
    bad += ["the packet is in the tree"] * (any(p.name == "ghm-packet.md" for p in repo.iterdir()))
    bad += ["the packet is over its cap"] * (len(text) > CAP + 2)
    given = lambda source, **more: reply({"hook_event_name": "SessionStart", "cwd": str(repo), "source": source, **more})  # noqa: E731
    bad += ["a /clear did not get the packet"] * (not given("clear"))
    bad += ["a fresh start with work in flight did not get it"] * (not given("startup"))
    bad += ["a resume was given it (its context is whole)"] * (given("resume") is not None)

    # r04 A1-A4: what is not typed is never the task
    def task_after(*rows: dict) -> str:
        with open(log, "a", encoding="utf-8") as file:
            file.write("".join(json.dumps(r) + "\n" for r in rows))
        stop()
        return next((l for l in saved.read_text(encoding="utf-8").splitlines() if l.startswith("task, as last typed")), "")
    held = {"type": "user", "message": {"content": "Stop hook feedback:\ncache.handoff: write the handoff now"}, "isMeta": False}
    bad += ["A1: a held stop's feedback was taken as the task"] * ("Add rsi" not in task_after(held))
    summary = {"type": "user", "isCompactSummary": True, "message": {"content": "This session is being continued from a previous one."}}
    bad += ["A2: a compaction summary was taken as the task"] * ("Add rsi" not in task_after(summary))
    skill = {"type": "user", "message": {"content": [{"type": "text", "text": "Base directory for this skill: /x\n# Skill"}]}}
    bad += ["A3: a skill's body was taken as the task"] * ("Add rsi" not in task_after(skill))
    queued = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "also add streak to bars.py"}}
    bad += ["A4: a prompt queued while the session worked was not read"] * ("also add streak" not in task_after(queued))
    meta = {"type": "user", "isMeta": True, "message": {"content": "Caveat: the messages below were generated by the user"}}
    bad += ["a meta row was taken as the task"] * ("also add streak" not in task_after(meta))

    # the tail read: the second stop reads only what was added, and the edited list survives it
    keep = saved.with_name(READER)
    kept = json.loads(keep.read_text(encoding="utf-8")) if keep.is_file() else {}
    bad += ["the reader did not keep where it stopped"] * (kept.get("offset") != log.stat().st_size or "a.py" not in str(kept.get("edited")))
    big = repo.parent / (repo.name + "-big.jsonl")
    with open(big, "w", encoding="utf-8") as file:
        file.write(json.dumps({"type": "user", "message": {"content": "the first task, long ago"}}) + "\n")
        file.write(json.dumps({"type": "user", "message": {"content": "Build the streak indicator"}}) + "\n")
        pad = json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "x" * 1000}]}}) + "\n"
        file.write(pad * 3000)                                            # 3 MB of replies after the last typed prompt
    walked = session(str(big))
    bad += ["walking back from the end did not find the last typed prompt"] * (walked["asked"] != "Build the streak indicator")

    # the last test line: only a tally is one
    (repo / "scratch" / "out").mkdir(parents=True)
    (repo / "scratch" / "out" / "last-test.txt").write_text("hello from a grep", encoding="utf-8")
    stop()
    bad += ["text that is not a test tally was named the last test run"] * ("last test run" in saved.read_text(encoding="utf-8"))
    (repo / "scratch" / "out" / "last-test.txt").write_text("1 failed, 41 passed in 2.0s  (pytest)", encoding="utf-8")
    stop()
    bad += ["a test tally was not named"] * ("last test run: 1 failed" not in saved.read_text(encoding="utf-8"))
    shutil.rmtree(repo / "scratch")

    # repo from CLAUDE_PROJECT_DIR, else the git top, never the folder cd'ed into
    (repo / "sub").mkdir()
    bad += ["a session in a subfolder was not given the repo's packet"] * (
        not reply({"hook_event_name": "SessionStart", "cwd": str(repo / "sub"), "source": "clear"}))
    os.environ["CLAUDE_PROJECT_DIR"] = str(repo)
    bad += ["CLAUDE_PROJECT_DIR was not the repo"] * (
        not reply({"hook_event_name": "SessionStart", "cwd": tempfile.mkdtemp(), "source": "clear"}))
    os.environ.pop("CLAUDE_PROJECT_DIR")

    # compaction: the packet is rebuilt from the transcript, not left at the last stop's
    saved.write_text("# State packet\ntask, as last typed: stale", encoding="utf-8")
    after = given("compact", transcript_path=str(log))
    bad += ["after a compaction the packet was not rebuilt"] * ("also add streak" not in json.dumps(after))

    # r21, r04 J: VAULT.md beside a dated note; another repo's note; the pointer first; r28: a 3-hour-old packet at startup
    notes = repo / "handoffs"
    notes.mkdir()
    (notes / "VAULT.md").write_text("# vault\nread me first", encoding="utf-8")
    other = notes / "2026-11-25_101010_bbbbbbbb_handoff.md"
    other.write_text(f'---\nrepo: "{(repo.parent / "elsewhere").as_posix()}"\n---\n# Handoff: theirs\n', encoding="utf-8")
    mine = notes / "2026-11-24_090000_aaaaaaaa_handoff.md"
    body = [f"---\nrepo: {json.dumps(repo.resolve().as_posix())}\nstatus: \"finished\"\n---", "", "# Handoff: rsi", "",
            "## Start here", "", "<!-- three lines -->", "- State: rsi landed", "- Read first: bars.py", "- First command: pytest", "",
            "## By code (taken from the transcript)", "", "### Everything the owner typed this session, in order (4)", "",
            '1. "one"', '2. "two"', '3. "three"', '4. "four"', "", "### Commits", "", "<!-- end of the block written by code -->", "",
            "## Goal, in the owner's words", "", "<!-- one sentence -->", "rsi in bars", "",
            "## Where the work stands", "", "- rsi: seen live", "",
            "## Forks", "", "- took A over B; CODE-FORK-77", "",
            "## Closed: do not reopen unless", "", "- B: closed", "",
            "## Only the owner can do", "", "- merge", "",
            "## Open gates", "", "<!-- what -->", ""]
    mine.write_text("\n".join(body), encoding="utf-8")
    old = time.time() - 3 * 3600
    os.utime(saved, (old, old))
    run("commit", "-q", "-am", "done")                                  # a clean tree and a stale packet
    start = json.dumps(given("startup", session_id="new1"))
    bad += ["r28: a 3-hour-old packet on a clean tree named no note at startup"] * (mine.as_posix() not in start)
    bad += ["r21: VAULT.md was named, or another repo's note"] * ("VAULT" in start or other.name in start)
    bad += ["the resume sections were not given whole"] * any(w not in start for w in ("rsi: seen live", "B: closed", "- merge", "Read first: bars.py"))
    bad += ["the last 3 typed prompts were not given"] * (not all(w in start for w in ('two', 'three', 'four')) or '1. \\"one' in start)
    bad += ["a section not shown is not named with its lines"] * ("Forks (" not in start or "CODE-FORK-77" in start)
    bad += ["an empty section was given"] * ("## Open gates" in start)
    bad += ["a stale packet on a clean tree was given"] * ("# State packet" in start)
    bad += ["the section fetch does not give the section"] * ("CODE-FORK-77" not in section(str(mine), "Forks"))
    unfinished = notes / "2026-11-26_000000_cccccccc_handoff.md"
    unfinished.write_text(f"---\nrepo: {json.dumps(repo.resolve().as_posix())}\n---\n## Forks\n\n{EMPTY}\n", encoding="utf-8")
    bad += ["the fallback picked a note with sections left to write"] * (handoff(repo)[0] != mine)
    pointed = notes / "2026-11-20_000000_dddddddd_handoff.md"
    pointed.write_text(f"---\nrepo: {json.dumps(repo.resolve().as_posix())}\n---\n## Start here\n\n- State: pointed\n- Read first: x\n- First command: y\n## Forks\n\n{EMPTY}\n",
                       encoding="utf-8")
    (saved.parent / POINTER).write_text(json.dumps({"session": "s1", "file": pointed.as_posix(), "repo": repo.resolve().as_posix(),
                                                    "finished": True, "at": int(time.time()), "offered_to": ""}) + "\n", encoding="utf-8")
    start = json.dumps(given("clear", session_id="new2"))
    bad += ["the pointer's note was not the one named"] * ("State: pointed" not in start)
    bad += ["an unfinished note did not say so"] * ("unfinished: 1 section empty" not in start)
    marked = json.loads((saved.parent / POINTER).read_text(encoding="utf-8"))
    bad += ["the pointer was not marked offered_to the new session"] * (marked.get("offered_to") != "new2" or set(marked) != {
        "session", "file", "repo", "finished", "at", "offered_to"})
    elsewhere = Path(tempfile.mkdtemp())
    (elsewhere / mine.name).write_text(mine.read_text(encoding="utf-8").replace("rsi landed", "rsi in the vault"), encoding="utf-8")
    (saved.parent / POINTER).unlink()
    os.environ["GHM_HANDOFF_DIR"] = str(elsewhere)
    bad += ["GHM_HANDOFF_DIR was not read first"] * ("rsi in the vault" not in json.dumps(given("startup")))
    os.environ.pop("GHM_HANDOFF_DIR")

    # item 10: the prompt held at a cold return is handed over after /clear, once, when under 15 minutes old
    (saved.parent / PROMPT).write_text("rename streak to run_length", encoding="utf-8")
    bad += ["the held prompt was not handed over after /clear"] * ("rename streak to run_length" not in json.dumps(given("clear")))
    bad += ["the held prompt was handed over twice"] * ((saved.parent / PROMPT).exists() or "run_length" in json.dumps(given("clear")))
    (saved.parent / PROMPT).write_text("an old prompt", encoding="utf-8")
    os.utime(saved.parent / PROMPT, (time.time() - 20 * 60,) * 2)
    bad += ["a held prompt over 15 minutes old was handed over"] * ("an old prompt" in json.dumps(given("clear")))
    (saved.parent / PROMPT).write_text("not at startup", encoding="utf-8")
    bad += ["a held prompt was handed over at a start that was not a /clear"] * ("not at startup" in json.dumps(given("startup")))

    for path in notes.iterdir():
        path.unlink()
    os.utime(saved, (old, old))
    bad += ["a fresh start on a clean tree was given an old packet"] * (given("startup") is not None)
    bad += ["outside git it did something"] * (reply({"hook_event_name": "Stop", "cwd": tempfile.mkdtemp()}) is not None)
    events[0]["timestamp"] = "2020-01-01T00:00:00Z"
    events[0]["message"]["content"] = "Add rsi to bars.py " + "and say why " * 200
    log.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    stop_brief = {"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log)}
    reply(stop_brief, as_brief=True)
    note = saved.read_text(encoding="utf-8")
    bad += [f"the handbrief is {len(note.encode())} bytes, over 1,470"] * (len(note.encode()) > sum(PARTS.values()) + 80)
    bad += [f"the handbrief lacks its part {name}" for name in PARTS if f"\n{name}: " not in note]
    bad += ["a long task cut off the handbrief's last part"] * ("closed, never do again: " not in note or "done" not in note.splitlines()[-1])
    bad += ["a shrunk transcript was read on from the old place"] * ("say why" not in note)
    bad += ["a /clear did not get the handbrief"] * ("# Handbrief" not in json.dumps(given("clear")))
    summary = {"type": "user", "isCompactSummary": True, "message": {"content": "This session is being continued"}}
    log.write_text("\n".join(json.dumps(e) for e in events + [summary]), encoding="utf-8")
    bad += ["after a compaction the task as typed was the summary"] * (not transcript(str(log))[0].startswith("Add rsi"))
    events[0]["message"]["content"] = "Do change 1 first. " + "then more " * 300 + "Leave a handoff in scratch/ now."
    log.write_text("\n".join(json.dumps(e) for e in events), encoding="utf-8")
    reply({"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log)})
    text = saved.read_text(encoding="utf-8")
    bad += ["a long task lost its end in the packet"] * ("Leave a handoff in scratch/ now." not in text)
    bad += ["a long task lost its start in the packet"] * ("Do change 1 first." not in text)
    bad += ["a cut task did not say where the whole is"] * (str(log) not in text)
    bad += ["the packet is over its cap"] * (len(text) > CAP + 2)
    told_dir = os.environ.pop("GHM_HANDOFF_DIR", None)
    (repo / "scratch").mkdir(exist_ok=True)
    (repo / "scratch" / "handoff.md").write_text("left: change 3\n", encoding="utf-8")
    bad += ["a handoff in scratch/ was not named"] * ("scratch/handoff.md ; read it first" not in packet(repo, str(log)))
    if told_dir is not None:
        os.environ["GHM_HANDOFF_DIR"] = told_dir
    top = Path(tempfile.mkdtemp())                        # a folder of repos (a multi-repo session's folder)
    subprocess.run(["git", "init", "-q", str(top)], capture_output=True)
    shutil.move(str(repo), str(top / "one"))
    many = packet(top)
    bad += [f"a folder of repos did not name the repo inside: {many!r}"] * (
        "git: one: " not in many or "one: uncommitted" not in many or "one:" not in brief(top))
    os.environ.update(held_env)
    for item in bad:
        print("  " + item)
    print("STATE PACKET FAILED" if bad else f"STATE PACKET OK ({len(text)} bytes)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["now"]:
        print(packet(Path(sys.argv[2] if len(sys.argv) > 2 else ".")))
        sys.exit(0)
    if sys.argv[1:2] == ["section"] and len(sys.argv) > 3:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(section(sys.argv[2], sys.argv[3]))
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"), as_brief=os.environ.get("GHM_PACKET") == "brief")
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # a packet that cannot be made is no reason to stop a session
        pass
    sys.exit(0)
