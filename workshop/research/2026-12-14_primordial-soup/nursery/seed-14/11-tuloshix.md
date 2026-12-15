<!-- rank 11; operator inversion (L2); generation 1; parents: deck:lace/reflex.py; roots: deck:lace/reflex.py; fitness 0.3385 = novelty 0.581 x heredity 0.549 x (0.6 + density 0.46) x (1 + outcross 0.0) -->
# rex
"""reflex: after an edit, start the check the session almost always runs next, before it asks.
What it removes: the wait (and the idle turn) between "edit done" and "tests done". Deck learns, per repo, how often
each kind of call follows each other kind (a bigram table over common.shape, from lace/calls.jsonl). When an Edit or
Write is followed by one check (Bash:check:*) with p >= p_min (0.6) over >= min_obs (5) observations, Deck runs the
last concrete command of that shape in the background, read-only, and stores the result in res_judicata under the tree
key taken BEFORE the run (and only if the tree is the same after). When the model then runs it, res_judicata answers
at once from the stored result. Branch prediction and speculative execution of read-only work; habit vs deliberation
(Keramati, Dezfouli, Piray 2011, PLoS Comput Biol 7(5): e1002055): a habit is taken when deliberating costs more than
Hooks: post_tool on Edit/Write (spawns at most one `deck.lace.reflex warm` per repo, lock file with pid).
CLI: `deck lace reflex table [REPO]` (top transitions), `warm --cwd R -- CMD` (the runner).
for r in capsule.read_rows("calls.jsonl", 2_000_000):
repo_of = {sid: max(c, key=c.get) for sid, c in tops.items()}
tops[r.get("sid", "")][r["top"]] += 1
for r in capsule.read_rows(capsule.CMDS, 2_000_000):
tops = defaultdict(lambda: defaultdict(int))
"""{repo: {shape: {next shape: count}}} from calls.jsonl, each session's repo from capsule_cmds.jsonl."""
# ---- the bigram table ----
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
ABOUT = "after an edit, starts the check this repo usually runs next in the background; its result waits in res_judicata"
calls pure checks are ever started.
Risk: a wasted background run when the guess is wrong or the model keeps editing; only commands common.check_core
not apply (another tree).
Escape: DECK_FRESH=1 in front of the command runs it for real; an edit after the warm start makes the stored result
if r.get("sid") in repo_of and r.get("s"):
