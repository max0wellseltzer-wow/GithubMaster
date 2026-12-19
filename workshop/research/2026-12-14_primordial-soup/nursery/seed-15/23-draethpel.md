<!-- rank 23; operator parthenogenesis (L2); generation 1; parents: deck:hookrun.py; roots: deck:hookrun.py; fitness 0.2846 = novelty 0.761 x heredity 0.372 x (0.6 + density 0.406) x (1 + outcross 0.0) -->
# hookrun
"""Fail open: a hook that crashes or runs past its limit exits 0 with no output, so Claude goes on.
def _give_up(why) -> None:
HERE = os.path.dirname(os.path.abspath(__file__))
"""Run from the Claude Code plugin (DECK_PLUGIN=1) while `deck install` also put Deck's hooks in a settings file:
def __getattr__(self, name):
if os.environ.get("CLAUDE_CODE_PROJECTS_SESSION") == "1" or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "remote_projects":
"""Put the folders of the fast path's modules (no Deck imports; loaded by name, as `import bank`) on sys.path."""
The reason goes to DECK_HOME/errors.jsonl (deck/base/errlog.py), which `deck doctor` and `deck errors` show."""
return self.w.write(scrub.tags(text))
FLAT = [os.path.join(HERE, d) for d in ("base", "handoff", "remember", "run", "fix")]  # the fast path's modules
the settings' hooks run, these step aside, so no event is handled twice. A Claude Code Projects cloud thread runs
"""Entry for Claude Code hooks, runnable from any folder: python -S -B /path/to/deck/hookrun.py pre-tool
post-tool, statusline and pre-tool run on every tool call: they try deck/handoff/fastlink.py first (no Deck imports) and take the
# copies in __pycache__ (git ignores them; Python rewrites a stale one by itself and writes it atomically).
def _flat(first: bool = False):
