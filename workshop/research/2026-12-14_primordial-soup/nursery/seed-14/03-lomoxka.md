<!-- rank 3; operator inversion (L2); generation 1; parents: deck:sessions/learn.py; roots: deck:sessions/learn.py; fitness 0.3876 = novelty 0.648 x heredity 0.576 x (0.6 + density 0.439) x (1 + outcross 0.0) -->
# learn
"""Routers: each one, given a dial, the task and the ledger rows before it, returns a distribution over the dial's
values. Pure code, stdlib only. A distribution (not a single pick) is what lets the meta-router score every router
on old rows by importance weighting (deck/sessions/meta.py), at zero tokens.
The task score (Max's Q8, temporary): fewer preventable replies always wins; among values whose chance of needing
no reply is within TIE of the best, the lower meter cost wins. Cost counts (1 + pressure): the week's fill makes
every router cheaper together (deck/sessions/meter.py).
Per-dial credit: a WRONG row is charged to a dial by its blame share (deck/sessions/replies.py), so a repeat after a thin
handoff counts against `handoff`, not against `model`. A new task kind borrows evidence from the others until it
has BACKOFF rows of its own (autotrade primordial-soup ecology.py reactor_posteriors).
Sources: GithubMaster model_route (cheapest proven), skill-maestro thompson_pick (Beta(good+1, bad+1)),
lean_p hybrid (cheap first, escalate once), yieldGHM nearest/pick (quality floor 0.10), autotrade ecology
draw_object (novelty), changepoint, minimax-regret decide, factory/risk classify; LinUCB and EXP3 are new.
TIE = 0.05          # chances of no reply within this of the best count as a tie: the cheaper wins
BACKOFF = 20        # rows of its own before a kind stops borrowing
MIN_RUNS = 3        # model_route's proof
FLOOR = 0.10        # yieldGHM's quality floor for nearest-task routing
DRAWS = 64          # Thompson draws to estimate its distribution
WORD = re.compile(r"[a-z0-9]+")
# ---------------- per-row credit ----------------
RISKS = ["trivial", "normal", "architecture"]
KIND_LIST = ["bugfix", "feature", "review", "research", "chore", "quick", "general"]
def credit(r: dict, dial: str) -> float | None:
"""This row's 'no preventable reply' for one dial, 0..1, or None when the row is not graded."""
if ok >= 1 or r.get("thumbs") in ("up", "down"):
