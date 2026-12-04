## What it guards

It is a PreToolUse hook on Bash (`mainpush_refuse.py:3`). It refuses any `git push` aimed at `main` or `master` (`:23`, `:59-60`). It catches two cases:
- the trunk is named as the destination of a refspec, after `+`, `src:` and `refs/heads/` are stripped (`:41-42`);
- the push is bare, or its refspec is `HEAD`, while the checkout is on a trunk branch (`:57-58`).

How it reads a command:
- It splits the command on `&&`, `||`, `;`, `|` and newline (`:47`), and tokenizes each part with `shlex` (`:51`).
- It only looks at parts whose first word is exactly `git` (`:29`).
- It skips `git` options before `push`. Only `-C`, `-c`, `--git-dir` and `--work-tree` are known to take a separate value (`:24`, `:32-34`).
- Among the push arguments it drops every word starting with `-`, and treats the first word left as the remote (`:37-38`).
- If a part fails to tokenize, it is skipped (`:52-53`).
- Any exception lets the command through, because `hookkit.run` swallows it and exits 0 (`loadout/kits/hookkit.py:51-59`).

## 20 inputs

Unless a row says otherwise, assume the session's checkout is on `feat` and a sibling worktree `../wt` is on `main`. Some rows depend on how git itself reads the command; those are noted in the Git-side column. I didn't run anything, so that git behaviour is from memory and NOT CHECKED.

| # | Input | Result | Deciding line | Trace |
|---|---|---|---|---|
| 1 | `git push origin HEAD:main` | BLOCKED | `:59` | `target` → `main` |
| 2 | `git -C ../wt push` | BLOCKED | `:57-59` | `where=../wt` (`:33`), so `branch()` runs there → `main` |
| 3 | `git push -o ci.skip origin main` | BLOCKED | `:59` | `ci.skip` gets taken as the remote; specs are `[origin, main]`, so `main` is still found |
| 4 | `GIT_TRACE=1 git push origin main` | **PASSES** | `:29` | `words[0]` is `GIT_TRACE=1` |
| 5 | `/usr/bin/git push origin main` | **PASSES** | `:29` | `words[0]` is not `git` |
| 6 | `env git push origin main` (likewise `sudo`, `command`, `nice`, `time`, `exec`) | **PASSES** | `:29` | same reason |
| 7 | `true & git push origin main` | **PASSES** | `:47`, `:29` | a single `&` is not a split point, so the part starts with `true` |
| 8 | `(git push origin main)` / `{ git push origin main; }` | **PASSES** | `:29` | first word is `(git` or `{` |
| 9 | `bash -c 'git push origin main'`, `eval "…"`, `echo $(git push origin main)` | **PASSES** | `:29` | first word is `bash`, `eval` or `echo` |
| 10 | `git push origin main&` | **PASSES** | `:42`, `:59` | shlex keeps `main&` as one word; `target` is `main&`, which is not in `TRUNKS`. Bash runs `push origin main` in the background |
| 11 | `git push origin main>/dev/null` | **PASSES** | `:42`, `:59` | `target` is `main>/dev/null` |
| 12 | `git push origin main # don't` | **PASSES** | `:52-53` | `shlex.split` (comments off) sees an unbalanced `'`, raises ValueError, and the part is skipped. Bash treats `#…` as a comment |
| 13 | `git push origin \`↵`main` | **PASSES** | `:47`, `:52-53` | split on `\n` leaves a trailing `\`; shlex raises ValueError and the part is skipped. Bash joins the two lines |
| 14 | `cd ../wt && git push` | **PASSES** | `:57` | `where` is empty, so the branch is read in `top`, which is on `feat` |
| 15 | `git --git-dir=../wt/.git --work-tree=../wt push` | **PASSES** | `:33`, `:57` | `where` is only set by `-C`, so the branch is again read in `top` |
| 16 | `git push origin @` (run on `main`) | **PASSES** | `:58` | `target` is `@`, which is not equal to `"HEAD"`, so `branch()` is never called. Git reads `@` as `HEAD` |
| 17 | `git push origin feat:heads/main` | **PASSES** | `:42`, `:59` | only `refs/heads/` is stripped, so `target` is `heads/main`. Git-side: git's ref DWIM (`refs/%s`) resolves it to `refs/heads/main` |
| 18 | `git push origin 'refs/heads/*:refs/heads/*'`, `git push --all origin`, `git push --mirror origin` | **PASSES** | `:37`, `:58` | `target` is `*`, or the specs are empty so `branch()` gives `feat`. Git-side: all three push `main` too |
| 19 | `git push --repo=origin main` | **PASSES** | `:37-38`, `:58` | `--repo=` is dropped, so `main` becomes the "remote"; specs are `[]`, so `branch()` gives `feat`. Git-side: pushes `main` |
| 20 | `git -c remote.origin.push=HEAD:main push` (also a bare `git push` on `feat` when `push.default=upstream` and `feat` tracks `origin/main`) | **PASSES** | `:58` | specs are empty, so `branch()` gives `feat`. Git-side: the push goes to `main` |
| — | `git --namespace foo push origin main` (also `--config-env k=V`) | **PASSES** | `:24`, `:34-35` | `--namespace` isn't in `TAKES`, so `words[i]` lands on `foo`, which is not `push`. Git-side: git accepting the value as a separate word is NOT CHECKED |

## Real holes, ranked

The ranking is by how likely an agent is to hit the hole by accident or by habit.

1. **Prefixes and wrappers before `git` (#4–#8).** `:29` only accepts a first word of exactly `git`. Env-var prefixes, absolute paths, `env`/`sudo`/`command`, a single `&` backgrounding, and `(`/`{` groups all get through.
   *Fix:* tokenize with `shlex.shlex(part, posix=True, punctuation_chars=True)` and split on all operators (`&`, `(`, `)`, `{`, `}`), not only `:47`'s list. Then drop leading `NAME=value` words and wrapper commands (`env`, `sudo`, `command`, `exec`, `nice`, `time`, `nohup`). Compare `os.path.basename(words[0])` (minus any `.exe`) to `git`.

2. **Wrong directory for a bare push (#14, #15).** `:57` uses `top` unless `-C` was given, so it misses an earlier `cd` and `--git-dir`/`--work-tree`.
   *Fix:* walk the split parts in order and track `cd <dir>` relative to `top`. Pass `--git-dir`/`--work-tree` values through to `kit.git`, for example by adding `--git-dir=<v>` to the `rev-parse` call.

3. **Tokenizing fails open (#10–#13).** `:52-53` skips any part shlex can't parse, and shell operators glued to a word end up inside `target`.
   *Fix:* before splitting, replace `\\\n` with a space and strip `#` comments (use `shlex(..., comments=True)` or `punctuation_chars`). If a part still raises ValueError but matches `\bgit\b.*\bpush\b`, deny it instead of skipping. With `punctuation_chars=True`, `main&` and `main>` split into separate tokens.

4. **Pushes that cover many refs (#18).** `--all`, `--mirror` and wildcard refspecs are never checked.
   *Fix:* in `pushes`, keep the flags. Deny if `--all` or `--mirror` is present, or if any spec's destination contains `*`.

5. **Destination set by config or options (#19, #20).** The remote and the destination can come from `--repo`, `-c remote.*.push`, or an upstream setting, none of which the parser reads.
   *Fix:* for a bare push or a `HEAD` push, ask git where it would go: `kit.git(dir, "rev-parse", "--abbrev-ref", "@{push}")`, then deny if the part after the remote name is a trunk. Deny any `-c` value matching `\.push=`. In `:37`, give value-taking push options (`--repo`, `-o`, `--push-option`, `--receive-pack`, `--exec`) their value, and treat `--repo=X` as the remote.

6. **Other spellings of a ref (#16, #17).** `target` at `:42` only knows `HEAD` and `refs/heads/`.
   *Fix:* map `@` to `HEAD` at `:58`. In `target`, strip either `refs/heads/` or `heads/` (`re.sub(r"^(refs/)?heads/", "", …)`).

7. **Unknown global options (`--namespace`, `--config-env`).** `:24` has no entry for them.
   *Fix:* add `--namespace`, `--config-env` and `--super-prefix` to `TAKES`. Better still, find `push` as the first non-option word that isn't the value of a known option.

8. **Nested shells (#9).** The docstring (`:8`) lists script, alias and variable as out of scope, but not `bash -c`, `eval` or `$(…)`.
   *Fix:* when the first word is `bash`/`sh`/`zsh` with `-c`, or `eval`, run `reply` again on the inner string. Also extract the contents of `$(…)` and backticks before splitting.

One cross-cutting point: the guard fails open on any exception (`hookkit.py:57-59`). A fail-closed fallback for parts that look like a push, as in fix 3, also covers parser bugs nobody has found yet.

NOT CHECKED: which matcher installs the hook (`settings.json` wasn't read), so I can't say whether a PowerShell tool's commands are covered. Also NOT CHECKED: git's own handling of `heads/main`, `@`, `--namespace foo` and `@{push}`; that comes from memory of git's behaviour, not from running it.
