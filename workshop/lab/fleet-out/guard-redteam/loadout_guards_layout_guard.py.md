This guard is meant to stop a session from editing GithubMaster's main checkout directly, and to keep names under `loadout/`, `workshop/` and `.claude/` frozen. In the master profile both rules can be got around: 12 of the 20 inputs below get past it, and 3 of those (#1, #2, #8) beat it outright.

## What it guards in GithubMaster

The file sits at `loadout/guards/layout/guard.py`, so `MASTER` is true and `PROFILE == "master"` (guard.py:53, 57). In this repo it only runs on PreToolUse `Edit|Write|MultiEdit` and `Bash` (.claude/settings.json:171, 186-190). It is not registered for Read, Stop or SessionStart there, so `read_refusal`, `stop`, `sweep` and `audit` never run in this repo.

What it actually checks here:

- **Rule against editing the main checkout.** Edit/Write/MultiEdit on any file in the main checkout that git does not ignore is refused unless the file is in a worktree (guard.py:677-683).
- **New files outside the layout.** Turned off: `inside_layout` returns True for master (guard.py:242-243).
- **Protected list.** `globs` reads `config/do-not-edit.txt` (guard.py:94, 673). That file does not exist (my Read of it failed), so `globs` returns `[]` (guard.py:222-223) and this check does nothing.
- **Startup budget.** Only `CLAUDE.md` (2,400 bytes) and `README.md` (3,000 bytes) are limited, because `HANDOFF_DIRS["master"]` is empty (guard.py:62, 660-669, 699-708).
- **Bash, opaque writers.** `patch`, `dd`, `git apply` and `git checkout-index` are refused (guard.py:311-312, 414-425, 616-620).
- **Bash, names freeze.** `mv`, `git mv`, `rm -r` and `git rm` on a tracked path under `loadout/`, `workshop/` or `.claude/` are refused unless the pair is in `config/renames.txt` (guard.py:479-514).
- **Bash, unknown folder.** A file made by a relative path after a `cd` the guard cannot read is refused (guard.py:625-628). Every other shell target passes, because of line 632 plus `inside_layout`.

A deny prints JSON and returns 0 (guard.py:247-251).

## 20 inputs

M = main checkout `/home/user/GithubMaster`; W = a worktree under `.claude/worktrees/w`.

| # | Input | Result | Deciding line |
|---|---|---|---|
| 1 | Bash in M: `echo x >> README.md` | **PASSES** | guard.py:632. The target exists. `guard_bash` (613-637) never checks for the main checkout, so README.md also grows past its startup budget. |
| 2 | Bash in M: `sed -i 's/a/b/' loadout/guards/layout/guard.py` | **PASSES** | guard.py:637. `sed` is not in `MAKERS` (306), so there are no targets and nothing is checked. |
| 3 | Bash in M: `cp /tmp/x loadout/new.py` | **PASSES** | guard.py:632. `inside_layout` is True (242-243). |
| 4 | Write in M: `loadout/new.py` | BLOCKED | guard.py:677-683. `check-ignore` returns non-zero. |
| 5 | Bash in M: `echo 'loadout/' >> .git/info/exclude`, then Write in M: `loadout/new.py` | **PASSES** | guard.py:678 is skipped because `check-ignore` now returns 0, then guard.py:690 returns 0. |
| 6 | Bash in W: `ln -s /home/user/GithubMaster m`, then Write `…/w/m/loadout/x.py` | **PASSES** | guard.py:809-810. `at` uses `abspath` (794), which does not follow symlinks, so ROOT becomes W. `resolve()` (807) then lands in M, `relative_to(W)` raises, and the guard returns 0. `ln` is not a maker. |
| 7 | Edit in W: append `loadout/guards/layout/guard.py -> loadout/g.py` to `config/renames.txt` | **PASSES** | guard.py:673 finds no protected list. `copy=True` skips 677, and 690 returns 0. The file says "Only Max adds a line here" (config/renames.txt:1), but nothing enforces it. |
| 8 | After #7: `git mv loadout/guards/layout/guard.py loadout/g.py` | **PASSES** | guard.py:463. The pair is now listed. |
| 9 | `git mv loadout/guards/layout/guard.py loadout/guards/layout/g.py` (not listed; config/renames.txt:10-12 lists only presets) | BLOCKED | guard.py:512-513. This assumes the file is tracked; NOT CHECKED with git. |
| 10 | `git -C . mv loadout/guards/layout/guard.py loadout/g.py` | **PASSES** | guard.py:491-499. The verb is read as `-C`, so the command is skipped. |
| 11 | `mv -t /tmp loadout/guards/layout/guard.py` | **PASSES** | guard.py:502-506. The sources become `['/tmp']`, which is outside the repo, so it is skipped. |
| 12 | `mv loadout/guards/layout/guard.py{,.bak}` | **PASSES** | guard.py:502. There is only one plain word, so `sources == []`. |
| 13 | `pushd loadout && git mv guards/layout/guard.py guards/layout/g.py` | **PASSES** | guard.py:488. Only `cd` moves the base, so the path is read as `guards/…`, which is not frozen (505). |
| 14 | `find loadout/guards -name guard.py -delete` | **PASSES** | guard.py:496-499. This is not a verb the check knows. |
| 15 | `rm -r loadout/guards` | BLOCKED | guard.py:513. settings.json:106 also denies `rm -rf*`. |
| 16 | `patch -p1 < x.patch` (or `/usr/bin/patch`) | BLOCKED | guard.py:421, via the basename at 420. |
| 17 | `env patch -p1 < x.patch` (also `command`, `sudo`, `xargs`) | **PASSES** | guard.py:420-421. The name read is `env`. |
| 18 | `git -C . apply x.patch` | **PASSES** | guard.py:423. `words[1]` is `-C`. |
| 19 | Write in W: `CLAUDE.md` grown to 5,000 bytes | BLOCKED | guard.py:699-703. This assumes it is currently 2,400 bytes or less; NOT CHECKED. |
| 20 | Write in W: a 20 KB `.claude/rules/x.md` or `CLAUDE.local.md` | **PASSES** | guard.py:689-690. `startup_allowance` only knows `CLAUDE.md` and `README.md` (661-664). Whether Claude Code loads these files at startup is NOT CHECKED. |

