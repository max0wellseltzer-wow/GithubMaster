<!-- rank 29; operator parthenogenesis (L2); generation 1; parents: deck:interfaces/control.py; roots: deck:interfaces/control.py; fitness 0.2889 = novelty 0.776 x heredity 0.364 x (0.6 + density 0.423) x (1 + outcross 0.0) -->
# col
deck pasteback [--text T] [--task T] [--go]
AGENT_VERBS = {"note", "log", "handoff", "step_done", "ask_max", "showmax", "mail", "andon", "words", "queue",
deck ask-max TEXT --option A --option B [--default A] [--minutes 30]    a session asks Max
c["cards"].append({"id": cid, "t": t, "verb": verb, "params": params, "by": by, "from": surface,
return f"{prefix}{c['seq']}"
"result": str(result)[:300], "ok": bool(ok), **({"undo": undo} if undo else {}),
deck showmax KIND REF [--why W] | deck seen ID | deck mail [TO TEXT] | deck taskfrom PATH... [--title T]
deck inbox                     what waits on Max, each with its buttons
# who may do what, by role. A Claude session is always "agent", whatever surface it names.
deck do VERB k=v ...           one action card (--preview: what it would touch; --from phone|web|desktop)
that unblocks. The inbox is everything waiting on Max, computed from state; asks are questions a session puts to Max
def role(surface: str = "") -> str:
where (capabilities), can preview it, runs it, keeps an undo for 10 minutes, and on a refusal names the one command
CAPS = {"max": MAX_VERBS, "phone": PHONE_VERBS, "agent": AGENT_VERBS}
PHONE_VERBS = {"approve", "drop", "hold", "wake", "andon", "tell", "give", "reply", "note", "seen", "words", "log",
