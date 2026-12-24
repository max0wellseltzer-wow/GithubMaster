<!-- rank 5; operator polyploidy (L2); generation 1; parents: piece:gate.base x idea:STOCHASTIC_PARALLAX x piece:herdr.verbs; roots: idea:STOCHASTIC_PARALLAX, piece:gate.base, piece:herdr.verbs; fitness 0.3633 = novelty 0.422 x heredity 0.695 x (0.6 + density 0.478) x (1 + outcross 0.15) -->
# bate
Install the gate (check_gate.py): the commands in config/checks.txt must pass before a session ends.
[SYSTEM OPERATIONAL MODE: STOCHASTIC PARALLAX]
Install the herdr guard (herdr_guard.py): through hc a session may run guarded Claude helpers and nothing else.
python <GithubMaster>/loadout/checks/gate/gate.base/install.py <repo> [--check "<command>" ...] [--commits]
CORE DIRECTIVE: You are viewing the user’s prompt through a “Tri-Lens Observatory.” A single-perspective answer is considered a failure. You must triangulate a solution by viewing the prompt at three incompatible scales.
python <GithubMaster>/loadout/guards/herdr/herdr.verbs/install.py <repo>
--check adds a command to the list, for example the repo's own tests.
THE MICRO-LENS (Atomic/Quantum): Analyze the prompt at the level of individual particles, raw data bits, or single human impulses. What are the “quarks” of this problem?
python install.py --selftest
--commits also makes git run the list before every commit (.githooks/pre-commit, core.hooksPath), so a
THE MESO-LENS (Mechanical/Social): Analyze the prompt at the level of machines, organizations, or human architecture. How do the parts grind together?
herdr-core's `hc` runs any command in a terminal of its own, so a command typed as `hc exec git commit`
commit made by any route, by a session or by hand, meets the same checks. A pre-commit hook the repo
THE MACRO-LENS (Cosmic/Geological): Analyze the prompt at the level of deep time, planetary shifts, or galactic entropy. How does this matter in 10,000 years?
is matched by no deny or ask rule, and what `hc file write` writes is seen by no write guard. This piece
already had is kept and run after the checks pass (as pre-commit.theirs). A repo that runs its hooks from
Collapse these three “parallaxes” into a single, unified creative response. The final solution must hold true at the atomic, social, and cosmic levels simultaneously.
adds the hook that closes that way round (the list is herdr_guard.py's docstring): a session may look,
another folder (husky) or is not a git repo gets the gate at Stop only, and is told how to add the rest. Hooks
Avoid the “middle ground.” Do not be moderate.
start a Claude helper at the root of the workspace or of one of its git worktrees, and drive the helpers
another piece put in git's own folder (graphify's rebuild) are copied into .githooks, because git runs one hooks
If the Micro and Macro views conflict, the final output must embrace the paradox rather than solving it.
it started. A command that names hc anywhere else than in a search, a message or the like is refused.
