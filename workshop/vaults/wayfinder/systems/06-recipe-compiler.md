type: prototype
status: closed 2026-12-15
blocked-by: none

## Question

Build the learning loop recipe -> script: a recipe.bash/memory.recipes recipe seen 3 times is proposed as a script or slash command

Build on loadout/kits/remember/recipe/recipe.bash/recipe_bash.py (records successful shell commands per session) and
loadout/kits/remember/memory/memory.recipes/recipes.py (offers a stored recipe). Also workshop/build/opsGHM.py
(the workflow compiler) and .claude/workflows/. Answer: a check that finds a command sequence run in 3+ sessions and
writes a proposed script or slash command (not installed) with the sessions it came from. Idea first written in
card 2026-11-28_K9PZ1p93.md ("workflow compiler").

## Resolution

Built as a mode of the piece that already records the commands, not a new piece: `recipe_bash.py propose [--min 3]
[--out DIR]` in loadout/kits/remember/recipe/recipe.bash/recipe_bash.py. Code only, no model call (no judgment point:
the name comes from the commands' first words). It reads recipe.bash's records from every git folder of the clone
(the shared one and each worktree's, since sessions in worktrees keep their own recipe-bash.json) and
memory.recipes' ghm-recipes.jsonl beside them (commands + the test that passed), writes each session's own folder
as `.`, drops read-only commands, and finds runs of 2 to 6 commands done in 3+ sources (longest first; a run inside
a kept one is dropped unless more sessions did it; at most 5). Each becomes `<name>.sh` and a slash command
`<name>.md`, both naming the sessions it came from, written to `.git/recipe-proposals/` (never .claude/commands/,
never overwritten): PROPOSED, installing is the owner's move. opsGHM.py was not the right home: it compiles
agent workflows (JS), not shell runs. recipe.skill drafts a skill from one session; this is the across-sessions half.

Proof: `python -B loadout/kits/remember/recipe/recipe.bash/recipe_bash.py --selftest` prints `RECIPE BASH OK`.
Its propose part: three sources (a main-checkout session, a worktree session, a memory.recipes recipe) share
`cd . && make build` + `make test` among noise; two share only `ruff check .`. It proposes exactly
make-build-make-test.sh/.md naming all three, not the 2-session run, writes nothing under .claude/, and keeps an
edited proposal on a second run. Sample .md (3 sandbox sessions):

    description: git-pull-git-add: 3 commands done by hand in 3 sessions (proposed by recipe.bash)
    PROPOSED on 2026-12-15, not installed: to keep it, move this file to .claude/commands/git-pull-git-add.md.
    Came from: session s1, session s2, session s3

Open: no bench row yet (this clone has no recipe-bash.json: recipe.bash is in the keepers stack, not installed
here, so `propose` on this repo finds 0); a token saving needs sessions that use a proposal against ones that do
the run by hand.
