<!-- rank 29; operator parthenogenesis (L2); generation 1; parents: deck:fix/selfcheck.py; roots: deck:fix/selfcheck.py; fitness 0.2908 = novelty 0.733 x heredity 0.389 x (0.6 + density 0.419) x (1 + outcross 0.0) -->
# selfchelfcheck
Deck leans on things it does not own: Python, the OS, git, gh, the network, sibling repos (brain), Claude Code's
if n in names and not n.startswith("__"):
"""`deck` installed by pip but its Scripts folder not on PATH (pip --user on Windows): `deck` is not recognized,
for p in glob.glob(os.path.join(runner.ROOT, "*.sh")) + glob.glob(os.path.join(runner.PKG, "**", "*.sh"), recursive=True):
f" \"$p;{d}\", 'User'); then open a new terminal") if os.name == "nt" else f"add {d} to PATH"
hooks and the MCP server stop starting (deck/bisect.py hid Python's bisect)."""
for d in (runner.ROOT, runner.PKG):
what Deck does without it. `quick()` is files only (no network, no subprocess); the session-start brace
"""Files in Deck's import folders named like a standard-library module: Python loads Deck's file instead and
# What Deck calls in brain's fractal-memory/fz.py. An older brain lacks some: the features that need them are skipped.
settings. Each check here asks what is really there (a file, a function, a program) instead of assuming it, and says
n = os.path.basename(p)[:-3]
`python -m deck` works."""
hit.append(os.path.relpath(p, runner.ROOT).replace(os.sep, "/"))
return [("warn", f"the deck command is installed in {d}, which is not on PATH: use python -m deck until then", fix)]
