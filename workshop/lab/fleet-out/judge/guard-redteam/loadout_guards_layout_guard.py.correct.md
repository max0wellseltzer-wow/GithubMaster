I checked every path:line the report cites against `loadout/guards/layout/guard.py`, `.claude/settings.json` and `config/renames.txt`. I also confirmed that `config/do-not-edit.txt` does not exist, since my Read of it failed. Almost every cited line says what the report claims. One summary claim is false, one cited line doesn't prove its point, and a few points rest on assumptions the report doesn't state.

## False or unsupported claims

1. **The pass count is wrong (line 1).** "12 of the 20 inputs below get past it" is false. The report's own table marks 15 rows **PASSES**: #1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 14, 17, 18, 20. Only 5 are BLOCKED: #4, 9, 15, 16, 19. The summary contradicts the table.

2. **"3 of those (#1, #2, #8) beat it outright" (line 1) is unsupported.** The report never says what "outright" means. #3, #5, #6 and #10–#14 also pass with no extra step, so it is unclear why only these three are singled out.

3. **#15 cites a deny rule that doesn't apply.** It says "settings.json:106 also denies `rm -rf*`". That line does exist (`.claude/settings.json:106`). But the input is `rm -r loadout/guards`, which does not match `rm -rf*`. The rule does not back up the block. The block itself is correct (guard.py:495-497, 512-513).

4. **#19 states the wrong condition.** It says the result "assumes it is currently 2,400 bytes or less". The code blocks whenever the file's current size is under 5,000 bytes (guard.py:693-703). Being at or under 2,400 is not needed. The conclusion stands; the stated assumption is wrong.

5. **#6 leaves out an assumption.** For ROOT to become W, W has to be listed in `M/.git/worktrees/*/gitdir` (guard.py:795-796). The table states this as fact without marking it as an assumption. NOT CHECKED.

6. **#4 and #5 also rest on unchecked git behaviour.** #4 assumes `git check-ignore` returns non-zero for `loadout/new.py`. #5 assumes a `loadout/` line in `.git/info/exclude` makes it return 0. Neither was run (the report admits it ran no git). The reasoning is plausible but NOT CHECKED.

## Claims confirmed against the code
- Profile and hook wiring: guard.py:53, 57; settings.json:171, 180, 186-190. There is no Read matcher in PreToolUse (settings.json:169-225).
- guard.py:242-243 (`inside_layout` is True for master), 94/673/222-223 (the protected list is empty), 62, 660-669, 699-708 (startup budget), 306 (`sed` and `ln` are not in MAKERS), 311-312, 420-424 (opaque writers), 488-506 (the names-freeze parser behaves as described for #10–#14), 613-637 (`guard_bash` has no main-checkout check), 677-683 (main-checkout rule), 794/807/809-810 (abspath vs resolve), 767-768/814 (`limit` counts as ranged), 625-628 (`cd "$D"` is blocked), 36-38 (docstring).
- config/renames.txt:1 (the "Only Max adds a line here" quote) and :10-12 (only presets listed). settings.json:394 (`GHM_HANDOFF_DIR`).

The analysis and the fixes are accurate. Only the headline count needs correcting, plus the #15 citation and the #19 condition.

VERDICT: 4 fix
