"""The handoff organ, read six ways. A handoff is a baton, not a diary: what was proven (with receipts), the exact
next step a session can start on, and what only Max can do. It names the baton it took over from.

Reads brain/handoffs/ (open notes) and brain/handoffs/archive/ (closed ones). Prints; edits nothing, except `new`
(writes a fresh note) and `resume` / `close` (change that note's one Status line). Standard library only; runs on the PC,
in the cloud and on Linux (brain/pulse_brief.py is the PC's session-start hook; this needs no PC-only variable).

  python brain/handoff.py brief            the open heads, each with its next step: read this before the notes
  python brain/handoff.py max              what only Max can do, each item once, across every open note
  python brain/handoff.py check [NOTE..]   the note's receipts tested now: commit shas, repo paths, "root == origin/main"
  python brain/handoff.py lint [NOTE..]    does the note keep the baton shape; exit 1 names what is missing
  python brain/handoff.py lessons          lines marked worth keeping in any note, open or archived, with their source
  python brain/handoff.py chain            which note continues which; a head is the live state of its line of work
  python brain/handoff.py new "TITLE" [--session ID] [--slug WORD]   a fresh note in the shape every view reads
  python brain/handoff.py resume NOTE | close NOTE [--by ID]         flip the Status line, in git, so every machine sees it
  python brain/handoff.py measure          the before-and-after numbers in one screen
  python brain/handoff.py pulse            the few lines the session-start hook prints (brain/pulse_brief.py and
                                           pulse.ps1 -Brief both print exactly this, so the two cannot drift)
  python brain/handoff.py --selftest       runs brain/test_handoff.py

Why six views (brain/ideas/2026-11-05_handoff-six-rooms.md): Max's charter gives the brain conceptual, contextual,
concrete, constitutional, universal and technical room. chain is the concept, max the context, check the concrete,
lint, new and resume the constitution, lessons the universal, brief the technical.
Limits worth knowing: max and lessons group by word overlap, not understanding, so a group's label is its shortest
wording and a "latest:" line shows the newest wording when it adds words; an ask that only a continued note carries is
marked, not hidden.
"""
from __future__ import annotations

import argparse
import contextlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
ROOT = BRAIN.parent
HANDOFFS = BRAIN / "handoffs"

STATUS = re.compile(r"^Status:\s*([A-Za-z]+)", re.IGNORECASE)
HEADING = re.compile(r"^(#+)\s+(.*)")
# Level 2 or deeper: a title (level 1) that mentions "next step" is not the heading.
NEXT_H = re.compile(r"^#{2,}\s+.*\bnext steps?\b", re.IGNORECASE)
NEXT_LINE = re.compile(r"^\**\s*next(?: session| step)?:\s*\**\s*(.+)", re.IGNORECASE)
MAX_H = re.compile(r"^#{2,}\s+.*only max", re.IGNORECASE)
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
CONTINUES = re.compile(r"^Continues:\s*(\S+)", re.IGNORECASE)
PROSE_CONT = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in (
    r"continued? (?:the )?`?([\w.-]+\.md)`? handoff", r"continued? (?:the )?\b([0-9a-f]{8})\b handoff",
    r"continued? from `?([\w.-]+\.md)`?",
    # "Continues `brain/handoffs/X.md`, whose ..." and "Supersedes the state sections of `X.md`": a note that replaces
    # an earlier one continues it, whatever verb it used (2026-11-07: both forms went unlinked, so both stayed heads)
    r"^continues\s+`?(?:brain/handoffs/(?:archive/)?)?([\w.-]+\.md)`?",
    r"\bsupersedes\b[^`\n]{0,60}`(?:brain/handoffs/(?:archive/)?)?([\w.-]+\.md)`")]
LESSON = re.compile(r"worth keeping|^\W*(?:lessons?|gotchas?|method notes?)\b|^\*\*[^*]{0,120}\blessons?\b",
                    re.IGNORECASE)
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:_(\d{4}))?_([0-9a-z]{8})")
# A hex run of 7 to 40; not inside a word or path, and not a file name such as 335cd2e.rbf
SHA = re.compile(r"(?<![\w/])([0-9a-f]{7,40})(?![\w/]|\.\w)")
TICK = re.compile(r"`([^`\n]{2,200})`")
PATHISH = re.compile(r"^[\w./-]+$")
LINE_SUFFIX = re.compile(r":\d+(?:[-,]\d+)*$")
URLISH = re.compile(r"^(?:[\w-]+\.)+(?:com|org|net|io|ai|dev|edu|gov)(?:/|$)", re.IGNORECASE)
PC_TOP = {"users", "appdata", "temp", "windows", "programdata", "origin", "refs"}
EXT = (".py", ".md", ".toml", ".json", ".jsonl", ".txt", ".ps1", ".bat", ".sh", ".tsv", ".csv", ".yml", ".html")
PUSHED = re.compile(r"root\s*(?:==|=)\s*origin/main|nothing (?:is )?unpushed|all pushed", re.IGNORECASE)
RUNCLAIM = re.compile(r"\b\d+\s*/\s*\d+\s*(?:pass|passed|green)\b|\b\d+ passed\b", re.IGNORECASE)
REF = re.compile(r"(?<![\w&])#(\d{2,4})\b")
MARK = re.compile(r"\*\*|`")
LEAD = re.compile(r"^(?:and|then|or)\s+", re.IGNORECASE)
COLON_LEAD = re.compile(r"^(\**[^:*]{3,140}?)\**:\**\s")
AND_NEXT = re.compile(r"[A-Z0-9*`]")   # ', and' starts a new ask only when what follows starts like one
STOP = frozenset((
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how", "did", "does", "was", "were", "are", "the",
    "and", "for", "that", "this", "with", "from", "have", "has", "had", "not", "our", "you", "your", "his", "her",
    "their", "its", "can", "could", "should", "would", "will", "about", "into", "any", "all", "than", "then", "them",
    "they", "there", "here", "still", "also", "been", "being", "just", "more", "most", "some", "such", "only",
    "before", "after", "once", "each", "very", "much"))
