<!-- rank 37; operator crossover (L2); generation 1; parents: deck:commands/hook.py x deck:run/packet.py; roots: deck:commands/hook.py, deck:run/packet.py; fitness 0.261 = novelty 0.726 x heredity 0.34 x (0.6 + density 0.456) x (1 + outcross 0.0) -->
# packet
"""deck hook: what Claude Code's hooks call, `deck hook EVENT` with the event JSON on stdin (not for typing)
No test runs it yet: tests/test_plugins.py UNTESTED names it."""
an optional crystallization-risk note, the integrity and uncertainty note, and a closing marker with the id;
- ids are sequential (P1, P2...) and packets are append-only: a later one supersedes an earlier one for work and
never erases it (DECK_HOME/packets/);
- a packet is made when the state is worth restoring (a task done, a handoff, a decision, a compaction, a session
that did deep work ends), never for a trivial change: one whose binding sections equal the last packet's is not
- it is generated from the canonical source (state.json and the protocol in force). If the two disagree the state
wins: every packet carries the hash of what it was built from and `deck packet check ID` says whether it is stale
- the quality tests run before it is saved: every open decision, sealed note, open step and waiting gate of the work
is in it, the directive says what is next and what is closed, the integrity note names what it cannot carry;
- it is paired with its loading instruction (the LOAD line), so a fresh context knows what binds it.
SECTIONS = ("os", "sealed", "residues", "ledger", "nonactions", "directive", "integrity")
BINDING = ("os", "sealed", "residues", "nonactions", "directive")  # the ledger moves at every tool call: not a reason
return store.path("packets")
def _index_path() -> str:
