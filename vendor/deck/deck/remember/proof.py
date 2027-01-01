"""Proven memory: a note is ranked by use (memory.py) and trusted only with proof.

Every note has a state, worked out here from records each time the note is handed over, never typed in:
    proven    it has a proof, every proof holds, and nothing it points at has changed since
    unproven  it has no proof, or one this machine cannot check: handed over as before, unmarked
    stale     a proof was last checked longer ago than its half-life, or a file or line the note points at
              changed or is gone
    wrong     a proving command fails, or its tested claim failed or was buried: left out of every automatic
              recall; `deck get KEY` and `deck recall WORDS` still show it, and say why
A proof is one of two things, each checked by a part Deck already had:
    fact:NAME  a command with a half-life (remember/facts.py). `deck note KEY TEXT --probe CMD [--half 1d]` sets
               the fact KEY and ties the note to it. The command stays in this machine's facts.json, never in the
               shared state, so a note cannot carry a command to another machine.
    book:ID    a claim in the brace book (brace/book.py): proven while its newest verdict is PASS
A file or a `file:line` that a note names is not a proof: it is how code sees that the note went stale
(memory.stale, remember/anchors.py).

Only `sweep` (`deck prove`) runs a command or follows a pointer through git. A hook, `deck get` and an MCP client
read the last result. `sweep` appends each change of state (proven -> wrong, wrong -> proven: the memory's record of
being wrong, after brain's doubt.py) to DECK_HOME/memory.chain.jsonl, hash-linked in the brace book's format
(autotrade.2 core/chain.py). It edits no note.
"""
import json
import os
import time

from deck.base import store
from deck.remember import facts

FILE, CHAIN = "proof.json", "memory.chain.jsonl"
HALF = "1d"  # a note's proving command is run again after a day, unless --half says otherwise
KINDS = ("fact", "book")
STATES = ("proven", "unproven", "stale", "wrong")
BROKEN = ("gone", "edited", "commit NOT in branch")  # what anchors.resolve says of a pointer that no longer holds


def split(proof: str) -> tuple:
    kind, _, name = str(proof).partition(":")
    return kind, name


def valid(proof: str) -> str:
    """'' when the proof can be checked here, else why not."""
    kind, name = split(proof)
    if kind not in KINDS or not name:
        return f"a proof is fact:NAME or book:ID, not {proof!r}"
    if kind == "fact" and name not in facts._all():
        return f"no fact {name} on this machine (deck fact set {name} --probe CMD, or deck note KEY TEXT --probe CMD)"
    if kind == "book":
        from deck.brace import book
        if name not in book.status():
            return f"no claim {name} in the brace book (deck book)"
    return ""


def _last() -> dict:
    d = store._read_json(store.path(FILE), {})
    return d if isinstance(d, dict) else {}


def _fact(name: str, now: float, all_facts: dict) -> tuple:
    f = all_facts.get(name)
    if not f:
        return "unproven", f"its proving command ({name}) is not on this machine", 0.0
    at = float(f.get("at") or 0)
    if not f.get("ok"):
        return "wrong", f"its check fails: {f.get('answer') or 'no output'}", at
    if now - at >= float(f.get("half") or 1800):
        return "stale", f"last proved {facts._ago(now - at)}", at
    return "proven", f"proven {facts._ago(now - at)}", at


def _book(name: str) -> tuple:
    from deck.brace import book
    e = book.status().get(name)
    if not e:
        return "unproven", f"claim {name} is not in this brace book", 0.0
    if e["status"] == "surviving":
        return "proven", f"proven: claim {name} passed", 0.0
    if e["status"] == "dead":
        return "wrong", f"claim {name} was buried: {(e.get('grave') or {}).get('cause', '')}".rstrip(": "), 0.0
    if e["status"] == "unproven" and (e.get("verdict") or {}).get("verdict") == "FAIL":
        return "wrong", f"claim {name} failed its test", 0.0
    return "unproven", f"claim {name} has no passing verdict yet ({e['status']})", 0.0


def _stamp(sec: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(sec))


def state(s: dict, key: str, cwd: str = "", now: float | None = None, last: dict | None = None) -> tuple:
    """(state, why) of one note, from what is on record: no command is run and no pointer followed here."""
    from deck.remember import memory
    note = s["notes"].get(key) or {}
    now = time.time() if now is None else now
    got, all_facts = [], None
    for proof in note.get("proof") or []:
        kind, name = split(proof)
        if kind == "fact":
            all_facts = facts._all() if all_facts is None else all_facts
            got.append(_fact(name, now, all_facts))
        elif kind == "book":
            got.append(_book(name))
        else:  # a kind a newer Deck wrote: it cannot be checked here, so it proves nothing here
            got.append(("unproven", f"this Deck cannot check {proof}", 0.0))
    for want in ("wrong", "stale"):
        hit = next((g for g in got if g[0] == want), None)
        if hit:
            return hit[0], hit[1]
    # what it points at: a file git changed after the note was written (or after its newest proof), a pointer the
    # last sweep found broken (kept only while the note's text is the one that sweep read)
    since = max([g[2] for g in got] + [memory._when(note)])
    moved = memory.stale({**note, "t": _stamp(since)}, cwd) if cwd and since else ""
    if moved:
        return "stale", f"{moved} changed since"
    row = (_last() if last is None else last).get(key) or {}
    if row.get("t") == note.get("t") and row.get("pointers"):
        old, how = row["pointers"][0]
        return "stale", f"{old} is {how}" if how != "commit NOT in branch" else f"commit {old} is not in this branch"
    if got and all(g[0] == "proven" for g in got):
        return "proven", got[0][1]
    return "unproven", next((g[1] for g in got if g[0] == "unproven"), "")


