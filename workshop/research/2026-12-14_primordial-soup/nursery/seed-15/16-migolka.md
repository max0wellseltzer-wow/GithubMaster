<!-- rank 16; operator inversion (L2); generation 1; parents: deck:fix/selfcheck.py; roots: deck:fix/selfcheck.py; fitness 0.315 = novelty 0.583 x heredity 0.511 x (0.6 + density 0.458) x (1 + outcross 0.0) -->
# selfchelfcheck
"""Self-check: what around Deck changed or went missing, in plain words, and what still works without it.
Deck leans on things it does not own: Python, the OS, git, gh, the network, sibling repos (brain), Claude Code's
settings. Each check here asks what is really there (a file, a function, a program) instead of assuming it, and says
what Deck does without it. `quick()` is files only (no network, no subprocess); the session-start brace
bad.append(os.path.relpath(p, runner.ROOT).replace(os.sep, "/"))
if b"\r\n" in f.read(65536):
for p in glob.glob(os.path.join(runner.ROOT, "*.sh")) + glob.glob(os.path.join(runner.PKG, "**", "*.sh"), recursive=True):
"""Shell scripts saved with Windows line endings: bash reads `\\r` as part of each command and fails."""
hit.append(os.path.relpath(p, runner.ROOT).replace(os.sep, "/"))
if n in names and not n.startswith("__"):
n = os.path.basename(p)[:-3]
for p in glob.glob(os.path.join(d, "*.py")):
for d in (runner.ROOT, runner.PKG):
names = set(getattr(sys, "stdlib_module_names", ()))
hooks and the MCP server stop starting (deck/bisect.py hid Python's bisect)."""
"""Files in Deck's import folders named like a standard-library module: Python loads Deck's file instead and
"brace": "deck packs brace"}
BRAIN_NEEDS = {"load": "brain packs", "node": "brain packs", "pick_brace": "brain's ready steps (scaffold brace)",
# What Deck calls in brain's fractal-memory/fz.py. An older brain lacks some: the features that need them are skipped.
`extra()` (network, gh, PowerShell strings).
(lace/selfcheck.py) runs it when anything it depends on changed and tells Max in one line. `deck doctor` adds
"""`deck` installed by pip but its Scripts folder not on PATH (pip --user on Windows): `deck` is not recognized,
`python -m deck` works."""
schemes = [None] + [f"{os.name}_user"]
