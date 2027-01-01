"""negcache: a search that found nothing on these exact files is not run again.

Removes the turn a model spends re-running a Grep, Glob, `grep -r`, `rg` or `find -name` it already ran and that
found nothing (often after a compaction, in a new session, or while it "double-checks").

Source: DNS negative caching, RFC 2308 (https://www.rfc-editor.org/rfc/rfc2308): a "no such name" answer is kept
for a while, so the same question is not sent again. Here the "while" is exact: the miss is kept for as long as the
work tree has the same files (common.tree_key: HEAD plus every changed or untracked file's bytes).

After a search returns nothing, Deck keeps (tool, normalized arguments, tree key) -> "no match", across sessions.
The identical search on the same tree is refused with "no match". Any edit, commit or new file changes the tree key,
so the search runs for real.

Escape: repeat the call (a miss is refused once per session), or put DECK_FRESH=1 in front of a shell search.
Risk: files git ignores (build output, node_modules) are not in the tree key; a `grep -r` or `find` into them can
be answered from a stale miss once. Grep and rg skip ignored files by default, so they are not affected.
"""
import json
import os
import re
import time

from . import common

NAME = "negcache"
ABOUT = "a search (Grep, Glob, grep -r, rg, find -name) that found nothing on these exact files is answered 'no match'"
STORE = "negcache.json"
KEEP = 500
SHELL = re.compile(r"^\s*(?:grep|egrep|fgrep|rg|find)\b")
EMPTY_WORDS = ("", "No files found", "No matches found", "No files found.", "No matches found.")


def _abs(p: str, cwd: str) -> str:
    p = os.path.expanduser(p or "")
    if not p:
        return os.path.normpath(cwd or ".")
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(cwd or ".", p))


def shell_search(cmd: str) -> str:
    """The search a shell command runs, normalized; "" if it is not a plain recursive grep, rg or find -name."""
    if not cmd:
        return ""
    _, rest = common.strip_cd(common.FRESH.sub(" ", " " + cmd).strip())
    if "|" in rest or common.CHAIN.search(rest) or common.WRITES.search(rest) or not SHELL.match(rest):
        return ""
    words = rest.split()
    head = words[0]
    if head in ("grep", "egrep", "fgrep"):
        flags = [w for w in words[1:] if w.startswith("-")]
        rec = any(w in ("--recursive", "--dereference-recursive") or
                  (not w.startswith("--") and re.search(r"[rR]", w[1:])) for w in flags)
        if not rec:
            return ""
    elif head == "find":
        if not re.search(r"\s-(?:i?name|i?path|regex|iregex)\s", " " + rest + " ") or \
                re.search(r"\s-(?:exec|execdir|ok|delete|fprint\w*)\b", " " + rest):
            return ""
    rest = re.sub(r"\s+2>\s*/dev/null|\s+2>&1", "", rest)
    return " ".join(rest.split())


def query(ev) -> tuple:
    """(key, where, label) for a search call, or ("", "", "") when the call is not one."""
    if ev.tool in ("Grep", "Glob"):
        args = {k: v for k, v in ev.inp.items() if k != "path"}
        where = _abs(str(ev.inp.get("path") or ""), ev.cwd)
        label = f"{ev.tool} {ev.inp.get('pattern', '')!s}"[:120]
        return common.digest(ev.tool, json.dumps(args, sort_keys=True, default=str), where), where, label
    if ev.tool == "Bash":
        s = shell_search(ev.cmd)
        if not s:
            return "", "", ""
        where = _abs(common.cwd_of(ev.cmd, ev.cwd), "")
        return common.digest("Bash", s, where), where, s[:120]
    return "", "", ""


def empty_result(ev, failed: bool = False) -> bool:
    """True when the tool's response says the search found nothing."""
    r = ev.resp if not failed else (ev.data.get("error") or ev.resp)
    if ev.tool in ("Grep", "Glob"):
        if failed:
            return False
        if isinstance(r, str):
            return r.strip() in EMPTY_WORDS
        if isinstance(r, list):
            return not r
        if not isinstance(r, dict):
            return False
        seen = False
        for k in ("filenames", "files"):
            if k in r:
                seen = True
                if r[k]:
                    return False
        for k in ("numFiles", "numMatches", "numLines"):
            if k in r:
                seen = True
                if isinstance(r[k], (int, float)) and r[k] > 0:
                    return False
        if "content" in r:
            seen = True
            if isinstance(r["content"], str) and r["content"].strip() not in EMPTY_WORDS:
                return False
        return seen
    if ev.tool == "Bash":
        if isinstance(r, dict):
            if r.get("interrupted"):
                return False
            text = "\n".join(str(r.get(k) or "") for k in ("stdout", "stderr"))
        else:
            text = ev.text_out() if not failed else str(r or "")
        # grep exits 1 on no match: a failure whose only text is the exit code is still "found nothing"
        text = re.sub(r"(?im)^\s*(?:error:\s*)?exit code \d+\s*$", "", text)
        return not text.strip()
    return False


def _rows() -> dict:
    d = common.load(STORE, {})
    return d if isinstance(d, dict) else {}


def _tree(where: str) -> str:
    d = where if os.path.isdir(where) else os.path.dirname(where)
    return common.tree_key(d) if d and os.path.isdir(d) else ""


def pre_tool(ev):
    key, where, label = query(ev)
    if not key or common.FRESH.search(" " + ev.cmd):
        return None
    row = _rows().get(key)
    if not row:
        return None
    tree = _tree(where)
    if not tree or row.get("tree") != tree:
        return None
    mark = common.sess_load(ev.sid, NAME)
    told = mark.setdefault("told", {})
    if told.get(key) == tree:
        return None  # refused once already: this repeat is on purpose
    told[key] = tree
    common.sess_save(ev.sid, NAME, mark)
    at = time.strftime("%H:%M", time.localtime(row.get("t", 0)))
    return {"deny": f"no match (Deck remembers: same files as when it found nothing at {at}; any edit reruns it; "
                    "to search anyway, repeat the call)"}


def _after(ev, failed: bool):
    key, where, label = query(ev)
    if not key:
        return None
    rows = _rows()
    if not empty_result(ev, failed):
        if rows.pop(key, None) is not None:
            common.save(STORE, rows)
        return None
    tree = _tree(where)
    if not tree:
        return None
    rows[key] = {"tree": tree, "t": time.time(), "what": label, "where": where, "sid": ev.sid[:12]}
    if len(rows) > KEEP:
        for k in sorted(rows, key=lambda k: rows[k].get("t", 0))[:len(rows) - KEEP]:
            rows.pop(k, None)
    common.save(STORE, rows)
    return None


def post_tool(ev):
    return _after(ev, False)


def post_fail(ev):
    return _after(ev, True) if ev.tool == "Bash" else None


def cli(args: list) -> int:
    rows = _rows()
    if args and args[0] == "clear":
        common.save(STORE, {})
        print(f"forgot {len(rows)} cached misses")
        return 0
    if not rows:
        print("no cached misses")
        return 0
    print(f"{len(rows)} cached misses (newest first; any edit to the tree retires them):")
    for r in sorted(rows.values(), key=lambda r: -r.get("t", 0))[:int(args[0]) if args and args[0].isdigit() else 20]:
        at = time.strftime("%m-%d %H:%M", time.localtime(r.get("t", 0)))
        print(f"  {at}  {r.get('what', '')}  in {r.get('where', '')}  (tree {str(r.get('tree', ''))[:8]})")
    return 0