def mark(s: dict, key: str, cwd: str = "", now: float | None = None) -> str:
    """What follows a note's line where it is handed over. '' for an unproven note: its line is as it always was.
    A file that changed keeps the words it had before proofs existed ("maybe stale: F changed since")."""
    st, why = state(s, key, cwd, now)
    if st == "proven":
        return f" ({why})"
    if st == "stale":
        return f" ({'maybe ' if why.endswith('changed since') else ''}stale: {why})"
    if st == "wrong":
        return f" (WRONG: {why})"
    return ""


def held(s: dict, keys: list, now: float | None = None) -> list:
    """keys without the wrong notes: a note whose proof fails is not put in front of a session unasked."""
    if not any((s["notes"].get(k) or {}).get("proof") for k in keys):
        return list(keys)
    return [k for k in keys if state(s, k, "", now)[0] != "wrong"]


# ---------------- the chain (the brace book's format: n, at, prev, data, hash) ----------------

def chain_path() -> str:
    return store.path(CHAIN)


def verify() -> tuple:
    """(ok, lines, newest hash, why not)."""
    from deck.brace import book
    return book.verify(chain_path())


def _append(items: list) -> list:
    """The only way in: the brace book's own append, on this chain. It refuses on a broken chain."""
    from deck.brace import book
    return book._append(items, chain_path())


def history(key: str = "") -> list:
    """Every recorded change of state, oldest first (one note's when key is given)."""
    out = []
    try:
        with open(chain_path(), encoding="utf-8") as fh:
            for ln in fh:
                d = (json.loads(ln) if ln.strip() else {}).get("data") or {}
                if d.get("kind") == "state" and (not key or d.get("key") == key):
                    out.append(d)
    except (OSError, ValueError):
        pass
    return out


# ---------------- the sweep ----------------

def _pointers(note: dict, cwd: str) -> list | None:
    """[[pointer, how]] for each `file:line` or commit in the note's text that no longer holds; None when this
    folder is not the repo the note was written about (nothing can be said from here: a note with no repo of its
    own is never judged against whichever repo the sweep happens to run in)."""
    from deck.remember import anchors, memory
    text = note.get("text") or ""
    if not (anchors.POINTER.search(text) or anchors.SHA.search(text)):
        return []
    root = memory.repo_root(cwd) if cwd else ""
    if not root or os.path.basename(root) != note.get("repo"):
        return None
    born = int(memory._when(note))
    pin = anchors.git(root, "rev-list", "-1", f"--before={born}", "HEAD").strip() if born else ""
    return [[r["old"], r["how"]] for r in anchors.resolve(root, text, pin) if r["how"] in BROKEN]


def sweep(s: dict, cwd: str = "", keys: list | None = None, now: float | None = None, run=None,
          write: bool = True, by: str = "", force: bool | None = None) -> dict:
    """Re-check the proofs and pointers of the live notes, or of keys. A proving command is run when its last run is
    older than its half-life; force runs it whatever its age (the default when keys are named).
    {checked, counts: {state: n}, changed: [{key, was, now, why}], wrong: [(key, why)], ran: n}."""
    force = bool(keys) if force is None else force
    if write:  # a broken chain stops the sweep before any command runs: what it found could not be recorded
        ok, _n, _head, why = verify()
        if not ok:
            raise ValueError(f"{CHAIN} is broken, nothing run and nothing written: {why} (deck prove verify)")
    from deck.remember import memory
    now = time.time() if now is None else now
    todo = [k for k in (keys if keys else memory.live_keys(s)) if k in s["notes"]]
    last, ran = _last(), 0
    for k in todo:
        note = s["notes"][k]
        for proof in note.get("proof") or []:
            kind, name = split(proof)
            f = facts._all().get(name) if kind == "fact" else None
            if not f:
                continue
            if force or now - float(f.get("at") or 0) >= float(f.get("half") or 1800):
                facts.put(name, f["probe"], float(f.get("half") or 1800), f.get("text") or name, now, run)
                ran += 1
        found = _pointers(note, cwd)
        row = last.setdefault(k, {})
        if found is not None:
            row.update(t=note.get("t", ""), pointers=found)
    counts, changed, wrong = {x: 0 for x in STATES}, [], []
    for k in todo:
        st, why = state(s, k, cwd, now, last)
        counts[st] += 1
        row = last.setdefault(k, {})
        was = row.get("state") or "unproven"
        if st != was:
            changed.append({"kind": "state", "key": k, "was": was, "now": st, "why": why, **({"by": by} if by else {})})
        row.update(state=st, at=round(now))
        if st == "wrong":
            wrong.append((k, why))
    for k in [k for k, row in last.items() if k not in s["notes"] or (row.get("state") == "unproven"
                                                                      and not row.get("pointers"))]:
        del last[k]  # only what a hook needs to read is kept: no row means unproven, nothing broken
    if write:
        with store.lock("proof.lock", wait=5.0):
            if changed:
                _append(changed)
            store._write_json(store.path(FILE), last)
    return {"checked": len(todo), "counts": counts, "changed": changed, "wrong": wrong, "ran": ran}
