"""orient: a session that orients by dumping whole files the task did not name is stopped once.

Removes the orientation dump: a fresh session, handed a card that already says what is done, runs `cat README
core.py api.py tests/*` (or reads them one by one) to find its bearings and pays for every byte. In the scenario
tests (Block B, 2026-12-07) this was why 4 of 5 handoffs re-read a file the next task never needed.

Source: Max's LOADOUT_CARD ("load only what the mission names") and a TLB miss: fetch the page the instruction
touches, not the whole segment. Per session, the files the prompts name (by file name) are the task's files.
Before the session's first edit: a shell dump (cat, head, tail, type, Get-Content, more, less) of two or more files,
or of one file the prompts did not name while they named some, is refused once with the files that were named.
A `find` or `ls -R` over the whole tree is refused once in favour of `deck x map` / `deck x find`.

Block C (2026-12-07): it fired 0 times in 20 sessions, because the re-reads were one file at a time, chained with
&& or ;, or done with sed -n / head -n 400. Now each segment of a chained command is checked, sed/nl/awk/bat count as
dumps, a whole dump of one unnamed file over BIG bytes is refused, so is a head/tail/sed range over SPAN lines,
and a whole Read (no offset or limit) of an unnamed file over BIG bytes.

Escape: repeat the same command. After the first edit, or a /clear or compaction, it says nothing more.
"""
import os
import re
import shlex

from . import common

NAME = "orient"
ABOUT = "before its first edit, a shell dump of files the task did not name (cat a b c, find .) is refused once"
DUMP = re.compile(r"^\s*(?:cat|head|tail|more|less|type|bat|nl|sed|awk|Get-Content|gc)\b", re.I)
RANGED = re.compile(r"^\s*(?:head|tail|sed|awk)\b", re.I)
BIG = 6000  # bytes: one unnamed file this size, dumped whole, is refused once
SPAN = 200  # lines: a head/tail/sed range longer than this is a dump
WALK = re.compile(r"^\s*(?:find\s+\.(?:\s|$)(?!.*-name)|ls\s+-[a-zA-Z]*R|tree\b|Get-ChildItem\b.*-Recurse)", re.I)
NAMED = re.compile(r"(?<![\w-])([\w-]{1,80}\.[A-Za-z]\w{0,5})\b")  # anchored: linear on any prompt


def _named(text: str) -> list:
    """File names in a prompt. NAMED runs per path-like word, and a word over 300 characters is no path: on one
    long run of word characters the pattern backtracks for minutes (a pasted blob hung every prompt hook)."""
    out = []
    for word in re.findall(r"[\w./\\-]+", text or ""):
        if len(word) <= 300:
            out += NAMED.findall(word)
    return out


def _load(sid: str) -> dict:
    s = common.sess_load(sid, NAME)
    s.setdefault("named", [])
    s.setdefault("told", [])
    return s


def _words(seg: str) -> list:
    try:
        return shlex.split(seg, posix=os.name != "nt")
    except ValueError:
        return seg.split()


def _files(cmd: str) -> list:
    words = _words(cmd.split("|")[0])
    if words and words[0].lower() in ("sed", "awk"):  # the script is the first non-flag word
        rest = [w for w in words[1:] if not w.startswith("-")]
        if "-e" not in words and rest:
            rest = rest[1:]
        return [w for w in rest if not w.isdigit()]
    return [w for w in words[1:] if not w.startswith("-") and not w.isdigit() and not w.startswith("+")]


def _lines(cmd: str) -> int:
    """How many lines a ranged read asks for: head -n 400 -> 400, sed -n '10,500p' -> 491; 0 when unbounded."""
    seg = cmd.split("|")[0]
    m = re.search(r"\b(\d+)\s*,\s*(\d+)\s*p", seg)
    if m:
        return int(m.group(2)) - int(m.group(1)) + 1
    m = re.search(r"(?:-n\s*|-)(\d+)\b", seg)
    if m and re.match(r"^\s*(?:head|tail)\b", seg):
        return int(m.group(1))
    return 10 if re.match(r"^\s*(?:head|tail)\b", seg) else 0


def _size(f: str, cwd: str) -> int:
    try:
        return os.path.getsize(f if os.path.isabs(f) else os.path.join(cwd or ".", f))
    except OSError:
        return 0


def _why(seg: str, named: set, cwd: str) -> str:
    if "|" in seg or ">" in seg:  # piped into head/grep/wc or written to a file: not read into the context whole
        return ""
    if WALK.match(seg):
        return "a walk of the whole tree; `deck x map DIR` or `deck x find WORDS` answers in one short call"
    if not DUMP.match(seg) or re.search(r"\s-i\b", seg):
        return ""
    files = [f for f in _files(seg) if not any(ch in f for ch in "<>$`{}") and f not in (os.devnull, "/dev/null", "-")]  # winlint: ok, a shell word, not a path we open
    extra = [f for f in files if os.path.basename(f).lower() not in named]
    if not extra:
        return ""
    ranged = RANGED.match(seg)
    n = _lines(seg) if ranged else 0
    if ranged and n and n <= SPAN:
        return ""  # a short range of a file is the targeted read this brace asks for
    big = [f for f in extra if _size(f, cwd) > BIG]
    if len(files) >= 2 or (named and len(files) == 1) or big or (ranged and n > SPAN):
        return ("whole files your task did not name (" + ", ".join(extra[:5]) + ")"
                + (f"; the prompt names {', '.join(sorted(named)[:6])}" if named else "")
                + ". The card says what is done; find the part you need (`deck x outline FILE`, `deck x show FILE "
                "NAME`) and read only that range")
    return ""


def _handoff(sid: str, cwd: str) -> str:
    """The handoff this session's brief showed: its task's, else the newest taskless one (this repo's first)."""
    try:
        from deck.base import core
        st = core.state()
        t = core.session_task(st, sid) or core.active(st)
        if t and t.get("handoff"):
            return str(t["handoff"].get("text") or "")
        repo = os.path.basename(common.root(cwd) or cwd or "")
        hs = sorted(((k, n) for k, n in st["notes"].items() if k.startswith("handoff-")),
                    key=lambda x: (x[0] == f"handoff-{repo}", str(x[1].get("t") or "")), reverse=True)
        return str(hs[0][1].get("text") or "") if hs else ""
    except Exception:  # noqa: BLE001 no state: no handoff to protect
        return ""


def done_files(text: str) -> list:
    """File names the handoff's Done part names and its Left/Next/Watch part does not: finished work."""
    m = re.search(r"(?<![A-Za-z])(?:Left|Next|Watch)\s*:", text, re.I)
    done, rest = (text[:m.start()], text[m.start():]) if m else (text, "")
    left = {x.lower() for x in NAMED.findall(rest)}
    return sorted({x.lower() for x in NAMED.findall(done)} - left)


def prompt(ev):
    s = _load(ev.sid)
    s["named"] = sorted(set(s["named"]) | {m.lower() for m in _named(ev.prompt)})[-200:]
    if "done" not in s:  # once: B8 (2026-12-07) the next session re-read what the handoff said was finished
        s["done"] = done_files(_handoff(ev.sid, ev.cwd))
    common.sess_save(ev.sid, NAME, s)
    return None


def _done_why(files: list, s: dict) -> str:
    hit = [f for f in files if os.path.basename(f).lower() in set(s.get("done") or []) - set(s["named"])]
    return ("" if not hit else f"{', '.join(os.path.basename(f) for f in hit[:3])}: the last handoff says that work "
            "is done (its Done part). Do what its Left says; open this only if that needs it")


def pre_tool(ev):
    if ev.tool == "Read" and ev.inp.get("file_path"):
        s = _load(ev.sid)
        key = "Read " + str(ev.inp["file_path"])
        if s.get("edited") or key in s["told"]:
            return None
        why = _done_why([str(ev.inp["file_path"])], s)
        if not why:
            return None
        s["told"] = (s["told"] + [key])[-50:]
        common.sess_save(ev.sid, NAME, s)
        return {"deny": f"before any edit: {why} (to read it anyway: repeat the Read)"}
    cmd = ev.cmd
    if not cmd:
        return None
    s = _load(ev.sid)
    if s.get("edited") or cmd in s["told"]:
        return None
    named = set(s["named"])
    segs = re.split(r"&&|\|\||;|\n", cmd.split("<<")[0])
    dumps = [g for g in segs if DUMP.match(g) and "|" not in g]
    why = (next((w for w in (_done_why(_files(g), s) for g in dumps) if w), "")
           or next((w for w in (_why(seg, named, ev.cwd) for seg in segs) if w), ""))
    if not why:
        return None
    s["told"] = (s["told"] + [cmd])[-50:]
    common.sess_save(ev.sid, NAME, s)
    return {"deny": f"before any edit: {why} (to run it anyway: repeat the command)"}


def post_tool(ev):
    if ev.tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        s = _load(ev.sid)
        if not s.get("edited"):
            s["edited"] = True
            common.sess_save(ev.sid, NAME, s)
    return None


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})


def session_start(ev):
    if ev.data.get("source") in ("clear", "compact"):
        forget(ev.sid)
    return None


def compact(ev):
    forget(ev.sid)
    return None
