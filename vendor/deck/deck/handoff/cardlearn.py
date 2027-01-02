"""Cards that learn their own layout (roadmap step 9). No model: Deck watches what a session does with its card.

When a session starts from a card (a rebirth or a compaction), the card's optional sections and their items are
recorded: FILES (paths), LOOK UP (note keys), OPEN QUESTIONS (question keys), UNCOMMITTED and CLOSED. At the session's
end each is scored:
  FILES used          the session read or edited a listed file
  LOOK UP used        it opened a pointed-to note (deck get)
  OPEN QUESTIONS used one of them was answered
  UNCOMMITTED, CLOSED protective: counted as given, never as used (they are there to stop a mistake, not to read)
Rates are kept per project in DECK_HOME/cardstats.json as [used, given]. When a card is over its byte cap, its
optional sections are kept in order of (used + 1) / (given + 2), so each project's cards keep what its sessions use.
"""
import re

from deck.base import store

OPTIONAL = {"UNCOMMITTED": "uncommitted", "CLOSED": "closed", "OPEN QUESTIONS": "questions", "FILES": "files",
            "LOOK UP": "lookup"}
PROTECT = {"uncommitted", "closed"}


def section(part: str) -> str:
    """The optional section a card line is, or ''."""
    for head, name in OPTIONAL.items():
        if part.startswith(head):
            return name
    return ""


def _path() -> str:
    return store.path("cardstats.json")


def load() -> dict:
    got = store._read_json(_path(), {})
    return got if isinstance(got, dict) else {}


def rate(project: str, name: str, cs: dict | None = None) -> float:
    if name in PROTECT:
        return 0.75  # protective sections: kept ahead of an unproven one, behind one sessions really use
    used, given = ((cs or load()).get("rates", {}).get(project or "-", {}).get(name) or [0, 0])
    return (used + 1) / (given + 2)


def items(card: str) -> dict:
    """{section: [items]} of a card's optional sections."""
    out = {}
    for ln in card.splitlines():
        name = section(ln)
        if not name:
            continue
        body = ln.split(": ", 1)[1] if ": " in ln else ""
        if name == "files":
            out[name] = [re.sub(r"\s*\([^)]*\)$", "", x.strip()) for x in body.split(", ") if x.strip()]
        elif name == "lookup":
            out[name] = [x.split()[1] for x in body.split(", ") if len(x.split()) > 1 and x.split()[0] != "lib"]
        elif name == "questions":
            out[name] = re.findall(r"\b(q-[\w-]+?):", body)
        else:
            out[name] = []
    return out


def given(sid: str, project: str, card: str) -> None:
    got = items(card)
    if not sid or not got:
        return
    try:
        with store.lock("cardstats.lock", wait=2.0):
            cs = load()
            cs.setdefault("given", {})[sid] = {"project": project or "-", "items": got}
            store._write_json(_path(), cs)
    except (OSError, TimeoutError):
        pass


def score(sid: str, state: dict) -> dict:
    """At the session's end: which sections it used. Updates the project's rates once. Returns {section: used}."""
    from deck.remember import memory, workset
    try:
        with store.lock("cardstats.lock", wait=2.0):
            cs = load()
            g = (cs.get("given") or {}).pop(sid, None)
            if not g:
                return {}
            touched = {p for _, _, p, _ in workset.rows_of(sid)}
            opened = memory.opened(sid)
            out = {}
            for name, its in g["items"].items():
                if name == "files":
                    out[name] = any(p in touched for p in its)
                elif name == "lookup":
                    out[name] = any(k in opened for k in its)
                elif name == "questions":
                    out[name] = any("answered" in ((state["notes"].get(k) or {}).get("tags") or []) for k in its)
                else:
                    out[name] = False
                r = cs.setdefault("rates", {}).setdefault(g["project"], {}).setdefault(name, [0, 0])
                r[0] += int(out[name])
                r[1] += 1
            store._write_json(_path(), cs)
            return out
    except (OSError, TimeoutError):
        return {}


def pack(parts: list, cap: int, project: str) -> list:
    """The parts that fit in cap bytes: every required part first (in order; the last, the confirmation line, always),
    then optional sections by how often this project's sessions used them. Output keeps the card's order."""
    cs = load()
    size = lambda p: len(p.encode()) + 1  # noqa: E731
    keep, used = set(), 0
    for i, p in enumerate(parts):
        if not section(p) and (used + size(p) <= cap or i == len(parts) - 1):
            keep.add(i)
            used += size(p)
    opt = sorted((i for i, p in enumerate(parts) if section(p)), key=lambda i: -rate(project, section(parts[i]), cs))
    for i in opt:
        if used + size(parts[i]) <= cap:
            keep.add(i)
            used += size(parts[i])
    return [p for i, p in enumerate(parts) if i in keep]
