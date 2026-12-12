---
date: 2026-11-30 03:36 UTC
session: https://claude.ai/code/session_012R3CncgarNeuT7iEnvLKeP (cloud)
for: a Claude Code session running ON MAX'S PC, in C:\GithubMaster (Windows, PowerShell)
github head: master 8cee9dd0 "Merge pull request #103"
---

# Handoff: Max's PC copy of GithubMaster is out of sync with GitHub

Goal: make `C:\GithubMaster` match GitHub's `master` again **without losing any of Max's own work**, then
re-run the Windows selftests. Go slowly. Ask Max before every step that deletes, resets or overwrites.

## What is true (seen in Max's PowerShell output, 2026-11-30)

- `git log -1 --oneline` on the PC: `735f0054 (HEAD -> master, claude/migrate-autotrade-brain-d8d6f6,
  claude/handoff-note-resume-7146eb) Merge branch 'master' of https://github.com/max0wellseltzer-wow/GithubMaster`.
  Those two branch names are not on GitHub (checked with `git ls-remote`). 735f0054 could not be checked from the
  cloud (shallow clone): it may be a merge made only on the PC.
- The files on disk are mostly the **new** layout (`loadout/kits/find/`, `kits/limit/`, `kits/remember/`,
  `presets/use/`, `presets/experiments/`, `cloud-environment/`, `.claude/skills/`…), shown as `??` (untracked).
  The **old** layout paths that git still tracks (`loadout/kits/budget/`, `kits/cache/`, `presets/*.json` at the
  top…) show as `D` (deleted). About 100 tracked files show as `M`. So git's idea of the folder is old and the
  disk is newer. How it got this way is not known.
- Nothing is staged and nothing was committed today. Max ran `git add .` and `git commit` here by mistake (they
  were meant for a different repo, collate); the commit was stopped with Ctrl+C before it was made, and
  `git reset` un-staged everything. No file on disk was changed by that.
- Max's real uncommitted work lives in this folder: at least `.claude/preset.md`, `.claude/preset.txt`, maybe
  `config/checks.txt`, and the untracked `scratch/`. There may be more. Treat every difference as maybe his.
- Max ran every loadout selftest on Windows (one PowerShell loop). All passed except 4 (`exit 1`):
  `guards\mainpush\mainpush.refuse\mainpush_refuse.py`, `kits\compact\compact.base+packet\packet.py` (an
  old-layout folder that is not on GitHub), `kits\limit\budget\budget.fresh\install.py`,
  `kits\shrink\trace\trace.frames\trace_frames.py`. All pass on Linux. They may be caused by the mixed folder,
  not by Windows. Not checked.
- The pre-commit gate (`.githooks/pre-commit`, runs `config/checks.txt`) takes minutes on Windows because it
  runs `benchGHM.py --selftests`. It looks frozen; it is not.

## Do not

- No `git reset --hard`, `git checkout .`, `git restore .`, `git clean -f`, `git pull`, `git stash` until the
  backup in step 1 exists and Max has said yes to that step.
- No `git push` to `master`.
- Do not edit `config/checks.txt` (Max's file).

## Steps (one at a time; show Max each output)

1. **Full backup, .git included.** From `C:\`:
   `robocopy C:\GithubMaster C:\GithubMaster-backup-2026-11-30 /E /COPY:DAT /R:1 /W:1 /NFL /NDL`
   robocopy exit codes 0–7 mean success. Check the backup folder has `.git` and about the same size.
2. **Keep the PC's own commits findable.** `git branch pc-before-sync-2026-11-30` (a bookmark on 735f0054;
   touches no file). Then `git fetch origin` and `git log --oneline origin/master..pc-before-sync-2026-11-30`
   to list commits that exist only on the PC. Show Max. If any hold real work, push that branch as a backup:
   `git push origin pc-before-sync-2026-11-30` (a new branch, not master), only with Max's yes.
3. **Point git at GitHub's master without touching any file:** `git reset --mixed origin/master`. This moves
   HEAD and the index only; the disk stays as it is. Now `git status --short` lists only the real differences
   between the disk and GitHub. It should be far shorter than before.
4. **Sort what is left.** For each `M` / `D` / `??` line, decide with Max: his work (keep), an old-layout
   leftover (e.g. `loadout/kits/compact/compact.base+packet/`), or a stale copy of a file GitHub has newer.
   `git diff origin/master -- <file>` shows one file's difference. Keep `.claude/preset.md` and `preset.txt`.
   Restore a stale file only one at a time, with `git restore <file>`, after Max says so.
5. **Leftovers:** `git clean -n -d` lists untracked files (dry run, deletes nothing). Show Max. Delete only what
   he names; the backup from step 1 still holds it.
6. **Hooks on:** `git config --get core.hooksPath` must print `.githooks`; if empty,
   `git config core.hooksPath .githooks`.
7. **Re-test on Windows.** Run once, typed on one line (it broke before when pasted four times):
   `Get-ChildItem loadout -Recurse -Filter *.py | Where-Object { Select-String -Path $_.FullName -Pattern 'def selftest\(' -Quiet } | ForEach-Object { Write-Host $_.FullName; python -B $_.FullName --selftest *> $null; Write-Host "  exit $LASTEXITCODE" }`
   then `python -B workshop/bench/benchGHM.py --selftests` (last line: `SELFTESTS OK (N)` or `SELFTESTS FAILED…`)
   and `python -B workshop/bench/checkupGHM.py`. For each `exit 1` still there, run it without `*> $null` to
   see why. Those are real Windows bugs: fix in a worktree (`git worktree add .claude/worktrees/<name> -b <name>`),
   not in the main folder.
8. **Done when:** `git status --short` shows only Max's own work, selftests pass on Windows (or each failure is
   named with its cause), and the backup folder is kept until Max says to delete it.

## Other open items (not this task; for whoever is next)

- [max0wellseltzer-wow/GithubMaster#105](https://github.com/max0wellseltzer-wow/GithubMaster/pull/105) (draft):
  hidden tests name the failed check; new check piece `loadout/checks/logs/logs.append` (from assay's
  "never lost a line" law). After it merges, Max may add this line to `config/checks.txt`:
  `python -S -B loadout/checks/logs/logs.append/append_check.py workshop/bench/usage.txt workshop/bench/exams.txt cloud-environment/CHANGELOG.md workshop/bench/changes.txt`
- [max0wellseltzer-wow/assay#1](https://github.com/max0wellseltzer-wow/assay/pull/1) (draft): assay's tests on
  Windows, macOS, Linux × Python 3.11–3.14. First run off Windows. Next idea, only once that is green: assay as a
  GithubMaster piece (`watch.laws`).
- collate: on Max's PC only, not on GitHub. Upload it from its own folder (the prompt must end in `collate>`):
  create the empty private repo `collate` on github.com, then `git init`, `git add .`, `git commit -m "first upload"`,
  `git branch -M main`, `git remote add origin https://github.com/max0wellseltzer-wow/collate.git`,
  `git push -u origin main`.
- Bench: running wide-resume from the main checkout (not a worktree): run 1 RIGHT, runs 2–3 not finished when
  this was written. A flag to replay only session 2 of a resume exam is not started.
