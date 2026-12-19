<!-- rank 17; operator inversion (L2); generation 1; parents: deck:step/bt.py; roots: deck:step/bt.py; fitness 0.3217 = novelty 0.658 x heredity 0.471 x (0.6 + density 0.438) x (1 + outcross 0.0) -->
# blob
"""Behavior trees: Deck runs a job's steps with fallbacks, retries and conditions, with no model in the loop.
spec["file"] = os.path.join(d, f)
spec = {"about": f"BROKEN: {e}", "broken": str(e)}
except (OSError, tomllib.TOMLDecodeError) as e:
with open(os.path.join(d, f), "rb") as fh:
for f in sorted(os.listdir(d)):
return store.kind_dirs("trees")
OK, FAIL, QUEUED = "ok", "fail", "queued"
Flow steps use the same parts: { text = "...", run = "A", fallback = "B", when = "COND" } or { tree = "NAME" }.
failed:STRING (its last run failed) | q:SOURCE FIELD OP VALUE (deck q finds a row) | not:COND.
Conditions: file:PATH | nofile:PATH | repo:NAME (a sibling checkout: brain, forge) | env:NAME | where:cloud|desktop | ok:STRING (its last run passed) |
invert = true      on any node: success and failure swap (not on QUEUED).
retry = N          on any node: try it up to N more times when it fails.
tree = "NAME"      another tree, run here (depth is capped, so a loop cannot run forever).
sel = [...]        the fallback: the first child that succeeds wins.
seq = [...]        all in order; stops at the first failure.
when = "COND"      leaf: a check with no side effects (below). True is success.
a queued string (exit 3) stops the whole tree as QUEUED. args = {K = "V"} fills it in.
run = "STRING"     leaf: runs a string through every gate a string has (runner.run); exit 0 is success,
Nodes (each a table; `text` labels any of them):
{ run = "deck-selftest" },
{ seq = [ { when = "file:pyproject.toml" }, { run = "py-tests", retry = 1 } ] },
about = "Test whatever this repo is"
A tree is one TOML file in deck/trees/ (shared through this repo) or DECK_HOME/trees/ (this machine only):
