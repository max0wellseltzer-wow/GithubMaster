**Summary:** This commit adds `union_logs.py`, which fixes a conflict in an append-only bench log by stacking both sides' rows, and adds a `--skip-os` flag to `queue_status.py`.

**What changed and why**
1. New `union_logs.py`: inside a merge that stopped on a conflict, it writes master's copy of the file and then appends the branch's new rows. It skips rows master already holds or removed, and refuses if the branch removed any rows (`.claude/skills/merge-queue/union_logs.py:28-38`). Why: on 2026-11-30, `exams.txt` and `usage.txt` re-conflicted on the waiting PRs after nearly every merge.
2. `queue_status.py --skip-os NAME` drops check runs whose name contains NAME, both from the readiness test and from the "waiting for a runner" note (`queue_status.py:45-50`, `:62-63`, `:188-193`). It is for when Max allows merging before the slow macOS runners finish.
3. The conflict list now stops at the blank line in `git merge-tree` output, so it names only the conflicted files and not git's messages (`queue_status.py:87-88`). SKILL.md documents both changes, plus a rule for "same fix on both sides".

**Risky or half-done**
- **`--skip-os` ignores failures too, not just waiting.** The skipped runs are removed before `checks()` counts anything (`queue_status.py:49-50`). A red macOS run therefore no longer blocks a PR or stops the merge loop (`STOP`, `:97`).
- **Untested with `--skip-os`: a PR whose only checks are skipped.** It gets the "no checks" reason, which is in `STOP` (`:81-82`, `:97-98`). With the current CI this can't happen, because ubuntu and windows jobs also run (`ci.yml:29,62,98`).
- **The name match is case-sensitive.** It works because the job names hold `macos-latest` in lowercase (`ci.yml:24,29`). `--skip-os macOS` would quietly skip nothing.
- **The SKILL.md wording is inaccurate.** It says skipped checks "then first run on master". But `ci.yml` puts `macos-latest` in the matrix for every `pull_request` with no label condition (`ci.yml:6-10,29`). So the checks do run on the PR; they just aren't waited for. The context line in SKILL.md about macOS running only on master "or a PR labelled…" also doesn't match the `ci.yml` I read.
- **Branch protection: NOT CHECKED.** If GitHub requires the macOS checks, the merge call runs with `check=True` (`queue_status.py:164-165`, `:36-38`), so a refusal would probably crash the loop rather than exit 2.
- **`union_logs.py` CLI limits.** The base branch is hard-coded to `origin/master` (`union_logs.py:28,64`), with no option for another base and no check that `origin/master` is what was actually merged. `git show origin/master:<path>` fails if master doesn't have the file (`:32`).
- **Rows can be dropped silently.**
  - A branch row that exactly matches a row already in master is dropped (`:33-34`). That matters if a log can hold identical rows.
  - Rows whose text starts with `--` or `++` are lost, because the filter meant for the `---`/`+++` diff headers also catches them (`:25`).
  - A change to the last line's trailing newline shows up as a removal and triggers a refusal.
- **Selftest rough edges.** It leaves its temp directory behind (`:42`). If it fails, the failure detail and `UNION_LOGS FAILED` print on one line with no newline between (`:54`). Whether `benchGHM.py --selftests` in CI (`ci.yml:49-50`) picks up this selftest: NOT CHECKED.
- **Nothing was run.** The selftest and `queue_status.py` were not executed (I'm read-only).

**Changelog line**
`merge-queue: add union_logs.py to fix append-only bench log conflicts during a merge; queue_status.py gains --skip-os NAME (merge without waiting for, or blocking on, that runner's checks) and lists only the conflicted files.`
