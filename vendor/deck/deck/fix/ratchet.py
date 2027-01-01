"""Ratchets (mechanics: a pawl lets the wheel turn one way only): a number that may only get better.

`deck ratchet add NAME up|down CMD` (Max): CMD prints a number (its last number counts), e.g. the test count (up)
or lint warnings (down). `deck ratchet check [NAME]` runs it: worse than the best seen fails (exit 1), better moves
the best. Use it as a gate step: `deck ratchet check tests`. Definitions in config "ratchets"; bests in
DECK_HOME/ratchet.json (this machine).
"""
import re
import subprocess

from deck.base import store

NUM = re.compile(r"-?\d+(?:\.\d+)?")


def defs() -> dict:
    return dict(store.config().get("ratchets") or {})


def bests() -> dict:
    got = store._read_json(store.path("ratchet.json"), {})
    return got if isinstance(got, dict) else {}


def measure(cmd: str, cwd: str = "", timeout: float = 600) -> float | None:
    try:
        p = subprocess.run(cmd, shell=True, cwd=cwd or None, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    nums = NUM.findall((p.stdout or "") + "\n" + (p.stderr or ""))
    return float(nums[-1]) if nums else None


def check(name: str, cwd: str = "") -> tuple[bool, str]:
    d = defs().get(name)
    if not d:
        return False, f"no ratchet {name}"
    v = measure(d["cmd"], cwd or d.get("cwd", ""))
    if v is None:
        return False, f"{name}: its command printed no number"
    with store.lock("ratchet.lock", wait=5.0):
        b = bests()
        best = (b.get(name) or {}).get("best")
        up = d.get("dir", "up") == "up"
        worse = best is not None and (v < best if up else v > best)
        if worse:
            return False, f"{name} slipped: {v:g} vs best {best:g} ({'higher' if up else 'lower'} is better)"
        better = best is None or v != best
        b[name] = {"best": v}
        store._write_json(store.path("ratchet.json"), b)
    return True, f"{name} {v:g}" + (f" (best was {best:g}; the ratchet moved)" if better and best is not None else
                                    " (first reading)" if best is None else " (holds)")
