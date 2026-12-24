<!-- rank 17; operator inversion (L2); generation 1; parents: deck:fix/verify.py; roots: deck:fix/verify.py; fitness 0.3093 = novelty 0.562 x heredity 0.51 x (0.6 + density 0.48) x (1 + outcross 0.0) -->
# verify
"""deck verify: triangulation. Each fact Deck keeps is checked against another source that was written independently,
and every disagreement is shown with both sides. Run by Max (or a string); it never runs on a hook, so it costs a
deck verify [--json]      exit 0 when every check agrees, 1 when one disagrees
Checks (docs/IDEAS.md, V-numbers):
notes     V17  a note about files vs git: a file changed after the note was written
done      V1   a done task vs its traces: an episode note, or files edited by its sessions
handoff   V4   files a handoff names vs the files its task's sessions edited
paths     V11  a task's --paths vs the files its sessions edited (workset)
claims    V10  each repo's slot holder in the live link vs the newest git claim (config lock_remote)
sessions  V9   a session the state calls working vs what the live link saw (ended, gone, archived)
twins     V30  two open tasks that say the same thing (their words), so work is not done twice
config    V12  DECK_HOME/config.json vs the amendments log: a key changed by hand, outside Deck's record
overlap   V31  two working sessions editing the same files of one repo at once (workset)
A source that is not there (live link down, no workset yet) is "unknown", never a disagreement.
def _edited(sids: list) -> set:
return {p for sid in sids for _, kind, p, _ in workset.rows_of(sid) if kind == "e"}
def _on(s: dict, tid: str) -> list:
return [k for k, v in s["sessions"].items() if v.get("task") == tid]
def _live() -> dict | None:
return live.call("state", wait_ms=800).get("state")
except (OSError, ValueError):
def check_sessions(s: dict, st: dict | None) -> list:
return [{"check": "sessions", "agree": None, "claim": "live link down: sessions not checked"}]
seen = st.get("sessions") or {}
