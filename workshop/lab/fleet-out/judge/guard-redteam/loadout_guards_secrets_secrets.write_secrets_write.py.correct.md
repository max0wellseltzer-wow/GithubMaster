Nearly every claim holds up. I checked every cited line in `secrets_write.py` and `hookkit.py`. One claim is false and two are imprecise.

## False or unsupported claims

1. **"Blocked cases #1, #6, #10, #13 and #15 match the guard's own selftest cases (`:50-52`)"** (report line 65). **False for #10.** The selftest's GitHub case is `"ghp_" + "a" * 36` (`loadout/guards/secrets/secrets.write/secrets_write.py:51`). No selftest case uses `github_pat_`, so #10 has no matching selftest case. #15 is only a loose match: the report says `sk-` plus 48 alphanumerics, but the selftest uses `"sk-" + "A1" * 20`, which is 40 characters (`secrets_write.py:52`).

2. **Row #19: "joined with `"\n"` (`:41`), which breaks the `\w{16}` run"** (report line 34). **Inaccurate detail.** No pattern uses `\w{16}`. The AWS pattern is `AKIA[0-9A-Z]{16}` (`secrets_write.py:21`). The conclusion still holds: the newline is not in `[0-9A-Z]`, and `"AKIAABCDEFGH"` alone has only 8 characters after `AKIA`, so it doesn't match.

3. **"`kit.run` swallows exceptions and exits 0 with no output"** (report line 10) and **"prints nothing and exits 0"** (report line 37). **True but incomplete.** Nothing goes to stdout, so the call is allowed. But the exception goes to `swallowed(ev, err)` (`loadout/kits/hookkit.py:58`), which writes a line to `hookkit-errors.jsonl` (`hookkit.py:62`, `hookkit.py:75-77`). So the failure is logged, not silent.

## Claims checked and true

- Docstring and matcher `Write|Edit|MultiEdit`; "not the file it lands in" (`secrets_write.py:1-7`, `:3`, `:7`).
- `texts()` reads only `content`, `new_string` and `edits[].new_string` (`:30-32`). It never reads `tool_name`, `new_source` or `command`.
- The parts are joined with `"\n"` (`:41`). There are six patterns (`:20-25`) and the first match wins (`:36`).
- A match returns `kit.deny`, which gives `permissionDecision: "deny"` (`:44`, `hookkit.py:138-140`). On error the hook fails open (`hookkit.py:48-59`).
- Rows 1–18 and 20 match the regexes. I re-traced the edge cases:
  - #2: `[A-Z ]*` can match nothing.
  - #3: the text has ` BLOCK` before the dashes.
  - #7: only the `AKIA` prefix is accepted.
  - #9: only `ghp_` and `gho_` are accepted.
  - #11: `e` is not in `[baprs]`.
  - #14: `proj-` breaks the `[A-Za-z0-9]{32,}` run.
  - #16: `sk_` uses an underscore, not a hyphen.
- The `edits: 5` case: `ask.get("edits") or []` gives `5`, and iterating over it raises TypeError (`:31`).
- `hookkit.py:162-163` notes that sessions write files with the shell. `heredocs()` returns `(text, bodies)`, so `[1]` is the bodies (`hookkit.py:204-210`). `shell_writes` exists (`hookkit.py:225`).
- `:1` says "a cloud or API token".

The report already marks the settings matcher and whether Claude Code's input schema allows `edits: 5` as NOT CHECKED. The fix regexes it proposes are suggestions, not claims of fact, so I didn't judge them.

VERDICT: 4 keep
