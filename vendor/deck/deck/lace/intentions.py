"""intentions: "when X comes up, remember Y" is kept by code and said at the moment X comes up.

What it removes: the turns a session spends rereading notes and handoffs to find a reminder that matters only at one
moment ("when you touch billing/*.py, run the slow tests"), and the failures when nobody reread them. Source:
prospective memory, the multiprocess view (M. A. McDaniel and G. O. Einstein, "Strategic and automatic processes in
prospective memory retrieval", Applied Cognitive Psychology 14, 2000): a cue that is focal to the work at hand brings
the intention back by itself, with no monitoring cost. Deepens IDEAS #135.

  deck lace intentions add CUE TEXT [--once] [--days N] [--by WHO]
CUE is one of:
  file:GLOB     an Edit, Write or Read of a matching path        (pre_tool)
  cmd:REGEX     a Bash command that matches                      (pre_tool)
  fail:REGEX    failure output that matches                      (post_fail; post_tool when the output has an error)
  prompt:REGEX  Max's prompt that matches                        (prompt)
When the cue matches, the model gets "intention (set DATE by WHO): TEXT", once per session per intention; a --once
intention is deleted after it fires. Intentions live in DECK_HOME/lace/intentions.json, so they outlast sessions and
handoffs, and expire after N days (default 14).

Escape: `deck lace intentions drop ID`. Risk: a broad cue (file:*) says its text often; once per session caps it.
"""
import fnmatch
import os
import re
import time

from . import common, path

NAME = "intentions"
ABOUT = "reminders tied to a cue (file, command, failure, prompt) are said when the cue comes up"
KINDS = ("file", "cmd", "fail", "prompt")
FILE_TOOLS = ("Edit", "Write", "Read", "MultiEdit", "NotebookEdit")
FILE = "intentions.json"
_cache = {"key": None, "data": None}


def _load() -> dict:
    p = path(FILE)
    try:
        st = os.stat(p)
    except OSError:
        return {"next": 1, "items": []}
    k = (p, st.st_mtime_ns, st.st_size)
    if _cache["key"] != k:
        d = common.load(FILE, {})
        _cache["data"] = d if isinstance(d, dict) and isinstance(d.get("items"), list) else {"next": 1, "items": []}
        _cache["key"] = k
    return _cache["data"]


def _save(d: dict) -> None:
    common.save(FILE, d)
    _cache["key"] = None


def live(d: dict = None) -> list:
    now = time.time()
    return [x for x in (d or _load())["items"] if x.get("until", 0) > now]


def parse_cue(cue: str) -> tuple:
    kind, _, pat = cue.partition(":")
    if kind not in KINDS or not pat:
        raise ValueError(f"cue must be one of {', '.join(k + ':...' for k in KINDS)}")
    if kind != "file":
        re.compile(pat)
    return kind, pat


def add(cue: str, text: str, once: bool = False, days: float = 14, who: str = "max") -> dict:
    kind, pat = parse_cue(cue)
    if not text.strip():
        raise ValueError("an intention needs TEXT")
    d = _load()
    d = {"next": int(d.get("next", 1)), "items": live(d)}
    row = {"id": f"I{d['next']}", "kind": kind, "pat": pat, "text": " ".join(text.split())[:400], "once": once,
           "by": who, "set": time.strftime("%Y-%m-%d"), "until": time.time() + float(days) * 86400}
    d["next"] += 1
    d["items"].append(row)
    _save(d)
    return row


def drop(iid: str) -> bool:
    d = _load()
    keep = [x for x in d["items"] if x["id"].upper() != iid.upper()]
    if len(keep) == len(d["items"]):
        return False
    _save({"next": d.get("next", 1), "items": keep})
    return True


