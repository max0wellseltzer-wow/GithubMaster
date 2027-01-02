"""speechact: the promises, questions and assumptions in a session's last message are filed in Deck by code.

What it removes: the turn where a session (or Max) reads the final report back and copies its "I'll do X later",
"should I...?" and "I assumed..." into the seed bank or the question list, and the turn a later session spends
finding them again. A sentence is a speech act (J. L. Austin, How to Do Things with Words, 1962; J. R. Searle,
"A classification of illocutionary acts", Language in Society 5(1), 1976): commissives (a promise or deferral),
directives (a question to Max) and assertives with a hedge (an assumption). KQML (Finin et al., 1994) typed agent
messages the same way. Here the type comes from a few regexes, not a model call.

At stop (not when the stop hook is already active) it reads ev.last_words, else the last assistant text of the
transcript (read from the end), and files:
  follow-ups / deferrals -> seeds      (core op seed_add)
  open questions to Max  -> questions  (core op question_ask)
  assumptions            -> notes tagged "assumption" (core op note_set)
Each sentence is filed once per session (text hash). Max sees one line; the stop is never blocked.

Escape: `deck lace off speechact`; drop a wrong one with `deck seed --drop S3` or `deck answer KEY TEXT`.
Risk: regexes miss some acts and catch some that are not (a quoted "TODO:" in a code sample). Lines inside code
fences are skipped, and at most a few of each kind are filed per stop.
"""
import json
import os
import re
import time

from . import common, path

NAME = "speechact"
ABOUT = "files the last message's follow-ups (seeds), questions to Max and assumptions in Deck, no model call"
PER_KIND = 5

FOLLOW = re.compile(
    r"\bI(?:'ll|\s+will)\b[^.?!]*\b(?:later|next\s+(?:session|time)|tomorrow|afterwards|in\s+a\s+follow[- ]?up)\b"
    r"|\bnext\s+session\s+(?:should|can|must|will)\b|\bleft\s+(?:for|to)\s+(?:later|a\s+later|the\s+next)\b"
    r"|\bTODO:|\bnot\s+done\s+yet\b|\bout\s+of\s+scope\b|\bfollow[- ]?ups?\b|\b(?:deferred|parked)\s+(?:for|until|to)\b"
    r"|\bstill\s+(?:to\s+do|open|missing)\b", re.I)
ASK = re.compile(r"\b(?:should\s+I|shall\s+I|do\s+you\s+want|would\s+you\s+(?:like|prefer)|want\s+me\s+to"
                 r"|let\s+me\s+know|which\s+(?:one\s+)?do\s+you|can\s+you|could\s+you|Max\b|the\s+user\b)", re.I)
YOU = re.compile(r"\b(?:you|your|Max|the\s+user)\b", re.I)
ASSUME = re.compile(r"\b(?:assuming|I\s+assumed?|I(?:'m|\s+am)\s+assuming|on\s+the\s+assumption)\b", re.I)


def last_text(ev) -> str:
    """The session's final words: the hook's last_assistant_message, else the transcript's last assistant text."""
    if ev.last_words.strip():
        return ev.last_words
    return transcript_last(ev.transcript)


