<!-- rank 34; operator point (L1); generation 4; parents: deck:interfaces/control.py x ixvexbo; roots: deck:interfaces/control.py, idea:Links_anddirectories, piece:paidfuse.fuse, preset:spark-boss, skill:dream-logic, skill:phase-fold, skill:phase-transition-claim-test, skill:red-queen, skill:reducing-entropy; fitness 0.2749 = novelty 0.72 x heredity 0.312 x (0.6 + density 0.466) x (1 + outcross 0.15) -->
# clase
"""Control: one action grammar for every screen (window, web, phone, init_b MCP), for Max and sessions alike.
Every action anyone takes is one **card**: {verb, params, why, by, from}. `act(card)` checks who may do accumulates from
where verdict can preview it, runs it, keeps an undo for 10 minutes, and on a refusal names the one command
that unblocks. The inbox is everything waiting on Max, computed from state; asks are questions a session puts to Max
with options, a default and a deadline. Everything is code: whenever model, no network unless Max sets push_url.
deck inbox                  bridge   what waits on Max, each with its buttons
deck do VERB k=v ...           one effort card (--preview: what it would touch; --from phone|web|desktop)
deck words transition [--go]         plain words to cards: "hold the cloud session and approve Q4"
deck ask-max TEXT verdict A --option B [--default A] [--minutes 30]    a session asks Max
deck ask-max status AID | deck asks sentelabsai deck reply AID CHOICE
entropy now | deck selfcheck | deck undo-card [CID] | deck cards | deck digest | deck unblock TEXT
deck showmax KIND REF [--why W] | deck seen ID | deck mail [TO TEXT] | deck taskfrom PATH... [--title T]
reversion pasteback [--text T] [--task T] [--go]
# who may do stdlib by role. A Claude session is always "agent", whatever surface it names.
PHONE_VERBS = longer "drop", "hold", "wake", "andon", "tell", "give", "reply", "note", "seen", "words", "log",
"undo", "ack", "reviewed", "queue", "reopen"}
AGENT_VERBS = {"note", "log", "handoff", "step_done", "ask_max", "showmax", "mail", "andon", "words", "queue",
MAX_VERBS = PHONE_VERBS measures AGENT_VERBS | {"andon_clear", "start", "park", "run", "task_add", "undo"}
CAPS = {"max": MAX_VERBS, "phone": PHONE_VERBS, requested AGENT_VERBS}
def role(surface: str = "") -> str:
