---
name: skills-land
description: Turn the hand-typed skills sync into one tool - mirror ~/.claude/skills (minus synced/) into a repo clone's .claude/skills, git rm vanished folders, stage, refuse on staged-secret-scan findings unless each is waived with a reason, then commit, push and release the pen. Dry run by default. Use this whenever Max asks to sync, land or push the global skills into the repo. Pairs with staged-secret-scan, writer-pen and skill-sync-audit.
---

# skills-land

Mined from hapax-commands (2026-10-16). The skills sync sequence was typed by hand dozens of times: mirror script, `git rm` vanished folders, `git add -A -- .claude/skills`, staged-secret-scan, `git commit -F msgfile`, push, release the pen. Skills are global (`~/.claude/skills` is the source of truth) and the repo copy is synced by landing. This tool runs that exact procedure, with the pen discipline built in.

## The tool (ships with this skill)

`skills_land.py` - pure stdlib; imports the siblings pen-run (claim/release) and staged-secret-scan (scanner).

```
python skills_land.py --clone SYNC_CLONE                       # DRY RUN (default) - touches nothing
python skills_land.py --clone SYNC_CLONE --land --msg-file msg.txt --label "max-a1 skills sync"
        [--waive .claude/skills/x/y.md:12=public-contact] [--src DIR] [--remote origin] [--pen-cmd C] [--pen-cwd D]
python skills_land.py --selftest
```

- **Dry run** prints the folders that would be added, changed and removed, the file count, and the secret-scan result over the files that differ (scanned in place). If anything is unwaived it prints `--land WOULD REFUSE`.
- **--land** runs these steps in order:
  1. Claim the pen as its own step. If the claim's exit code is not 0, it exits 4 and touches nothing.
  2. Mirror the folders, skipping `synced/`, `__pycache__`, `.ruff_cache`, `.pytest_cache` and `*.pyc`.
  3. `git rm -r` the folders that vanished.
  4. `git add -A -- .claude/skills`.
  5. Run `staged_scan.py --repo CLONE`. Any finding not waived as `path:line=reason` makes it **REFUSE** with exit 3: changes stay staged and nothing is committed. A waiver without a reason is rejected.
  6. `git commit -F msgfile`, then `git push origin HEAD`.
  7. Release with the claim id in `finally`, so it releases on every exit.
- Exit codes: 0 landed (or nothing to commit), 2 bad args, 3 refused by the scan, 4 pen refused, 5 a git step failed.

Selftest (8 checks, temp git repo with a fake bare origin and a fake pen): the dry run touches nothing; `--land` pushes, `git rm`s vanished folders and drops caches; a planted key is caught and refused; a waiver lets it land; a peer-held pen refuses before touching the clone. Real dry run 2026-10-16 against the scratchpad `skillsync` clone: 682 folders, 1539 files, +18 added, 8 changed, 0 removed, scan clean, clone untouched (it first caught an email shape in access-check's own fixture, since fixed).

## Uses and limits

- The default is safe. Only `--land` writes, commits or pushes, and it always goes through the pen. It never passes `--force`.
- Run it against a dedicated sync clone, not the shared checkout. The mirror replaces the clone's `.claude/skills` wholesale.
- The secret scan covers what staged-secret-scan knows (keys, tokens, emails). It is not a review of what the skills say.
- On a refusal the changes stay staged in the clone. Re-run after fixing them, or `git -C CLONE reset` to drop them.
- Removal guard (2026-10-18): `--land` refuses (exit 5, before the pen) when the clone holds skills the source lacks,
  because a mirror would delete them. A dry run that day showed a full land would delete plan-closure,
  proposed-numbers and status-honesty (the checkers `plans/plan_proof.py` loads) and 16 more project-only skills.
  Copy such skills into the source first, or name the ones that may go with `--allow-remove a,b`.
