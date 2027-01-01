"""editfix: an Edit whose old text is off by whitespace lands on the first try; one that matches nothing comes back
with the closest lines, so the model need not Read the file again.

A failed Edit costs a turn (the error), often another (a Read to see the real text), then the retry, each one
re-reading the whole context. Here, before the Edit runs:
  - old_string found exactly: nothing to do.
  - not found, but exactly one place matches once trailing spaces are ignored, or once each line's indentation is
    shifted by one same amount: the call's arguments are rewritten (Claude Code's updatedInput) to the file's real
    text, and new_string is shifted by the same indentation, so the edit lands as meant.
  - no match at all: refused once with the closest lines of the file (difflib), numbered, so the retry can copy them.
    The same call again goes through untouched (and fails as before) - the model is never stuck.
Source: SWE-agent's agent-computer interface (Yang et al. 2024, arXiv 2405.15793): edits that fail loudly with
context beat raw tools. Risk: a rewrite to the wrong place; only a unique match is ever rewritten.
"""
import difflib
import hashlib
import os

from . import common

NAME = "editfix"
ABOUT = "Edit text off by whitespace is matched to the file; a miss comes back with the closest lines"
MAX_BYTES = 2_000_000


def _read(fp: str) -> str:
    try:
        if os.path.getsize(fp) > MAX_BYTES:
            return ""
        with open(fp, encoding="utf-8", newline="") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def _indent(s: str) -> int:
    return len(s) - len(s.lstrip(" \t"))


def _shift(text: str, d: int) -> str:
    out = []
    for ln in text.split("\n"):
        if not ln.strip():
            out.append(ln)
        elif d >= 0:
            out.append(" " * d + ln)
        else:
            cut = min(-d, _indent(ln))
            out.append(ln[cut:])
    return "\n".join(out)


def match(content: str, old: str):
    """(exact file text, indentation shift) for the one place old matches loosely; None when none or several."""
    lines = content.split("\n")
    want = old.split("\n")
    while want and not want[-1].strip():
        want.pop()
    while want and not want[0].strip():
        want.pop(0)
    n = len(want)
    if not n:
        return None
    found = []
    for i in range(len(lines) - n + 1):
        win = lines[i:i + n]
        if all(a.rstrip() == b.rstrip() for a, b in zip(win, want)):
            found.append((i, 0))
            continue
        ds = {_indent(a) - _indent(b) for a, b in zip(win, want) if a.strip() and b.strip()}
        if len(ds) == 1 and all(a.strip() == b.strip() for a, b in zip(win, want)):
            found.append((i, ds.pop()))
        if len(found) > 1:
            return None
    if len(found) != 1:
        return None
    i, d = found[0]
    return "\n".join(lines[i:i + n]), d


def closest(content: str, old: str, n: int = 6) -> str:
    lines = content.split("\n")
    first = next((ln for ln in old.split("\n") if ln.strip()), "")
    if not first:
        return ""
    stripped = [ln.strip() for ln in lines]
    best = difflib.get_close_matches(first.strip(), stripped, n=1, cutoff=0.5)
    if not best:
        return ""
    i = stripped.index(best[0])
    span = max(len(old.split("\n")), 3) + 2
    return "\n".join(f"{k + 1:>5}\t{lines[k]}" for k in range(max(0, i - 1), min(len(lines), i - 1 + span)))


def _fix_one(content: str, old: str, new: str):
    """(old, new) to use, or ("miss", hint) or None when nothing to do."""
    if not old or old in content:
        return None
    m = match(content, old)
    if m:
        real, d = m
        if old.strip("\n") != old:  # the blank lines old began or ended with were not part of the match
            new = new.strip("\n")
        return real, (_shift(new, d) if d else new)
    return "miss", closest(content, old)


def pre_tool(ev):
    if ev.tool not in ("Edit", "MultiEdit"):
        return None
    fp = str(ev.inp.get("file_path") or "")
    if not fp or not os.path.isfile(fp):
        return None
    content = _read(fp)
    if not content:
        return None
    # A CRLF file (git on Windows checks files out that way) is matched as LF: Claude Code's own Edit lands an LF
    # old_string on CRLF text (bench/brace round 4: every plain run did), while a "fixed" old_string carrying the
    # file's \r\n made Edit fail (deck-8, deck-9: 4 refused Edits each).
    content = content.replace("\r\n", "\n")
    edits = ev.inp.get("edits") if ev.tool == "MultiEdit" else [ev.inp]
    if not isinstance(edits, list):
        return None
    changed, out = False, []
    for e in edits:
        if not isinstance(e, dict):
            return None
        r = _fix_one(content, str(e.get("old_string") or ""), str(e.get("new_string") or ""))
        if r is None:
            out.append(e)
            continue
        if r[0] == "miss":
            key = hashlib.sha1((fp + "\0" + str(e.get("old_string"))).encode("utf-8", "replace")).hexdigest()[:12]
            seen = common.sess_load(ev.sid, NAME)
            if seen.get(key):
                return None  # refused once already: let the call through untouched
            seen[key] = 1
            common.sess_save(ev.sid, NAME, seen)
            hint = r[1]
            return {"deny": (f"old_string is not in {os.path.basename(fp)}."
                             + (f" The closest lines (line number, tab, exact text):\n{hint}" if hint else
                                " No line is close; Read the part you mean.")
                             + "\n(Copy the text exactly; the same call again is let through as it is.)")}
        changed = True
        out.append({**e, "old_string": r[0], "new_string": r[1]})
    if not changed:
        return None
    if ev.tool == "MultiEdit":
        return {"input": {**ev.inp, "edits": out},
                "context": "Deck matched your edit's old text to the file's exact whitespace."}
    return {"input": {**ev.inp, "old_string": out[0]["old_string"], "new_string": out[0]["new_string"]},
            "context": "Deck matched your edit's old text to the file's exact whitespace."}
