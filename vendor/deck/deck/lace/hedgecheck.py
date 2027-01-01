"""hedgecheck: a reply that calls its work unverified while the record shows a clean run after the last edit.

The opposite pole of doneproof on the claim axis: doneproof catches an over-claim ("done", nothing ran); this
catches an under-claim ("unverified" / "not tested", yet the code ran after its last edit and the last run did not
fail). An under-claim costs Max a check he did not need to make. It never sends the session back: it tells Max one
line (systemMessage), since the reply itself is not wrong, only more cautious than the record.

Reads doneproof's and redlast's per-session record (both on by default); with either off it may stay quiet.
"""
from . import common, doneproof, redlast

NAME = "hedgecheck"
ABOUT = "a reply that says unverified while the code ran clean after its last edit: one line to the user"


def stop(ev):
    if ev.again or not doneproof.HEDGED.search((ev.last_words or "")[-20000:]):
        return None
    key = f"{ev.sid}~{ev.agent}" if getattr(ev, "agent", "") else ev.sid
    d = common.sess_load(key, doneproof.NAME)
    r = common.sess_load(key, redlast.NAME)
    if not d.get("ran") or d.get("unrun") or r.get("red"):
        return None
    return {"message": "deck hedgecheck: the reply says it is unverified, but this session ran its code after the "
                       f"last edit (`{str(d.get('ran'))[:80]}`) and that run did not fail."}


def post_tool(ev):
    """Keep the record even with doneproof or redlast switched off (both writes are idempotent)."""
    doneproof.post_tool(ev)
    redlast.post_tool(ev)
    return None


def post_fail(ev):
    doneproof.post_fail(ev)
    redlast.post_fail(ev)
    return None
