"""lift.stale: at session start, names the passing claims whose file changed since the claim pinned it.

    SessionStart hook:  python -S -B .claude/hooks/lift_stale.py --hook     startup: one line per stale claim, silent if none
    python lift_stale.py --selftest

Card 291 (test/lift; bred from claims.tests x ack-hash-falsifier-count, crossover: claims.tests checks a claim, the child
pins the file's hash to it and says when that file moved since). It asks: which passing claims are older than their code?
claims.md in the repo root has one line per claim: `- id=<claim-id> file=<path> sha=<8 hex>`. The sha is the first eight
hex digits of the file's sha256 when the claim was made. A claim whose file now hashes differently is listed; a missing
file is listed too. Cost every session: one hook run at start; one line per stale claim; 0 bytes when none.
Measured: not measured. The card's kill test (no claim on an unchanged file listed in 100, no change missed in 100) has not been run.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

PIN = re.compile(r"^- id=(\S+) file=(\S+) sha=([0-9a-f]{8})\s*$", re.M)


def stale_claims(top: Path) -> list:
    try:
        text = (top / "claims.md").read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for claim, name, pinned in PIN.findall(text):
        try:
            now = hashlib.sha256((top / name).read_bytes()).hexdigest()[:8]
        except OSError:
            now = "missing"
        if now != pinned:
            out.append(f"{claim} ({name})")
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    found = stale_claims(kit.root(ev))
    if not found:
        return None
    return kit.context("SessionStart", "[lift.stale] claims older than their file:\n" + "\n".join(found))


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    (top / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    pin = hashlib.sha256(b"x = 1\n").hexdigest()[:8]
    (top / "claims.md").write_text(f"- id=held file=a.py sha={pin}\n", encoding="utf-8")
    bad = []
    bad += ["unchanged file listed"] * (reply(ev) is not None)
    (top / "a.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
    said = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["changed file not listed"] * ("held (a.py)" not in said)
    (top / "claims.md").write_text(f"- id=gone file=nope.py sha={pin}\n", encoding="utf-8")
    bad += ["missing file not listed"] * ("gone (nope.py)" not in str(reply(ev)))
    bad += ["spoke on a resume"] * (reply({**ev, "hook_event_name": "UserPromptSubmit"}) is not None)
    return kit.report("LIFT.STALE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
