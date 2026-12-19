I checked every cited path:line, and each one says what the answer claims. I found no false claims. There is one overstated sentence and one weak citation.

## Checked and true
- `workshop/maps/PIECES.md:12`: the row reads exactly as quoted. `:3` says the file is generated and never edited by hand.
- `install.py:1`: the description matches the docstring word for word. `claims_answers.py:1` says the same thing in a different form.
- `loadout/stacks/orbit.txt:11` lists `checks/claims/claims.answers`. `README.md:67` covers it in the orbit row as "a question left unanswered sent back".
- `README.md:56` mentions "the fractal cards".
- `install.py:13`, `:15`, `:18`, `:19` and `:22-24` hold `HERE`, the `settings_merge` import, `install(repo: Path) -> None`, the `kit(...)` call with `{"Stop": ""}`, and the `__main__` block that prints `claims.answers installed`. All match.
- `install.py:5-6` covers the mid-turn questions. `:6` says "no tokens unless it blocks, and then once". `:7` says "Safe to run again". All match.
- `settings_merge.py:237` is the `.claude/hooks` destination. `:240` uses `copyfile`, which overwrites. `:247-248` copies the script and then hookkit. `:249` builds the `python -S -B ...` command. `:250-252` leaves out the matcher when it is `""`. `:233-236` refuses to run if the repo is not a folder. All match.
- `settings_merge.py:148-157`: a group with the same script replaces the old one rather than being added again. All match.
- `claims_answers.py:7-8` and `:35-36` show that `queued_command` is handled. Both match.

## Unsupported or overstated
1. **Line 1, "none of its claims is wrong or out of date".** This is stronger than what the answer checked. Its own table marks the "not benched yet" claim and the "only orbit" claim as NOT CHECKED (lines 18-19).
2. **Line 32 cites `claims_answers.py:11-12` for "and then once".** Those lines only say the hook stays silent when `stop_hook_active` is set, so it never blocks twice in a row. They say nothing about tokens. The answer does mark this NOT CHECKED, so it hedged the claim properly.
3. **Line 28, "copied files are overwritten" and "replaces the old one".** Both are true, but `settings_merge.py:149-150` adds an exception that is left out: a group that already runs where it lives is kept and not replaced. This is a small gap, not a false statement.

I did not check the paths it lists as missing on line 3. I also did not check whether `kits/hookkit.py` exists.

VERDICT: 4 keep
