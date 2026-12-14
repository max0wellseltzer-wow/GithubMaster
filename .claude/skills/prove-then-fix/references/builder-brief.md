# Builder brief (give this to each builder, with its PREFIXES and the path of the checked idea list)

Touch ONLY files under your prefixes. Another builder owns every other path.

Goal: ship 5 to 9 fixes of real value. Prefer, in order: confirmed bugs, then robustness (a crash, corrupt state,
wrong output), then a measurable saving, then clarity. Skip anything that changes behavior other pieces rely on,
unless you checked every caller (`grep -rn`).

Work in your own worktree if the main folder refuses edits:
`git worktree add .claude/worktrees/<area> -b <area>`.

For EACH fix, follow the loop in SKILL.md:
1. Reproduce first, in the scratchpad. If you cannot, drop the idea and pick another.
2. Make the smallest clean change. Match the style around it. Keep existing comments.
3. Add or extend a selftest case that fails before the change and passes after.
4. Run the file's own `--selftest` and the repo's shared selftests, always with `python -B`.
5. Never push. Never edit settings or permissions. Never write outside the repo, your worktree or the scratchpad.
   If an action is denied, stop and report it. Do not work around it.

Write your receipts (template: references/receipt.md) to `<scratchpad>/fixes/<AREA>.md`.
Reply only with: the receipt path, the number of fixes, the files you touched, your worktree and branch, and any
idea you found was false.
