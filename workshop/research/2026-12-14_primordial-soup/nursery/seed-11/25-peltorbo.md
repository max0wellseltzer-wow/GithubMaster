<!-- rank 25; operator parthenogenesis (L2); generation 1; parents: deck:handoff/archive.py; roots: deck:handoff/archive.py; fitness 0.2875 = novelty 0.784 x heredity 0.351 x (0.6 + density 0.445) x (1 + outcross 0.0) -->
# archive
last Stop left none, so a restore or a fresh start always has one. No model, no tokens.
A session is archived when one of these holds (first match wins):
retired     deck retire / deck swap moved its task to a fresh session
return float(calendar.timegm(time.strptime(t, "%Y-%m-%d %H:%M:%S")))
uncommitted in its folder
Reversible: the session's status, reason and card stay in the archive record; `deck archive restore SID` (or the
slots = [live._slot_of(ram, k) for k in live.lane_keys(ram)]  # every lane: a holder anywhere is busy
def live_op(ram: dict, name: str, sid: str, a: dict, t: float) -> dict:
return {"slot": ram.get("slot", {}).get("sid", ""), "waiting": [w for sl in slots for w in sl.get("waiting", [])],
def system_hold(reason: str) -> str:
"""core's time (UTC, "%Y-%m-%d %H:%M:%S") as epoch seconds; 0 when empty or odd."""
a tool of its is running, it was active in the last DECK_ARCHIVE_GRACE seconds, its transcript has open items not
"holders": [sl["sid"] for sl in slots if sl.get("sid")],
and never when any of these holds (checked first): it holds the slot or waits for it, an instruction waits for it,
# ---------------- the live link's side (pure changes to its RAM) ----------------
