"""The event spine: every slot move, model or effort change, retire, swap and bloat call, in order and hash-chained.

The live link keeps the newest RING events in RAM and its saver appends them to DECK_HOME/journal.jsonl, once a
second, off the hook path. Each event carries seq (a cursor) and h = sha1(previous h + the event): an edited, dropped
or reordered line breaks the chain at that line (deck journal verify). A reader keeps its own cursor (deck journal
--as NAME), so the window, a cloud session and a restarted link all catch up from where they stopped. Costs no tokens:
nothing here is ever sent to a model.
"""
import hashlib
import json
import os

RING = 1000
ROTATE = 5 * 1024 * 1024


def _hash(prev: str, e: dict) -> str:
    return hashlib.sha1((prev + json.dumps(e, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()[:16]


def add(ram: dict, kind: str, sid: str, t: float, **facts) -> dict:
    j = ram.setdefault("journal", {})
    j.setdefault("seq", 0)
    j.setdefault("head", "")
    j["seq"] += 1
    se = (ram.get("sessions") or {}).get(sid) or {}
    by = "/".join(x for x in (se.get("model"), se.get("effort")) if x)  # byline (#187): who wrote this line
    e = {"seq": j["seq"], "t": round(t, 3), "kind": kind, "sid": sid[:8], **({"by": by} if by else {}), **facts}
    e["h"] = _hash(j["head"], e)
    j["head"] = e["h"]
    ring = j.setdefault("ring", [])
    ring.append(e)
    del ring[:-RING]
    j.setdefault("out", []).append(e)
    return e


def since(ram: dict, cursor: int, n: int = 200) -> list:
    return [e for e in (ram.get("journal") or {}).get("ring", []) if e["seq"] > cursor][:n]


def take_out(ram: dict) -> list:
    """The events not yet on disk (the saver calls this under the lock)."""
    j = ram.get("journal") or {}
    out, j["out"] = j.get("out", []), []
    return out


def append(path: str, events: list) -> None:
    if not events:
        return
    try:
        if os.path.getsize(path) > ROTATE:
            os.replace(path, path + ".1")
    except OSError:
        pass
    with open(path, "a", encoding="utf-8") as f:
        f.write("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in events))


def read(path: str) -> list:
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    out.append({"seq": -1, "bad": ln[:80]})
    except OSError:
        pass
    return out


def read_all(path: str, lo: int = 0, hi: int = 1 << 62) -> list:
    """The events lo < seq < hi still on disk, current file and rotated one, in seq order. The current file is read
    first, so a rotation between the two reads loses nothing; a line's seq is read before it is parsed, so a long
    file costs a scan, not a parse of every line."""
    import re
    lead = re.compile(r'\{"seq":\s*(-?\d+)')
    got = {}
    for p in (path, path + ".1"):
        try:
            with open(p, encoding="utf-8") as f:
                for ln in f:
                    m = lead.match(ln)
                    if m and lo < int(m.group(1)) < hi:
                        try:
                            e = json.loads(ln)
                        except ValueError:
                            continue
                        got.setdefault(e["seq"], e)
        except OSError:
            pass
    return [got[k] for k in sorted(got)]


def tail(path: str) -> dict:
    """The newest event on disk ({} when none): a live link that lost its RAM picks up the chain from here."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 65536))
            rows = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return {}
    for ln in reversed(rows):
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if isinstance(e, dict) and isinstance(e.get("seq"), int) and e.get("h"):
            return e
    return {}


def catch_up(ram: dict, path: str, cursor: int, head: str = "", n: int = 200) -> dict:
    """What a reader at `cursor` has not seen: RAM's ring and unsaved events, and the file for what RAM no longer
    holds (a reader away for more than RING events). head is the hash of the reader's last event: if the journal
    at that seq says otherwise (rewritten, or started over), the reader starts again from 0 (reset). Events gone
    for good (rotated away) are named in lost. Never a silent skip."""
    j = ram.get("journal") or {}
    mem = {e["seq"]: e for e in list(j.get("out", [])) + list(j.get("ring", []))}
    seq = j.get("seq", 0)
    reset = cursor > seq
    first_mem = min(mem) if mem else seq + 1
    if not reset and cursor and head:
        at = mem.get(cursor) or next(iter(read_all(path, cursor - 1, cursor + 1)), None)
        reset = at is not None and at.get("h") != head
    if reset:
        cursor = 0
    disk = read_all(path, cursor, first_mem) if cursor + 1 < first_mem else []
    events = disk + [mem[k] for k in sorted(mem) if k > cursor]
    first = events[0]["seq"] if events else seq + 1
    lost = [cursor + 1, first - 1] if first > cursor + 1 else []
    return {"events": events[:n], "seq": seq, "head": j.get("head", ""), "reset": reset, "lost": lost}


def verify(events: list) -> str:
    """'' when the chain holds, else where it breaks. The first line's own hash is trusted (rotation cuts the file)."""
    prev = None
    for i, e in enumerate(events):
        if "h" not in e:
            return f"line {i + 1}: not an event"
        body = {k: v for k, v in e.items() if k != "h"}
        if prev is not None and (e["seq"] != prev["seq"] + 1 or _hash(prev["h"], body) != e["h"]):
            return f"line {i + 1} (seq {e.get('seq')}): the chain breaks here"
        prev = e
    return ""


def line(e: dict) -> str:
    import time
    rest = " ".join(f"{k}={v}" for k, v in e.items() if k not in ("seq", "t", "kind", "sid", "h"))
    return f"{e['seq']:>6} {time.strftime('%H:%M:%S', time.localtime(e['t']))} {e['kind']:<8} {e['sid']:<8} {rest}"
