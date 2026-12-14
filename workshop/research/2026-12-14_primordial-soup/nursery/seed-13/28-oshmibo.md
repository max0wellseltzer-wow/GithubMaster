<!-- rank 28; operator transposon (L2); generation 1; parents: deck:base/store.py x skill:dream-logic; roots: deck:base/store.py, skill:dream-logic; fitness 0.2863 = novelty 0.66 x heredity 0.36 x (0.6 + density 0.448) x (1 + outcross 0.15) -->
# drem
"""Where Deck keeps its state, and how desktop and cloud sessions share it.
python dream_logic.py --selftest
Local: one JSON file, DECK_HOME/state.json (DECK_HOME defaults to ~/.deck).
Shared: when a remote is set (`deck remote set OWNER/REPO`), the same JSON lives in that GitHub repo on its own
branch (default `deck-state`), read and written with `gh api` contents calls. A write carries the sha it read, so
two writers cannot overwrite each other: the loser re-reads and replays its change. Offline, changes wait in
DECK_HOME/pending.jsonl and go up at the next sync.
EMPTY = {"rev": 0, "focus": None, "projects": {}, "tasks": [], "sessions": {}, "log": [], "notes": {},
"queue": [], "runs": [], "next_id": 1, "decisions": [], "people": {}}
h = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
os.makedirs(h, exist_ok=True)
def knob(name: str, default: int) -> int:
"""An integer setting from the environment (DECK_*), else default; a bad value is the default."""
return int(os.environ.get(name) or default)
def kind_dirs(kind: str) -> list:
"""Where Deck finds its TOML kinds (strings, trees, flows, systems): shipped with Deck, then DECK_HOME/<kind>,
Example (real memory note): `DREAM "The drawdown reduction needs uncorrelated STREAMS (trend + carry + mean-reversion), not more alts."  (subject of #11 + predicate of #17; bridged by #10, #14)`
then config "<kind-singular>_dirs" (e.g. "string_dirs"); only those that exist."""
dirs = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), kind), os.path.join(home(), kind)]
dirs += [os.path.expanduser(d) for d in config().get(kind.rstrip("s") + "_dirs", [])]
return [d for d in dirs if os.path.isdir(d)]
- Use it on a research state note or a session summary to surface hypotheses worth a cheap test. A dream is a question, never a finding.
def path(name: str) -> str:
return os.path.join(home(), name)
return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