def _match(x: dict, kind: str, subject: str, cwd: str = "") -> bool:
    if x.get("kind") != kind or not subject:
        return False
    if kind == "file":
        s = subject.replace("\\", "/")
        rel = os.path.relpath(s, cwd).replace("\\", "/") if cwd and os.path.isabs(s) else s
        pat = x["pat"]
        return any(fnmatch.fnmatch(c, pat) for c in (s, rel, os.path.basename(s))) or fnmatch.fnmatch(s, "*/" + pat)
    try:
        return bool(re.search(x["pat"], subject, re.I))
    except re.error:
        return False


def _fire(ev, kind: str, subject: str):
    items = live()
    if not items:
        return None
    hits = [x for x in items if _match(x, kind, subject, ev.cwd)]
    if not hits:
        return None
    seen = common.sess_load(ev.sid, NAME)
    shown = set(seen.get("shown") or [])
    hits = [x for x in hits if x["id"] not in shown]
    if not hits:
        return None
    shown.update(x["id"] for x in hits)
    seen["shown"] = sorted(shown)
    common.sess_save(ev.sid, NAME, seen)
    for x in hits:
        if x.get("once"):
            drop(x["id"])
    lines = [f"intention {x['id']} (set {x.get('set', '?')} by {x.get('by', '?')}): {x['text']}" for x in hits]
    return {"context": "\n".join(lines) + "\n(Done with one for good: deck lace intentions drop ID.)"}


def pre_tool(ev):
    if ev.tool in FILE_TOOLS:
        f = str(ev.inp.get("file_path") or ev.inp.get("notebook_path") or "")
        return _fire(ev, "file", f) if f else None
    if ev.tool in ("Bash", "PowerShell"):
        return _fire(ev, "cmd", ev.cmd) if ev.cmd else None
    return None


def post_tool(ev):
    if ev.tool not in ("Bash", "PowerShell"):
        return None
    text = ev.text_out()
    return _fire(ev, "fail", text) if text and common.error_line(text) else None


def post_fail(ev):
    text = ev.text_out()
    return _fire(ev, "fail", text) if text else None


def prompt(ev):
    return _fire(ev, "prompt", ev.prompt) if ev.prompt else None


def _flag(args: list, name: str, default=None):
    if name in args:
        i = args.index(name)
        v = args[i + 1] if i + 1 < len(args) else default
        del args[i:i + 2]
        return v
    return default


def cli(args: list) -> int:
    args = list(args)
    sub = args.pop(0) if args else "list"
    if sub == "add":
        once = "--once" in args
        if once:
            args.remove("--once")
        days = _flag(args, "--days", "14")
        who = _flag(args, "--by", "") or os.environ.get("DECK_WHO") or (
            "claude" if os.environ.get("CLAUDECODE") else "max")
        if len(args) < 2:
            print("deck lace intentions add CUE TEXT [--once] [--days N]   CUE: file:GLOB cmd:RE fail:RE prompt:RE")
            return 2
        try:
            row = add(args[0], " ".join(args[1:]), once, float(days), who)
        except (ValueError, re.error) as e:
            print(f"not added: {e}")
            return 2
        print(f"{row['id']} set: on {row['kind']}:{row['pat']} say \"{row['text']}\""
              f"{' once' if once else ''} until {time.strftime('%Y-%m-%d', time.localtime(row['until']))}")
        return 0
    if sub == "drop":
        if not args:
            print("deck lace intentions drop ID")
            return 2
        ok = drop(args[0])
        print(f"{args[0]} dropped" if ok else f"no intention {args[0]}")
        return 0 if ok else 1
    if sub == "list":
        rows = live()
        if not rows:
            print("no intentions (deck lace intentions add CUE TEXT)")
            return 0
        for x in rows:
            left = max(0, int((x["until"] - time.time()) / 86400))
            print(f"{x['id']:>4} {x['kind']}:{x['pat']}  {x['text'][:80]}  (by {x.get('by')}, {left}d left"
                  f"{', once' if x.get('once') else ''})")
        return 0
    print("deck lace intentions add|list|drop")
    return 2
