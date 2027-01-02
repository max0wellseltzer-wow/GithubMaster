"""deck scale: how close this Deck is to each limit it has, measured on this machine, with a warning before one is hit.

Every number is measured now on the real state, never estimated: a state write (encode + decode of state.json), a
recall over the notes, the biggest files in DECK_HOME, and what the live link holds. Each has a ceiling; a reading
past half of it is flagged so there is time to act (deck memory archive, deck weed, a cleanup string).
"""
import json
import os
import time

from deck.remember import memory
from deck.base import store

CEILINGS = {  # name: (limit, unit, what to do when near it)
    "write_ms": (100, "ms", "archive old notes (deck memory) or weed (deck weed --yes)"),
    "recall_ms": (150, "ms", "archive cold notes: deck memory, then deck memory archive KEY"),
    "state_mb": (50, "MB", "the shared copy is read through git blobs (100 MB cap): archive old notes and episodes"),
    "home_mb": (2000, "MB", "deck bank prune; delete old DECK_HOME/fresh and undo files"),
}


def _ms(fn, n: int = 3) -> float:
    ts = []
    for _ in range(n):
        a = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - a)
    return round(sorted(ts)[n // 2] * 1000, 1)


def measure() -> dict:
    s = store.load_local()
    p = store.path("state.json")
    size = os.path.getsize(p) if os.path.isfile(p) else 0
    text = json.dumps(s, sort_keys=True, separators=(",", ":"))
    write = _ms(lambda: json.loads(json.dumps(json.loads(text), sort_keys=True, separators=(",", ":"))))
    keys = memory.live_keys(s)
    query = s["notes"][keys[len(keys) // 2]]["text"][:120] if keys else ""
    recall = _ms(lambda: memory.rank(s, query)) if query else 0.0
    files = []
    for root, _, names in os.walk(store.home()):
        for n in names:
            try:
                files.append((os.path.getsize(os.path.join(root, n)), os.path.relpath(os.path.join(root, n), store.home())))
            except OSError:
                pass
    live = {}
    try:
        from deck.sessions import live as lv
        st = lv.call("state", wait_ms=500).get("state", {})
        live = {"sessions": len(st.get("sessions") or {}), "lanes": len(st.get("lanes") or {}) + 1}
    except (OSError, ValueError):
        pass
    return {"state_mb": round(size / 1e6, 2), "notes": len(s["notes"]), "tasks": len(s["tasks"]),
            "sessions": len(s["sessions"]), "write_ms": write, "recall_ms": recall,
            "home_mb": round(sum(f[0] for f in files) / 1e6, 1),
            "biggest": [{"file": f, "mb": round(b / 1e6, 2)} for b, f in sorted(files, reverse=True)[:5]],
            "live": live, "remote": bool(store.remote())}


def warnings(m: dict) -> list:
    out = []
    for k, (limit, unit, act) in CEILINGS.items():
        if m.get(k, 0) >= limit / 2:
            out.append(f"{k} {m[k]} {unit} is {'past' if m[k] >= limit else 'over half of'} its ceiling {limit} {unit}: {act}")
    return out


def text(m: dict) -> str:
    lines = [f"state {m['state_mb']} MB: {m['notes']} notes, {m['tasks']} tasks, {m['sessions']} sessions"
             + (" (shared)" if m["remote"] else ""),
             f"write {m['write_ms']} ms (ceiling {CEILINGS['write_ms'][0]}), recall {m['recall_ms']} ms "
             f"(ceiling {CEILINGS['recall_ms'][0]})",
             f"DECK_HOME {m['home_mb']} MB; biggest: " + ", ".join(f"{b['file']} {b['mb']} MB" for b in m["biggest"][:3])]
    if m["live"]:
        lines.append(f"live link: {m['live']['sessions']} sessions, {m['live']['lanes']} lanes")
    w = warnings(m)
    lines += [f"WARN {x}" for x in w] or ["all under half their ceilings"]
    return "\n".join(lines)