def transcript_last(p: str, chunk: int = 262144) -> str:
    """Read the jsonl transcript from its end (one chunk, no full read) and return the last assistant text."""
    if not p or not os.path.isfile(p):
        return ""
    try:
        with open(p, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - chunk))
            raw = f.read().decode("utf-8", "replace")
    except OSError:
        return ""
    for line in reversed(raw.splitlines()):
        line = line.strip()
        if not line.startswith("{") or '"assistant"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row.get("message"), dict) else row
        if row.get("type") != "assistant" and msg.get("role") != "assistant":
            continue
        c = msg.get("content")
        if isinstance(c, str) and c.strip():
            return c
        if isinstance(c, list):
            t = "\n".join(str(x.get("text") or "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if t.strip():
                return t
    return ""


def sentences(text: str) -> list:
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence or line.startswith("    "):
            continue
        line = re.sub(r"^\s*(?:[-*+>]|\d+[.)]|#+)\s*", "", line).strip()
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(*`])", line):
            s = s.strip(" *_`")
            if len(s) >= 8:
                out.append(" ".join(s.split())[:300])
    return out


def classify(text: str) -> dict:
    """{"follow": [...], "question": [...], "assume": [...]} from plain text. A sentence goes to one kind only."""
    got = {"follow": [], "question": [], "assume": []}
    for s in sentences(text):
        if (s.endswith("?") and (ASK.search(s) or YOU.search(s))) or re.search(r"\blet\s+me\s+know\b", s, re.I):
            kind = "question"
        elif FOLLOW.search(s):
            kind = "follow"
        elif ASSUME.search(s):
            kind = "assume"
        else:
            continue
        if s not in got[kind] and len(got[kind]) < PER_KIND:
            got[kind].append(s)
    return got


def _log(row: dict) -> None:
    try:
        with open(path("speechact.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except OSError:
        pass


def _file(kind: str, text: str, who: str, h: str) -> str:
    from deck.base import core
    if kind == "follow":
        r = core.change("seed_add", text=text, who=who)
        m = re.match(r"(S\d+)", str(r))
        return m.group(1) if m else str(r)[:20]
    if kind == "question":
        r = core.change("question_ask", text=text, who=who)
        return str(r).split(":", 1)[0]
    key = f"assume-{h[:8]}"
    core.change("note_set", key=key, text=text, tags=["assumption"], who=who)
    return key


def stop(ev):
    if ev.again:
        return None
    text = last_text(ev)
    if not text.strip():
        return None
    got = classify(text)
    if not any(got.values()):
        return None
    seen = common.sess_load(ev.sid, NAME)
    hashes = set(seen.get("seen") or [])
    who = f"session {ev.sid[:8]}" if ev.sid else "a session"
    filed = {"follow": [], "question": [], "assume": []}
    failed = 0
    for kind, rows in got.items():
        for s in rows:
            h = common.digest(kind, s.lower())
            if h in hashes:
                continue
            hashes.add(h)
            try:
                ref = _file(kind, s, who, h)
            except Exception as e:  # noqa: BLE001 filing is a courtesy; the stop goes on
                ref, failed = "", failed + 1
                _log({"t": round(time.time(), 2), "sid": ev.sid[:12], "kind": kind, "text": s, "error": str(e)[:200]})
                continue
            filed[kind].append(ref)
            _log({"t": round(time.time(), 2), "sid": ev.sid[:12], "kind": kind, "text": s, "ref": ref})
    seen["seen"] = sorted(hashes)[-500:]
    common.sess_save(ev.sid, NAME, seen)
    parts = []
    if filed["follow"]:
        n = len(filed["follow"])
        parts.append(f"{n} follow-up{'s' * (n != 1)} (seed{'s' * (n != 1)} {', '.join(filed['follow'])})")
    if filed["question"]:
        n = len(filed["question"])
        parts.append(f"{n} question{'s' * (n != 1)} ({', '.join(filed['question'])})")
    if filed["assume"]:
        n = len(filed["assume"])
        parts.append(f"{n} assumption{'s' * (n != 1)} (notes {', '.join(filed['assume'])})")
    if failed:
        parts.append(f"{failed} could not be filed (see deck lace speechact)")
    if not parts:
        return None
    return {"message": "Deck filed: " + ", ".join(parts) + ". Wrong one? deck seed --drop ID / deck answer KEY TEXT."}


def cli(args: list) -> int:
    n = int(args[0]) if args and args[0].isdigit() else 10
    try:
        with open(path("speechact.jsonl"), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f.read().splitlines()[-n:] if x.strip()]
    except (OSError, ValueError):
        rows = []
    if not rows:
        print("speechact has filed nothing yet")
        return 0
    for r in rows:
        when = time.strftime("%m-%d %H:%M", time.localtime(r.get("t", 0)))
        ref = r.get("ref") or ("FAILED: " + r.get("error", ""))
        print(f"{when} {r.get('sid', '')[:8]} {r.get('kind'):8} {ref:10} {r.get('text', '')[:90]}")
    return 0
