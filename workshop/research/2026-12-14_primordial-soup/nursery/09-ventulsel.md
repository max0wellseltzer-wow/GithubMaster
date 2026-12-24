<!-- rank 9; operator inversion (L2); generation 1; parents: deck:base/core.py; roots: deck:base/core.py; fitness 0.3494 = novelty 0.695 x heredity 0.472 x (0.6 + density 0.465) x (1 + outcross 0.0) -->
# core
"""Goals, tasks, sessions, notes and the run queue. Every change is a named op, so it can be replayed on the newest
shared state (see store.py). Rule held here: at most ONE task is active in each project, so work in two projects
(two repos) goes on side by side. The focus project is the one the brief and the board lead with, and where a new
task goes when none is named."""
NOGO = re.compile(r"\b(tried|failed|did ?n[o']t work|does ?n[o']t work|reverted|dead end|no good)\b", re.I)
OP_MODULES = ("interfaces.control",)  # other modules whose @core.op changes join OPS (action cards, asks, mail)
"""Every named change: core's own, plus OP_MODULES', imported on the first change or read that needs them
(not at import: a command that never changes state does not pay for loading them)."""
importlib.import_module(f"deck.{m}")
def change(_op: str, **args):
str(args.get("tid") or args.get("key") or ""))
store.archive_handoff(str(args.get("text") or ""), str(args.get("who") or ""),
try:  # every handoff is also kept for good, outside state.json (deck/base/store.py archive_handoff)
if _op == "handoff" or (_op == "note_set" and "handoff" in (args.get("tags") or [])):
args.setdefault("t", store.now())
raise PermissionError(why)
why = people.may_change(store.load_local(), _op)  # a viewer reads only; an owner changes who is on Deck
errlog.note("handoff archive", e)
before = _held() if _op in HOLDS else None
out = store.mutate(_op, args, ops())
try:  # automations (deck/run/triggers.py): only on the machine that made the change, never on a replay
triggers.fire(_op, args, out)
except Exception as e:  # a broken trigger must never undo or block the change
errlog.note("trigger fire", e)
