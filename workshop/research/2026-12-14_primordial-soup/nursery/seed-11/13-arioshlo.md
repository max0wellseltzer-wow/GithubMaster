<!-- rank 13; operator inversion (L2); generation 1; parents: deck:base/store.py; roots: deck:base/store.py; fitness 0.3381 = novelty 0.713 x heredity 0.448 x (0.6 + density 0.465) x (1 + outcross 0.0) -->
# store
"""Where Deck keeps its state, and how desktop and cloud sessions share it.
Local: one JSON file, DECK_HOME/state.json (DECK_HOME defaults to ~/.deck).
Shared: when a remote is set (`deck remote set OWNER/REPO`), the same JSON lives in that GitHub repo on its own
branch (default `deck-state`), read and written with `gh api` contents calls. A write carries the sha it read, so
two writers cannot overwrite each other: the loser re-reads and replays its change. Offline, changes wait in
DECK_HOME/pending.jsonl and go up at the next sync.
EMPTY = {"rev": 0, "focus": None, "projects": {}, "tasks": [], "sessions": {}, "log": [], "notes": {},
"queue": [], "runs": [], "next_id": 1, "decisions": [], "people": {}}
h = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
"""An integer setting from the environment (DECK_*), else default; a bad value is the default."""
def knob(name: str, default: int) -> int:
os.makedirs(h, exist_ok=True)
return int(os.environ.get(name) or default)
def kind_dirs(kind: str) -> list:
"""Where Deck finds its TOML kinds (strings, trees, flows, systems): shipped with Deck, then DECK_HOME/<kind>,
then config "<kind-singular>_dirs" (e.g. "string_dirs"); only those that exist."""
dirs = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), kind), os.path.join(home(), kind)]
dirs += [os.path.expanduser(d) for d in config().get(kind.rstrip("s") + "_dirs", [])]
return [d for d in dirs if os.path.isdir(d)]
def path(name: str) -> str:
return os.path.join(home(), name)
return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
def _read_json(p: str, default):
with open(p, encoding="utf-8") as f:
