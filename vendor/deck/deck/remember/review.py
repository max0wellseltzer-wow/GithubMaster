"""Spaced re-checking of notes (Leitner boxes, from flashcards), turned around: the card is not learned, it is
CHECKED. Memory decays in Deck already (memory.py); this asks whether a note is still TRUE, at growing intervals.

A note starts in box 0. `deck review KEY ok` moves it up a box (next check further away); `deck review KEY stale`
sends it to box 0 and tags it stale (or, with new text, revises it); `deck review KEY gone` archives it.
`deck review` lists the notes due, oldest first. Counts live in DECK_HOME/review.json (this machine).
"""
import time

from deck.remember import memory
from deck.base import store

DAYS = [1, 3, 7, 21, 60]
SKIP_TAGS = {"episode", memory.ARCHIVED}


def _path() -> str:
    return store.path("review.json")


def boxes() -> dict:
    got = store._read_json(_path(), {})
    return got if isinstance(got, dict) else {}


def due(s: dict, now: float | None = None, top: int = 10) -> list:
    """[(days overdue, key, box)] of notes whose next check has come, most overdue first."""
    now = now or time.time()
    bx = boxes()
    out = []
    for k, n in s["notes"].items():
        if SKIP_TAGS & set(n.get("tags") or []) or k.startswith(("episode-", "decision-")):
            continue
        row = bx.get(k, {})
        box = min(int(row.get("box", 0)), len(DAYS) - 1)
        last = max(float(row.get("last") or 0), memory._when(n))
        over = (now - last) / 86400 - DAYS[box]
        if over >= 0:
            out.append((round(over, 1), k, box))
    return sorted(out, key=lambda x: (-x[0], x[1]))[:top]


def mark(key: str, verdict: str, now: float | None = None) -> int:
    """Record a check; returns the note's new box."""
    with store.lock("review.lock", wait=5.0):
        bx = boxes()
        row = bx.setdefault(key, {"box": 0, "last": 0})
        row["box"] = min(int(row.get("box", 0)) + 1, len(DAYS) - 1) if verdict == "ok" else 0
        row["last"] = now or time.time()
        row["checks"] = int(row.get("checks", 0)) + 1
        store._write_json(_path(), bx)
        return row["box"]