NEAR, CONTAIN, MIN_STEMS = 0.4, 0.6, 3
BIG_NOTE = 16000
STALE_DAYS = 3          # an open head older than this, continued by nothing, is asked to be closed or continued
PULSE_HEADS = 5         # the session-start hook names at most this many heads; the rest are one count


# ---------------------------------------------------------------- reading

def stems(text: str) -> list:
    return [w[:6] for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP]


def clean(text: str, n: int = 150) -> str:
    text = " ".join(MARK.sub("", text).split())
    return text if len(text) <= n else text[: n - 3].rstrip() + "..."


def section(lines: list, head_re) -> tuple:
    """(start index, lines) under the first heading head_re matches, up to the next heading of the same or a higher
    level; start is the 0-based index of the first line after the heading, or -1 when there is no such heading."""
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if m and head_re.match(line):
            level = len(m.group(1))
            out = []
            for later in lines[i + 1:]:
                m2 = HEADING.match(later)
                if m2 and len(m2.group(1)) <= level:
                    break
                out.append(later)
            return i + 1, out
    return -1, []


def bullets(sec: list, start: int = 0) -> list:
    """[line number, text] per bullet of a section; a wrapped bullet's continuation lines are joined to it.
    start is the 0-based index of sec[0] in the note, so line numbers are the note's own (1-based)."""
    out = []
    for k, line in enumerate(sec):
        if not line.strip():
            continue
        if BULLET.match(line):
            out.append([start + k + 1, BULLET.sub("", line).strip()])
        elif out and not line.startswith("#"):
            out[-1][1] += " " + line.strip()
    return out


