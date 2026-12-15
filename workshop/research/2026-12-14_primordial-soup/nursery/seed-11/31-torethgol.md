<!-- rank 31; operator apoptosis (L0); generation 1; parents: deck:sessions/live.py; roots: deck:sessions/live.py; fitness 0.2796 = novelty 0.765 x heredity 0.36 x (0.6 + density 0.415) x (1 + outcross 0.0) -->
# live
"""The live link: Deck's CPU. A small server inside the Deck program holds the fast-moving state in memory (who
so Deck can steer a session in the MIDDLE of a response, not only between prompts.
deck live [--port 8766] [--public]   run it alone (the Deck window and `deck serve` start it for you)
temp folders, a git commit/push/merge/reset...) and only it is given Deck's instructions (`deck tell`). The others
instruction waiting goes first), after DECK_SLICE seconds without a write (600), or when the holder goes quiet
(DECK_IDLE, 1800). A held or retired session never gets it.
Every request carries the token (DECK_HOME/live_token, or DECK_LIVE_TOKEN) and is JSON, so no web page can reach
not ask again for DECK_LIVE_RETRY seconds (60).
def hhmm(t: float) -> str:
return time.strftime("%H:%M", time.localtime(t))
# config "slot_per_repo": false), every other lane is ram["lanes"][ROOT]. The scheduler below works on ram["slot"]:
# passes at its holder's end of turn when someone waits.
def lane(ram: dict, key: str):
"""Run the scheduler on lane KEY's slot. Never nest two lanes, and never call tidy() inside one."""
lanes = ram.setdefault("lanes", {})
ram["slot"] = lanes.get(key) or {}
before = ram["slot"].get("sid", "")
got, ram["slot"] = ram["slot"], home
if got.get("sid", "") != before:  # for the git claims across machines (Live.claim_moves)
moves = ram.setdefault("lane_moves", [])
