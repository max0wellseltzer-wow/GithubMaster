type: prototype
status: open
blocked-by: none

## Question

Build the learning loop recipe -> script: a recipe.bash/memory.recipes recipe seen 3 times is proposed as a script or slash command

Build on loadout/kits/remember/recipe/recipe.bash/recipe_bash.py (records successful shell commands per session) and
loadout/kits/remember/memory/memory.recipes/recipes.py (offers a stored recipe). Also workshop/build/opsGHM.py
(the workflow compiler) and .claude/workflows/. Answer: a check that finds a command sequence run in 3+ sessions and
writes a proposed script or slash command (not installed) with the sessions it came from. Idea first written in
card 2026-11-28_K9PZ1p93.md ("workflow compiler").