def lessons_of(lines: list) -> list:
    """(line number, text) for every lesson: the block under a heading or bold lead that says 'worth keeping', 'lesson',
    'gotcha' or 'method note', or the paragraph of a sentence that says 'worth keeping'."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if LESSON.search(line) and not line.lstrip().startswith("|"):
            is_head = bool(HEADING.match(line)) or line.strip().endswith((":", ":**"))
            if is_head:
                start, block = section(lines, re.compile(re.escape(line))) if HEADING.match(line) else (-1, [])
                if not block:
                    start, j = i + 1, i + 1
                    while j < len(lines) and (lines[j].strip() or j == i + 1) and not HEADING.match(lines[j]):
                        block.append(lines[j])
                        j += 1
                items = bullets(block, start)
                if not items:
                    text = " ".join(x.strip() for x in block if x.strip())
                    first = next((start + k + 1 for k, x in enumerate(block) if x.strip()), i + 1)
                    items = [[first, text]] if text else []
                out.extend((ln, text) for ln, text in items if text.strip())
                i += max(1, len(block))
            else:
                para, j = [BULLET.sub("", line.strip())], i + 1
                while j < len(lines) and lines[j].strip() and not BULLET.match(lines[j]) and not HEADING.match(lines[j]):
                    para.append(lines[j].strip())
                    j += 1
                out.append((i + 1, " ".join(para)))
                i = j
            continue
        i += 1
    return out


def load(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = text.splitlines()
    note = {"path": path, "name": path.name, "text": text, "lines": lines, "size": len(text.encode("utf-8")),
            "archived": path.parent.name == "archive", "status": "", "gittime": 0}
    try:
        note["rel"] = path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        note["rel"] = path.name
    note["title"] = next((ln.lstrip("#").strip() for ln in lines[:3] if ln.startswith("#")),
                         lines[0].strip() if lines else "")
    for ln in lines[:6]:
        m = STATUS.match(ln)
        if m:
            note["status"] = m.group(1).upper()
            break
    m = NAME.match(path.name)
    note["date"], note["hhmm"], note["session"] = (m.group(1), m.group(2) or "", m.group(3)) if m else ("", "", "")
    if not m and (d := re.match(r"(\d{4}-\d{2}-\d{2})(?:_(\d{4}))?_", path.name)):
        note["date"], note["hhmm"] = d.group(1), d.group(2) or ""     # a slug-only name still carries its date
    start, sec = section(lines, NEXT_H)
    firsts = [ln for ln in sec if ln.strip()]
    note["has_next"] = start >= 0
    note["next"] = clean(BULLET.sub("", MARK.sub("", firsts[0]).strip())) if firsts else ""
    if not note["next"]:
        for ln in lines:
            m = NEXT_LINE.match(ln.strip())
            if m:
                note["next"] = clean(m.group(1))
                break
    note["next_count"] = sum(1 for ln in sec if BULLET.match(ln))
    # For the eye only (lint still fails the note): with no next step, the first section heading is where to start.
    note["first_h"] = next((clean(m.group(2), 90) for ln in lines[1:] if (m := HEADING.match(ln))), "")
    note["has_max"] = any(MAX_H.match(ln) for ln in lines)
    mstart, msec = section(lines, MAX_H)
    note["max"] = [text for _, text in bullets(msec, mstart)]
    note["continues"] = []
    for ln in lines:
        m = CONTINUES.match(ln)
        if m:
            if m.group(1).lower() not in ("none", "-", "nothing"):
                note["continues"].append(m.group(1).strip("`"))
            break
    else:
        for pat in PROSE_CONT:
            m = pat.search(text)
            if m:
                note["continues"].append(m.group(1))
                break
    note["lessons"] = lessons_of(lines)
    return note


def git_times(folder: Path) -> dict:
    """name -> unix time of the last commit that touched it, from one git call; {} when the folder is not in the repo."""
    try:
        rel = folder.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return {}
    out, stamp = {}, 0
    for ln in git("log", "--format=%x01%ct", "--name-only", "--", rel).splitlines():
        if ln.startswith("\x01"):
            stamp = int(ln[1:] or 0)
        elif ln.strip():
            out.setdefault(Path(ln.strip()).name, stamp)
    return out


def notes(folder: Path = HANDOFFS) -> list:
    """Every note, open and archived, newest first: by the date and time in the name, then by the time of the last
    commit that touched it (file times are checkout times in a clone), then by name."""
    out = [load(p) for p in list(folder.glob("*.md")) + list((folder / "archive").glob("*.md")) if p.is_file()]
    stamps = git_times(folder) if out else {}
    for n in out:
        n["gittime"] = stamps.get(n["name"], 0)
    out.sort(key=lambda n: (n["date"], n["hhmm"], n["gittime"], n["name"]), reverse=True)
    return out


def is_open(n: dict) -> bool:
    return not n["archived"] and n["status"] in ("", "OPEN")


def resolve(ref: str, note: dict, allnotes: list) -> dict | None:
    """The note a reference names: a file name, or a session id (the newest earlier note of that session)."""
    by_name = {n["name"]: n for n in allnotes}
    if ref in by_name:
        return by_name[ref]
    if re.fullmatch(r"[0-9a-f]{8}", ref):
        earlier = [n for n in allnotes if n["session"] == ref and n is not note and
                   (n["date"], n["hhmm"], n["name"]) < (note["date"], note["hhmm"], note["name"])]
        return earlier[0] if earlier else None
    return None


def chains(allnotes: list) -> tuple:
    """parent_of[name] = the note it continues; continued[name] = the notes that continue it."""
    parent_of, continued = {}, {}
    for n in allnotes:
        for ref in n["continues"]:
            p = resolve(ref, n, allnotes)
            if p is not None and p is not n:
                parent_of[n["name"]] = p
                continued.setdefault(p["name"], []).append(n)
                break
    return parent_of, continued


def when_text(n: dict) -> str:
    """The date (and time, when the name has one) the note was written; file times are checkout times in a clone."""
    if n["date"]:
        return n["date"] + (f" {n['hhmm'][:2]}:{n['hhmm'][2:]}" if n["hhmm"] else "")
    return time.strftime("%Y-%m-%d", time.localtime(n["path"].stat().st_mtime)) + " (file time)"


def kb(n_bytes: int) -> str:
    return f"{n_bytes / 1024:.0f} KB" if n_bytes >= 1024 else f"{n_bytes} B"


# ---------------------------------------------------------------- clustering (max, lessons)

def cluster(items: list) -> list:
    """Groups of items (dicts with 'text', and 'key' when the words to compare differ from the words to show) that say
    the same thing: word-stem Jaccard >= NEAR with the group's first member, or containment >= CONTAIN when the shorter
    side has MIN_STEMS stems. Items keep their order."""
    groups = []
    for it in items:
        s = set(stems(it.get("key") or it["text"]))
        home = None
        for g in groups:
            inter = len(s & g["stems"])
            if not inter:
                continue
            small = min(len(s), len(g["stems"]))
            if inter / len(s | g["stems"]) >= NEAR or (small >= MIN_STEMS and inter / small >= CONTAIN):
                home = g
                break
        if home is None:
            groups.append({"stems": s, "members": [it]})
        else:
            home["members"].append(it)
    return groups


def _split_outside_parens(text: str, sep: str, next_re=None) -> list:
    """Split at sep outside parentheses; with next_re, only where the text after sep starts with a match."""
    parts, cur, depth, i = [], [], 0, 0
    while i < len(text):
        ch = text[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        after = text[i + len(sep):i + len(sep) + 1]
        if depth == 0 and text.startswith(sep, i) and (next_re is None or next_re.match(after)):
            parts.append("".join(cur))
            cur = []
            i += len(sep)
            continue
        cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def split_items(bullet: str) -> list:
    """One bullet may carry several asks: joined by ';', or by ', and' when the next words start like an ask, outside
    parentheses. Fragments under four words stay joined. A lead before a colon ('Buy:', 'Three items need a CPA:') is
    carried onto the later fragments for context (a long one shortened to six words); 'key' keeps the bare fragment,
    which is what clustering compares."""
    parts = [q for p in _split_outside_parens(bullet, ";") for q in _split_outside_parens(p, ", and ", AND_NEXT)]
    out = [LEAD.sub("", p.strip()).strip(" ,") for p in parts]
    out = [p for p in out if len(p.split()) >= 4]
    if len(out) > 1:
        m = COLON_LEAD.match(out[0])
        lead = MARK.sub("", m.group(1)).strip() if m else ""
        if len(lead.split()) > 8:
            lead = " ".join(lead.split()[:6]).rstrip(",;") + "..."
        if lead:
            out = [out[0]] + [p if MARK.sub("", p).lower().startswith(lead.lower()) else f"{lead}: {p}" for p in out[1:]]
    return out or [bullet]


def split_keyed(bullet: str) -> list:
    """(shown text, bare fragment) pairs: the lead carried by split_items is for the eye, not for clustering."""
    shown = split_items(bullet)
    bare = [LEAD.sub("", p.strip()).strip(" ,")
            for p in _split_outside_parens(bullet, ";") for p in _split_outside_parens(p, ", and ", AND_NEXT)]
    bare = [p for p in bare if len(p.split()) >= 4] or [bullet]
    return list(zip(shown, bare if len(bare) == len(shown) else shown, strict=True))


# ---------------------------------------------------------------- git

def git(*args, text_in: str | None = None) -> str:
    """stdout of a git command run at the repo root, or '' when git is missing or the command fails."""
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60, input=text_in, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def submodule_dirs() -> set:
    gm = ROOT / ".gitmodules"
    if not gm.is_file():
        return set()
    return {m.group(1).strip().replace("\\", "/") for m in re.finditer(r"^\s*path\s*=\s*(.+)$",
            gm.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)}


# ---------------------------------------------------------------- the views

def heads_of(allnotes: list) -> tuple:
    parent_of, continued = chains(allnotes)
    opened = [n for n in allnotes if is_open(n)]
    heads = [n for n in opened if n["name"] not in continued]
    return opened, heads, parent_of, continued


def view_brief(allnotes: list, show_all: bool = False) -> list:
    opened, heads, parent_of, continued = heads_of(allnotes)
    if not opened:
        return ["HANDOFFS   none open."]
    hidden = len(opened) - len(heads)
    tail = f", {hidden} more continued by a later note (--all shows them)" if hidden and not show_all else ""
    out = [f"HANDOFFS   {len(heads)} open head{'s' if len(heads) != 1 else ''}{tail}. Read one as soon as Max's "
           "message touches its topic, before answering; he need not say resume. Max's list: handoff.py max"]
    for n in (opened if show_all else heads):
        cont = f"  continues {parent_of[n['name']]['name']}" if n["name"] in parent_of else ""
        mark = f"  (continued by {continued[n['name']][0]['name']})" if n["name"] in continued else ""
        out.append(f"  {n['rel']}  {when_text(n)}  {kb(n['size'])}{cont}{mark}")
        out.append(f"    {clean(n['title'], 110)}")
        fallback = "(no Exact next step heading: handoff.py lint)" + (f"; start at '{n['first_h']}'" if n["first_h"] else "")
        out.append(f"    next: {n['next'] or fallback}")
        age = age_days(n)
        if n in heads and age is not None and age > STALE_DAYS:
            out.append(f"    stale: {age} days old and continued by nothing; continue it (Continues: line) or close it")
        out.append(f"    only Max: {len(n['max'])} bullet{'s' if len(n['max']) != 1 else ''}; lessons: {len(n['lessons'])}"
                   f"{'; no Status line' if not n['status'] else ''}")
    return out


def age_days(n: dict, today: float | None = None) -> int | None:
    """Whole days since the date in the note's name; None when the name carries no date."""
    if not n["date"]:
        return None
    born = time.mktime(time.strptime(n["date"], "%Y-%m-%d"))
    return int(((today or time.time()) - born) // 86400)


def resumed_names() -> set:
    """Notes a prompt already named (the PC's handoff_watch hook writes them); lower-cased file names."""
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    sdir = Path(os.environ.get("HANDOFF_STATE_DIR") or home / ".claude" / "hooks" / "state" / "handoff_watch")
    used = sdir / "resumed.txt"
    try:
        return {x.strip().lower() for x in used.read_text(encoding="utf-8-sig", errors="replace").splitlines() if x.strip()}
    except OSError:
        return set()


def view_pulse(allnotes: list, gone: set | None = None) -> list:
    """The session-start lines: open heads only (a continued note is history), minus notes a prompt already named,
    newest first, each with its next step; then one line of counts. Empty when nothing is open."""
    gone = resumed_names() if gone is None else gone
    opened, heads, _, _ = heads_of(allnotes)
    heads = [n for n in heads if n["name"].lower() not in gone]
    if not heads:
        return []
    out = [f"HANDOFFS   {len(heads)} open head{'s' if len(heads) != 1 else ''}"
           + (f" ({len(opened) - len(heads)} more open notes are continued or already named)" if len(opened) > len(heads) else "")
           + ". Read one as soon as Max's message touches its topic, before answering; he need not say resume."]
    for n in heads[:PULSE_HEADS]:
        age = age_days(n)
        stale = " STALE" if age is not None and age > STALE_DAYS else ""
        nxt = n["next"] or (f"(no next step; start at '{n['first_h']}')" if n["first_h"] else "(no next step)")
        out.append(f"  {n['rel']}  {'' if age is None else str(age) + ' d'}{stale}  {clean(nxt, 110)}")
    if len(heads) > PULSE_HEADS:
        out.append(f"  and {len(heads) - PULSE_HEADS} more: python brain/handoff.py brief")
    _, groups = max_items(allnotes)
    broken = sum(1 for n in heads if any(level == "FAIL" for level, _ in lint_note(n, allnotes)))
    rows, _ = lesson_groups(allnotes)
    loose = sum(1 for r in rows if not promoted(r["note"], r["line"]))
    out.append(f"  only Max: {len(groups)} items (handoff.py max)"
               + (f"; {broken} head(s) break the baton shape (handoff.py lint)" if broken else "")
               + (f"; {loose} lesson(s) not yet promoted (handoff.py lessons)" if loose else ""))
    return out


def max_items(allnotes: list) -> tuple:
    rows = [{"text": shown, "key": bare, "note": n}
            for n in reversed([n for n in allnotes if is_open(n)]) for b in n["max"] for shown, bare in split_keyed(b)]
    return rows, cluster(rows)


def view_max(allnotes: list) -> list:
    rows, groups = max_items(allnotes)
    opened, _, _, continued = heads_of(allnotes)
    raw = sum(len(n["max"]) for n in opened)
    if not rows:
        return ["ONLY MAX   nothing listed in the open notes."]
    out = [(f"ONLY MAX   {len(groups)} items from {raw} bullets ({len(rows)} asks after splitting) in {len(opened)} open "
            "notes, each once, most repeated first. An item said in several notes is still owed; a note's own text says "
            "why. The label is the shortest wording; 'latest' is the newest when it adds words.")]
    groups.sort(key=lambda g: (-len(g["members"]), g["members"][0]["note"]["date"]))
    for g in groups:
        m = g["members"]
        label, newest = min(m, key=lambda x: len(x["text"])), m[-1]
        first, last = m[0]["note"], m[-1]["note"]
        when = first["date"] + (f" to {last['date']}" if last["date"] != first["date"] else "")
        src = len({x["note"]["name"] for x in m})
        times = f"x{len(m)}, {src} note{'s' if src != 1 else ''}, " if len(m) > 1 else ""
        tag = "  (only in a note a later note continued)" if all(x["note"]["name"] in continued for x in m) else ""
        out.append(f"  - {clean(label['text'], 160)}  [{times}{when}]{tag}")
        if newest is not label and not set(stems(newest["text"])) <= set(stems(label["text"])):
            out.append(f"      latest: {clean(newest['text'], 150)}")
    return out


def norm_path(p: str) -> str:
    """A backticked string as a repo-relative path, or '' when it is a command, a PC path, a URL or a bare word."""
    p = p.strip()
    if not p or any(c in p for c in "*<>|?$%~\"' ") or p.startswith(("http", "-")):
        return ""
    p = re.sub(r"^(?:[A-Za-z]:[\\/]|/c/|/)Autotrade[\\/]", "", p).replace("\\", "/")
    p = LINE_SUFFIX.sub("", re.sub(r"^\./", "", p))
    if not PATHISH.match(p) or re.match(r"^[A-Za-z]:/|^/|^~", p) or p in (".", "..") or URLISH.match(p):
        return ""
    if p.split("/")[0].lower() in PC_TOP:
        return ""
    if "/" not in p and not p.lower().endswith(EXT):
        return ""
    return p


def receipts(note: dict, allnotes: list) -> dict:
    """What a note claims and a machine can test: commit shas (with the line each sits on), repo paths, a 'root ==
    origin/main' claim, test-count claims and issue or PR numbers. A digit-only or letter-only hex run is 'weak': an
    account number, a session id or a word as often as a commit, so it counts only when git knows it."""
    known = {n["session"] for n in allnotes if n["session"]}
    shas, weak, sha_line, paths = [], set(), {}, []
    for ln in note["lines"]:
        for m in SHA.finditer(ln):
            s = m.group(1)
            if s in known or s in sha_line:
                continue
            shas.append(s)
            sha_line[s] = ln
            if s.isdigit() or not any(ch.isdigit() for ch in s):
                weak.add(s)
    for m in TICK.finditer(note["text"]):
        q = norm_path(m.group(1))
        if q and q not in paths and ("/" in q or (ROOT / q).exists()):
            paths.append(q)
    return {"shas": shas, "weak": weak, "sha_line": sha_line, "paths": paths,
            "pushed": bool(PUSHED.search(note["text"])),
            "runs": sorted({m.group(0) for m in RUNCLAIM.finditer(note["text"])}),
            "refs": sorted({int(m.group(1)) for m in REF.finditer(note["text"])})}


def view_check(allnotes: list, picks: list) -> tuple:
    """Prints one block per note. Returns (lines, receipts checked, receipts not confirmed here)."""
    out, total_checked, total_unconfirmed = [], 0, 0
    have_git = bool(git("rev-parse", "--git-dir"))
    shallow = git("rev-parse", "--is-shallow-repository") == "true"
    depth = git("rev-list", "--count", "HEAD") or "?"
    subs = submodule_dirs()
    sub_words = {s.split("/")[-1] for s in subs} | {"submodule"}
    for n in picks:
        r = receipts(n, allnotes)
        out.append(f"CHECK {n['rel']}")
        found, gone, insub, dropped = [], [], [], 0
        if not r["shas"]:
            out.append("  commits   none named")
        elif not have_git:
            out.append(f"  commits   {len(r['shas'])} named, not checked: git is not available here")
        else:
            # batch-check answers one line per input line, in order; a found object is printed with its full name
            reply = git("cat-file", "--batch-check", text_in="\n".join(r["shas"]) + "\n").splitlines()
            reply = (reply + [""] * len(r["shas"]))[:len(r["shas"])]
            for s, ln in zip(r["shas"], reply, strict=True):
                bits = ln.split()
                if len(bits) >= 2 and bits[1] not in ("missing", "ambiguous"):
                    found.append(s)
                elif s in r["weak"]:
                    dropped += 1
                elif any(w.lower() in r["sha_line"][s].lower() for w in sub_words):
                    insub.append(s)
                else:
                    gone.append(s + ("?" if len(bits) >= 2 and bits[1] == "ambiguous" else ""))
            why = f" (shallow clone, {depth} commits deep)" if shallow and gone else ""
            out.append(f"  commits   {len(found)} found in git, {len(gone)} not in this clone{why}"
                       + (f", {len(insub)} named beside a submodule (checked in that repo, not here)" if insub else "")
                       + (f", {dropped} digit-only or letter-only run(s) unknown to git ignored" if dropped else "")
                       + (": " + " ".join(gone[:12]) + (" ..." if len(gone) > 12 else "") if gone else ""))
        here, sub, ignored, missing = [], [], [], []
        for p in r["paths"]:
            top = p.split("/")[0]
            if (ROOT / p).exists() or list(ROOT.glob("*/" + p)):
                here.append(p)
            elif top in subs and not (ROOT / top / ".git").exists():
                sub.append(p)
            elif have_git and git("check-ignore", p):
                ignored.append(p)
            else:
                missing.append(p)
        if r["paths"]:
            out.append(f"  paths     {len(here)} exist, {len(sub)} under submodules not checked out here, {len(ignored)} "
                       f"ignored by git (never in the repo), {len(missing)} not found here"
                       + (": " + " ".join(missing[:8]) + (" ..." if len(missing) > 8 else "") if missing else ""))
        else:
            out.append("  paths     none named")
        if r["pushed"]:
            counts = git("rev-list", "--left-right", "--count", "HEAD...origin/main").split()
            now = (f"HEAD is {counts[0]} ahead and {counts[1]} behind origin/main now" if len(counts) == 2
                   else "origin/main is not known here")
            out.append(f"  pushed    the note says root == origin/main; {now}")
        if r["runs"]:
            out.append(f"  runs      {len(r['runs'])} test-count claims need the project's own check: "
                       + "; ".join(r["runs"][:6]))
        if r["refs"]:
            out.append("  refs      issues or PRs named, not checked here: " + " ".join(f"#{x}" for x in r["refs"][:12]))
        checked = len(found) + len(gone) + len(insub) + len(here) + len(sub) + len(ignored) + len(missing)
        unconfirmed = len(gone) + len(missing)
        total_checked += checked
        total_unconfirmed += unconfirmed
        out.append(f"  receipts  {checked} checked now ({len(found) + len(here)} hold, {unconfirmed} not confirmed here), "
                   f"{len(r['runs'])} need a run, {len(r['refs'])} need GitHub")
    return out, total_checked, total_unconfirmed


def lint_note(n: dict, allnotes: list) -> list:
    """(level, message) rows; level is 'ok', 'FAIL', 'warn' or 'info'."""
    rows = [("ok" if n["title"].lower().startswith("handoff") else "warn",
             f"title: {clean(n['title'], 80)}" if n["title"] else "no title on line 1"),
            ("ok" if n["session"] else "warn", f"name carries date and session: {n['name']}" if n["session"]
             else f"name is not <date>_<session>.md: {n['name']} (the brief and chain read the date from it)")]
    if n["status"]:
        rows.append(("ok", f"Status: {n['status']}"))
    else:
        rows.append(("FAIL", "no 'Status: OPEN' line near the top: the brief lists it as open for ever"))
    if n["has_next"] and n["next"]:
        rows.append(("ok", f"Exact next step, {n['next_count']} item(s): {n['next'][:90]}"))
    elif n["next"]:
        rows.append(("FAIL", f"no '## Exact next step' heading (a 'Next:' line was found: {n['next'][:60]})"))
    else:
        rows.append(("FAIL", "no '## Exact next step' heading: the brief shows the title instead of the step"))
    if n["has_max"]:
        rows.append(("ok", f"Only Max can do: {len(n['max'])} bullet(s)"))
    else:
        rows.append(("warn", "no '## Only Max can do' heading: Max's list misses this note"))
    big = n["size"] > BIG_NOTE
    rows.append(("warn" if big else "info", kb(n["size"]) + ("; the brief carries only the first next-step line, so put "
                                                            "the one line a session must act on first" if big else "")))
    parent_of, _ = chains(allnotes)
    others = [x for x in allnotes if is_open(x) and x is not n]
    if n["name"] in parent_of:
        rows.append(("ok", f"continues {parent_of[n['name']]['name']}"))
    elif n["continues"]:
        rows.append(("warn", f"continues '{n['continues'][0]}', which no note here is named"))
    elif others:
        rows.append(("info", f"continues nothing it names ({len(others)} other open note(s) exist)"))
    return rows


def view_lint(allnotes: list, picks: list) -> tuple:
    out, failed = [], 0
    for n in picks:
        rows = lint_note(n, allnotes)
        bad = any(level == "FAIL" for level, _ in rows)
        failed += bad
        out.append(f"LINT {n['rel']}  {'FAIL' if bad else 'ok'}")
        out.extend(f"  {level:5} {msg}" for level, msg in rows)
    out.append(f"LINT {len(picks) - failed} of {len(picks)} keep the baton shape (Status, Exact next step, Only Max)")
    return out, failed


_PROMOTED: dict = {}


def promotions() -> dict:
    """'<note name>:<line>' -> where the lesson now lives: a reflex row of brain/reflexes.tsv, or a savings file, that
    cites it by note and line. Read once per run."""
    if _PROMOTED:
        return _PROMOTED
    cite = re.compile(r"handoffs/(?:archive/)?([\w.-]+\.md):(\d+)")
    tsv = BRAIN / "reflexes.tsv"
    if tsv.is_file():
        for ln in tsv.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if ln.startswith("#") or "\t" not in ln:
                continue
            for m in cite.finditer(ln):
                _PROMOTED.setdefault(f"{m.group(1)}:{m.group(2)}", "reflex " + ln.split("\t", 1)[0])
    for f in sorted((BRAIN / "savings").glob("*.md")):
        for m in cite.finditer(f.read_text(encoding="utf-8-sig", errors="replace")):
            _PROMOTED.setdefault(f"{m.group(1)}:{m.group(2)}", "savings/" + f.name)
    _PROMOTED.setdefault("", "")   # marks the cache as filled even when nothing is promoted
    return _PROMOTED


def promoted(note: dict, line: int) -> str:
    return promotions().get(f"{note['name']}:{line}", "")


def lesson_groups(allnotes: list, only_open: bool = False) -> tuple:
    rows = [{"text": text, "note": n, "line": line_no}
            for n in reversed(allnotes) if not (only_open and not is_open(n)) for line_no, text in n["lessons"]]
    return rows, cluster(rows)


def view_lessons(allnotes: list, only_open: bool = False) -> list:
    rows, groups = lesson_groups(allnotes, only_open)
    if not rows:
        return ["LESSONS    none marked 'worth keeping', 'lesson' or 'gotcha' in any note."]
    src = {r["note"]["name"] for r in rows}
    archived = sum(1 for name in src if name in {n["name"] for n in allnotes if n["archived"]})
    homes = [next((h for x in g["members"] if (h := promoted(x["note"], x["line"]))), "") for g in groups]
    out = [(f"LESSONS    {len(groups)} from {len(src)} notes ({archived} archived), {sum(1 for h in homes if h)} promoted; "
            "each stays reachable after its note is archived. Promote one to brain/savings/ or a reflexes.tsv row that "
            "cites it as <note>:<line> (a rule needs Max).")]
    for g, home in zip(groups, homes, strict=True):
        m = g["members"][-1]
        times = f"  [x{len(g['members'])}]" if len(g["members"]) > 1 else ""
        where = f"  [promoted: {home}]" if home else "  [not promoted]"
        out.append(f"  {m['note']['rel']}:{m['line']}  {clean(m['text'], 300)}{times}{where}")
    return out


def view_chain(allnotes: list) -> tuple:
    opened, heads, parent_of, continued = heads_of(allnotes)
    out = [(f"CHAIN      {len(allnotes)} notes, {len(opened)} open, {len(heads)} open head(s). A head is the live state "
            "of its line of work; a continued note is history.")]
    by_session = {}
    for n in allnotes:
        by_session.setdefault(n["session"], []).append(n)
    for n in heads:
        line, cur, seen = [n["name"]], n, {n["name"]}
        while cur["name"] in parent_of and parent_of[cur["name"]]["name"] not in seen:
            cur = parent_of[cur["name"]]
            seen.add(cur["name"])
            line.append(cur["name"])
        same = [x["name"] for x in by_session.get(n["session"], []) if x is not n and x["name"] not in seen]
        out.append("  " + " <- ".join(line) + (f"   (same session as {same[0]})" if same else ""))
    closed = [n for n in allnotes if not is_open(n) and n["name"] not in continued and n["name"] in parent_of]
    if closed:
        out.append(f"  closed lines: {len(closed)} (every link came from a 'Continues:' line or the note's prose)")
    return out, heads, len(opened) - len(heads)


# ---------------------------------------------------------------- writing

def env_session() -> str:
    raw = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CLAUDE_SESSION_ID") or ""
    if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", raw):
        return raw[:8]
    raw = re.sub(r"[^A-Za-z0-9]", "", raw.replace("session_", ""))
    return raw[-8:].lower() if raw else ""


def new_note(title: str, session: str = "", slug: str = "", folder: Path = HANDOFFS) -> Path:
    sid = re.sub(r"[^a-z0-9]", "", (session or env_session() or "unknown0").lower())[-8:].rjust(8, "0")
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", slug).strip("-")
    name = f"{time.strftime('%Y-%m-%d_%H%M')}_{sid}" + (f"_{slug}" if slug else "") + ".md"
    if not folder.is_dir():
        raise FileNotFoundError(f"{folder} is not a folder")
    path = folder / name
    if path.exists():
        raise FileExistsError(f"{path} exists; a note is never overwritten")
    branch, head = git("branch", "--show-current") or "?", git("rev-parse", "--short", "HEAD") or "?"
    pushed = push_state()
    body = f"""# Handoff: {title} (session {sid})
Status: OPEN
Continues: none  (set to the note this session took over from, or leave none)

## Max's asks this session
1.

## What landed (branch {branch}, HEAD {head} when this note was started; {pushed})
| commit | what |
|---|---|

## Exact next step
1.

## Only Max can do
-

## Current state
-
"""
    path.write_text(body, encoding="utf-8", newline="\n")
    return path


def push_state() -> str:
    """Whether HEAD is on its upstream, read now (the same question plans/handoff.py preflight asks per repo), so a
    note starts with the fact instead of a blank to fill in. Local tracking refs only: no network call."""
    up = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if not up:
        return "NOT PUSHED: no upstream branch (git push -u origin <branch>)"
    counts = git("rev-list", "--left-right", "--count", f"HEAD...{up}").split()
    dirty = len(git("status", "--porcelain", "--untracked-files=no").splitlines())
    if len(counts) != 2:
        return f"push state unknown against {up}"
    ahead, behind = int(counts[0]), int(counts[1])
    state = (f"pushed: HEAD == {up}" if not ahead and not behind
             else f"NOT PUSHED: {ahead} ahead, {behind} behind {up}")
    return state + (f", {dirty} tracked file(s) uncommitted" if dirty else "") + " (re-check before you go: plans/handoff.py preflight .)"


def set_status(path: Path, word: str, by: str = "") -> str:
    """Rewrites the one Status line (or adds one after the title), keeping the file's line endings and byte-order
    mark so the change is one line in git. Returns the new line."""
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8-sig", errors="replace").splitlines()
    new = f"Status: {word} by {by or env_session() or 'a session'} on {time.strftime('%Y-%m-%d')}"
    for i, ln in enumerate(lines[:6]):
        if STATUS.match(ln):
            lines[i] = new
            break
    else:
        lines.insert(1 if lines else 0, new)
    path.write_bytes((("﻿" if bom else "") + nl.join(lines) + nl).encode("utf-8"))
    return new


# ---------------------------------------------------------------- measure

def view_measure(allnotes: list) -> list:
    opened, heads, _, _ = heads_of(allnotes)
    open_bytes = sum(n["size"] for n in opened)
    brief = len("\n".join(view_brief(allnotes)).encode("utf-8"))
    rows, groups = max_items(allnotes)
    raw = sum(len(n["max"]) for n in opened)
    maxout = len("\n".join(view_max(allnotes)).encode("utf-8"))
    _, checked, unconfirmed = view_check(allnotes, opened)
    _, failed = view_lint(allnotes, allnotes)
    _, lessons = lesson_groups(allnotes)
    return [
        "MEASURE    the handoff organ, before and after, from six rooms of Max's charter (numbers computed now)",
        (f"  technical       to learn the next step: {open_bytes:,} bytes of open notes before; the brief is {brief:,} "
         f"bytes ({open_bytes / brief if brief else 0:.0f}x less to read)"),
        (f"  contextual      what only Max can do: {raw} bullets ({len(rows)} asks) spread over {len(opened)} notes before; "
         f"{len(groups)} items, each once, in {maxout:,} bytes ({open_bytes / maxout if maxout else 0:.0f}x less to read)"),
        (f"  concrete        receipts tested against the repo: 0 before; {checked} now ({unconfirmed} not confirmed here: "
         "commits outside this clone, paths this machine lacks)"),
        (f"  constitutional  notes keeping the baton shape: {len(allnotes) - failed} of {len(allnotes)}; lint names the "
         f"{failed} that break it, and 'new' writes the shape"),
        f"  universal       lessons reachable without opening a note: 0 before; {len(lessons)} now, kept after archiving",
        (f"  conceptual      open notes to read for the live state: {len(opened)} before; {len(heads)} head(s) now "
         f"({len(opened) - len(heads)} continued by a later note)"),
    ]


# ---------------------------------------------------------------- main

def pick(allnotes: list, names: list, default_open: bool = True) -> list:
    if not names:
        return [n for n in allnotes if is_open(n)] if default_open else allnotes
    out = []
    for raw in names:
        slashed = raw.replace("\\", "/")
        want = slashed.rsplit("/", 1)[-1]
        hit = next((n for n in allnotes if n["name"] == want or n["rel"] == slashed), None)
        if hit is None:
            raise SystemExit(f"no note named {raw} under {HANDOFFS}")
        out.append(hit)
    return out


def emit(lines: list) -> None:
    text = "\n".join(lines)
    with contextlib.suppress(AttributeError, ValueError):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode())


