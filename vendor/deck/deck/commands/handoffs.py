"""deck handoffs: the permanent handoff archive, read back: list, search by words, show one, pull the shared copy

Every handoff is written for good to DECK_HOME/handoffs-all/ and, with a remote, to the state branch's
deck/handoffs/ (deck/base/store.py archive_handoff). A task keeps only its newest 5, so older ones were write-only until
this command. A cloud container starts with an empty handoffs-all/: `--pull` copies the shared ones it lacks.

  deck handoffs [WORDS] [--n N]   newest first; with WORDS, only files holding every word, most hits first
  deck handoffs show NAME         one handoff whole (a unique start of its file name is enough)
  deck handoffs --pull            copy the state branch's handoffs this machine does not have
"""
import base64
import json
import os
import re

from deck.base import args, store

USAGE = "[WORDS] [--n N] [--pull] [--json] | show NAME"
JOB = "pass"
EXAMPLES = [([], "no handoffs archived"), (["show", "x"], "no handoff")]

DIR = "handoffs-all"


def _dir() -> str:
    return store.path(DIR)


def _names() -> list:
    d = _dir()
    return sorted((n for n in os.listdir(d) if n.endswith(".md")), reverse=True) if os.path.isdir(d) else []


def _read(name: str) -> str:
    with open(os.path.join(_dir(), name), encoding="utf-8") as f:
        return f.read()


def search(words: str, n: int = 10) -> list:
    """(name, hits, text) newest first; with words, only files holding every word, most hits first."""
    want = [w for w in re.findall(r"\w+", words.lower()) if w]
    rows = []
    for name in _names():
        try:
            text = _read(name)
        except OSError:
            continue
        low = text.lower()
        hits = sum(low.count(w) for w in want)
        if want and not all(w in low for w in want):
            continue
        rows.append((name, hits, text))
    if want:
        rows.sort(key=lambda r: -r[1])  # stable: newest first among equal hits
    return rows[:n]


def _body(text: str) -> str:
    """The handoff's own words: the archive file's header lines dropped, on one line."""
    parts = text.split("\n\n", 2)
    return " ".join((parts[2] if len(parts) == 3 else text).split())


def pull() -> str:
    """Copy each handoff on the state branch that this machine lacks into handoffs-all/."""
    r = store.remote()
    if not r:
        return "no remote set (deck remote set OWNER/REPO): the archive is only this machine's"
    have = set(_names())
    os.makedirs(_dir(), exist_ok=True)
    if r.get("via") == "git":
        d, head, _, err = store._git_fetch(r)
        if err:
            return f"pull failed: {err}"
        base = store._hand_path(r, "")
        code, out = store._git(d, ["ls-tree", "--name-only", f"{head}:{base.rstrip('/')}"])
        if code != 0:
            return "the state branch has no handoffs yet"
        got = 0
        for name in [x for x in out.splitlines() if x.endswith(".md") and x not in have]:
            c2, text = store._git(d, ["show", f"{head}:{base}{name}"])
            if c2 == 0:
                with open(os.path.join(_dir(), name), "w", encoding="utf-8") as f:
                    f.write(text + "\n")
                got += 1
        return f"pulled {got} handoff(s); {len(have) + got} here"
    br = r.get("branch", "deck-state")
    folder = store._hand_path(r, "").rstrip("/")
    code, out = store._gh([f"repos/{r['repo']}/contents/{folder}?ref={br}"])
    if code != 0:
        return "the state branch has no handoffs yet" if "404" in out or "Not Found" in out else f"pull failed: {out[:160]}"
    try:
        listing = json.loads(out)
    except ValueError:
        return f"pull failed: not JSON: {out[:120]}"
    got, failed = 0, 0
    for item in listing if isinstance(listing, list) else []:
        name = item.get("name", "")
        if not name.endswith(".md") or name in have:
            continue
        c2, o2 = store._gh([f"repos/{r['repo']}/contents/{folder}/{name}?ref={br}"])
        try:
            text = base64.b64decode(json.loads(o2)["content"]).decode("utf-8") if c2 == 0 else None
        except (ValueError, KeyError):
            text = None
        if text is None:
            failed += 1
            continue
        with open(os.path.join(_dir(), name), "w", encoding="utf-8") as f:
            f.write(text)
        got += 1
    return f"pulled {got} handoff(s); {len(have) + got} here" + (f"; {failed} could not be read" if failed else "")


def run(a: list, as_json: bool) -> int:
    if "--pull" in a:
        print(pull())
        a = [x for x in a if x != "--pull"]
        if not a:
            return 0
    if a[:1] == ["show"]:
        want = a[1] if len(a) > 1 else ""
        hits = [n for n in _names() if want and n.startswith(want)] or [n for n in _names() if want and want in n]
        if len(hits) != 1:
            print(f"no handoff named {want}" if not hits else f"{len(hits)} match {want}: {', '.join(hits[:5])}")
            return 1
        print(_read(hits[0]).rstrip())
        return 0
    n = int(args.flag(a, "--n", 10) or 10)
    words = " ".join(x for x in a if not x.startswith("--"))
    rows = search(words, n)
    if as_json:
        args.out_json([{"name": nm, "hits": h, "text": t} for nm, h, t in rows])
        return 0
    if not rows:
        print("no handoffs archived" + (f" hold: {words}" if words else "") +
              ("" if _names() else " here (deck handoffs --pull copies the shared ones)"))
        return 0
    for nm, _, t in rows:
        print(f"{nm[:-3]}  {_body(t)[:160]}")
    return 0
