"""pen_lock - a portable one-writer "pen" for any repo, with ask-before-you-force built in (backs writer-pen).

The writer-pen protocol for projects that don't have tv_core.writer: a lock file holds the current writer's
label, claim id, and claim time. claim() fails while someone else holds it; release() requires the matching
claim id; and force() REFUSES unless you name who gave the OK (the holder or the owner) - so "the pid looks
dead" can never be the reason, because staleness is never inferred. Inside the Autotrade repo,
`python -m tv_core.writer` remains the in-repo pen.

    from pen_lock import Pen
    pen = Pen(".pen.json"); cid = pen.claim("land feature X")
    pen.release(cid)
    pen.force(ok_from="holder via #41", label="urgent")   # only with an explicit OK
    python pen_lock.py --selftest
"""
from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path


class PenHeld(Exception):
    pass


class Pen:
    def __init__(self, path):
        self.path = Path(path)

    def status(self):
        if not self.path.exists():
            return None
        return json.loads(self.path.read_text(encoding="utf-8"))

    def claim(self, label: str) -> str:
        cur = self.status()
        if cur:
            raise PenHeld(f"pen held by '{cur['label']}' since {cur['t']} - ask the holder; never force on a guess")
        cid = uuid.uuid4().hex
        self.path.write_text(json.dumps({"label": label, "claim_id": cid, "t": time.time()}), encoding="utf-8")
        return cid

    def release(self, claim_id: str) -> None:
        cur = self.status()
        if not cur:
            return
        if cur["claim_id"] != claim_id:
            raise PenHeld("claim id does not match - you cannot release someone else's pen")
        self.path.unlink()

    def force(self, ok_from: str, label: str) -> str:
        """Override a held pen. Requires a non-empty `ok_from` naming who approved it; records it."""
        if not ok_from or not ok_from.strip():
            raise PenHeld("refusing to force: name who gave the OK (holder or owner). A dead-looking pid is not an OK.")
        prev = self.status()
        cid = uuid.uuid4().hex
        self.path.write_text(json.dumps({"label": label, "claim_id": cid, "t": time.time(),
                                         "forced_over": prev, "ok_from": ok_from}), encoding="utf-8")
        return cid


def _selftest() -> bool:
    import tempfile
    ok = {}
    pen = Pen(Path(tempfile.mkdtemp()) / ".pen.json")
    cid = pen.claim("wave 1")
    ok["a free pen can be claimed"] = (pen.status()["label"] == "wave 1")
    held = False
    try:
        pen.claim("wave 2")
    except PenHeld:
        held = True
    ok["a second claim is refused while held"] = held
    wrong = False
    try:
        pen.release("not-the-id")
    except PenHeld:
        wrong = True
    ok["release with the wrong claim id is refused"] = wrong
    noforce = False
    try:
        pen.force(ok_from="", label="impatient")
    except PenHeld:
        noforce = True
    ok["force without a named OK is refused"] = noforce
    pen.force(ok_from="holder on #41", label="urgent")
    st = pen.status()
    ok["force with a named OK succeeds and records who approved"] = (st["ok_from"] == "holder on #41"
                                                                     and st["forced_over"]["label"] == "wave 1")
    pen.release(st["claim_id"])
    ok["the right claim id releases the pen"] = (pen.status() is None)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