def main(argv: list | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--selftest"]:
        return subprocess.call([sys.executable, "-I", "-B", str(BRAIN / "test_handoff.py")])
    ap = argparse.ArgumentParser(prog="handoff.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("brief")
    b.add_argument("--all", action="store_true", help="also the open notes a later note continues")
    sub.add_parser("max")
    c = sub.add_parser("check")
    c.add_argument("notes", nargs="*")
    c.add_argument("--strict", action="store_true", help="exit 1 when a receipt is not confirmed here")
    li = sub.add_parser("lint")
    li.add_argument("notes", nargs="*")
    li.add_argument("--all", action="store_true", help="every note, archived ones too")
    le = sub.add_parser("lessons")
    le.add_argument("--open", action="store_true", help="open notes only")
    sub.add_parser("chain")
    nw = sub.add_parser("new")
    nw.add_argument("title")
    nw.add_argument("--session", default="")
    nw.add_argument("--slug", default="")
    for word in ("resume", "close"):
        s = sub.add_parser(word)
        s.add_argument("note")
        s.add_argument("--by", default="")
    sub.add_parser("measure")
    sub.add_parser("pulse")
    a = ap.parse_args(argv)
    if not a.cmd:
        print(__doc__)
        return 2
    hdir = os.environ.get("HANDOFF_DIR") if a.cmd == "pulse" else ""   # pulse.ps1 honours it, as it always did
    allnotes = notes(Path(hdir)) if hdir else notes()
    if a.cmd == "brief":
        emit(view_brief(allnotes, a.all))
    elif a.cmd == "max":
        emit(view_max(allnotes))
    elif a.cmd == "check":
        out, _, unconfirmed = view_check(allnotes, pick(allnotes, a.notes))
        emit(out)
        return 1 if a.strict and unconfirmed else 0
    elif a.cmd == "lint":
        out, failed = view_lint(allnotes, pick(allnotes, a.notes, default_open=not a.all))
        emit(out)
        return 1 if failed else 0
    elif a.cmd == "lessons":
        emit(view_lessons(allnotes, a.open))
    elif a.cmd == "chain":
        emit(view_chain(allnotes)[0])
    elif a.cmd == "new":
        try:
            path = new_note(a.title, a.session, a.slug)
        except OSError as e:
            print(e)
            return 1
        print(f"WROTE {path.relative_to(ROOT).as_posix()}  (fill Exact next step and Only Max can do; commit it by name)")
    elif a.cmd in ("resume", "close"):
        n = pick(allnotes, [a.note])[0]
        print(f"{n['rel']}: {set_status(n['path'], {'resume': 'RESUMED', 'close': 'CLOSED'}[a.cmd], a.by)}")
    elif a.cmd == "measure":
        emit(view_measure(allnotes))
    elif a.cmd == "pulse":
        lines = view_pulse(allnotes)
        if lines:
            emit(lines)
    return 0


if __name__ == "__main__":
    with contextlib.suppress(BrokenPipeError):
        sys.exit(main())