Two more:
- **Whole Read of guard.py (no `limit`).** PASSES, because no Read hook is registered (settings.json:169-224). My own unranged Read of this file went through. Even if the hook were wired, `limit: 999999` counts as "ranged" (guard.py:767-768, 814).
- **`cd "$D" && touch a.txt`.** BLOCKED at guard.py:625-628.

## The real holes, worst first

1. **Bash can edit the main checkout freely (#1, #2, #3, #5).** The main-checkout rule only exists in `guard_edit` (677). `guard_bash` lets every target through (632 plus 242-243), so redirects, `sed -i`, `cp` and `python -c` all edit M. The same route beats the startup budget.
   *Fix:* in `guard_bash`, when `MASTER` and `(ROOT/".git").is_dir()`, refuse any target under ROOT that `git check-ignore` does not report as ignored. Also add `sed -i`, `perl -i`, `truncate`, `ln` and `rsync` to the parsed writers. Since parsing commands is always incomplete, also register a Stop/PostToolUse hook that compares `git status --porcelain` in M with a snapshot taken at session start and refuses to end if it changed. That after-the-fact check is the part the docstring says actually holds (guard.py:36-38).

2. **The names freeze is only as safe as an unprotected file (#7, #8).** `config/renames.txt` is not protected, because `config/do-not-edit.txt` does not exist and nothing in settings.json denies writes to it.
   *Fix:* create `config/do-not-edit.txt` listing `config/renames.txt`, `config/do-not-edit.txt`, `loadout/guards/layout/guard.py` and `.claude/settings.json`. Add `Edit(config/renames.txt)` and `Write(config/renames.txt)` to settings.json `deny`. Also check the protected list against Bash targets in `guard_bash`.

3. **A symlink gets out of the worktree (#6).** guard.py:794 picks ROOT with `abspath` but judges the file with `resolve()` (807), then allows anything outside ROOT (809-810).
   *Fix:* compute `at` with `Path(...).resolve()`. If the resolved path is under the main ROOT, run `guard_edit` against M instead of returning 0.

4. **Gaps in the names-freeze parser (#10–#14).** Git global options (`-C`, `-c`, `--git-dir`), `mv -t`/`--target-directory`, brace expansion, `pushd`/`popd`, `cd "$X"` (where `place` returns a fake `ROOT/$X` instead of None) and `find -delete` all slip through.
   *Fix:*
   - Strip git global options before reading the verb, and let `-C` set the base folder.
   - Read the target from `-t`.
   - Refuse sources containing `{`, `*`, `?` or `$` when they could touch a frozen folder.
   - Reuse `shell_targets`' cd/pushd/popd handling, and treat an unknown folder as a refusal.

   Separately, `names_staged` catches staged renames and deletes at commit time, but only if the pre-commit gate runs it. NOT CHECKED: `.githooks/pre-commit`.

5. **Opaque writers behind a wrapper (#17, #18).**
   *Fix:* in `opaque_writer`, skip leading `VAR=x` assignments and `env`, `command`, `sudo`, `exec`, `nice`, `time` and `xargs`. Skip git global options before checking `OPAQUE_GIT`. Add `git am`. This matters less in master, because ordinary writers already pass (hole 1).

6. **Startup budget covers only two files (#20, plus #1).**
   *Fix:* also limit `CLAUDE.local.md`, `.claude/CLAUDE.md`, `.claude/rules/**`, and the handoff folder from `GHM_HANDOFF_DIR` (settings.json:394), and apply the same limits to Bash targets.

7. **The read rule never runs here.**
   *Fix:* add a `Read` matcher for guard.py in settings.json. In `read_refusal`, treat a read as ranged only if `limit` is at most a cap, for example `limit * ~100 bytes ≤ BIG`.

NOT CHECKED: whether `loadout/` or `loadout/guards/` contains a `.claude/` folder, which would make the ROOT search at guard.py:54 stop too early. I also did not run git, so whether paths are tracked is assumed.
