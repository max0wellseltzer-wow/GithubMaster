---
name: github-setup
description: "Autotrade goes to GitHub (2026-10-08): private repo max0wellseltzer-wow/Autotrade, branch main, tv-* projects as submodules, big data and nested repos ignored"
metadata:
  node_type: memory
  type: project
  originSessionId: a77daacc-bb55-495d-9783-a896a45d67e6
  modified: 2026-10-12T22:00:15.360Z
---

On 2026-10-08 Max decided to put C:\Autotrade on GitHub at https://github.com/max0wellseltzer-wow/Autotrade.
- The repo is **private**. Root branch is `main`.
- The nine tv-* projects become **submodules**, one private repo per project. Max chose this so per-repo
  pen/land tooling and history stay intact.
- The root `.gitignore` excludes:
  - data/kraken_ohlcvt (513 MB; GitHub's limit is 100 MB)
  - zips that also exist extracted
  - .claude/settings.local.json
  - the tv-* folders, until the submodules are added
- The root `.gitattributes` keeps `*.jsonl` from line-ending conversion, because the chains are hashed byte-for-byte.
- Root docs stay at the root: about 25 of them are referenced by path from code. README.md indexes them by purpose.
- Push needs Git Credential Manager browser sign-in; the agent shell cannot prompt.

**Standing push authorization (D62, Max 2026-10-08: "Standing OK: push to GitHub after checks pass").**
- After a project's own check passes post-edit, the pen holder commits and pushes that project, then commits
  the root's submodule pointer and pushes root main.
- Never push on failing checks, never force-push, never push another session's uncommitted work.
- Add root files by name, never with `git add -A`, because new nested repos appear. On 2026-10-08,
  `quality-kit/` was found: 83 MB, with its own .git and .venv, and has no decision yet.
- gh is at %LOCALAPPDATA%\Programs\gh\bin, signed in as max0wellseltzer-wow, with `gh auth setup-git` done.
- **2026-10-12: Max granted `gh` + `git push` to the agent** ("allow gh and git push ... full permissions to do
  anything you recommend"). Added `Bash(gh:*)` and `Bash(git push:*)` to the allow list in
  C:\Users\Max\.claude\settings.json. Pushes and `gh repo create` now run from the agent shell without the
  auto-mode "Public Data-Sharing Upload" block that denied them before (keyring token, no browser prompt needed).
  Still: never force-push, never push failing checks or another session's uncommitted work, add root files by name.

**Integration (2026-10-09):**
- Dependabot alerts are on for all 11 repos.
- Issues #1-#13 cover Max's tasks and decisions; #14-#26 are goals N1-N13 (PLANS_AND_GOALS_2026-10-09.md).
  Labels: max-hands, max-decision, routine, claude-work, goal.
- CI: each of the 10 submodule repos has a read-only deploy key "Autotrade root CI (read-only)", with secrets
  DEPLOY_KEY_<PROJECT> in the root repo.
- **CI live since 2026-10-09:** root `.github/workflows/check.yml` v2 (95284c6).
  - Runners pinned: ubuntu-24.04, with a windows-2025 option. Actions: checkout@v6 and setup-python@v6.
  - Runs on push when a project pointer moves, and weekly Mon 09:17Z.
  - Pushing workflow files needs the gh token's `workflow` scope (granted 2026-10-09).
  - Run 2 on Linux: harvest, ledger, forward, lab, guard, shapes and quality-kit PASS. tv-core #27 and
    tv-screener #28 wait on Max. tv-tests #30: last-ULP libm float differences change data_fp/try_fp
    hashes, so the Tries Log can't recognise the same try across machines (canonical-fingerprint
    decision for Max).
  - Watch a run with `gh run view <id> --json jobs`.
- Close an issue only with a link to its evidence.

**Why:** a public repo or a converted chain would leak personal or third-party text or break verification.
**How to apply:**
- Before committing new big files, check their size.
- Keep secrets out of the repo, per ARCHITECTURE.md.
- Status and next steps are in C:\Autotrade\GITHUB_PREP_2026-10-08.md.

Related: [[pen-claim-gate]], [[run-in-powershell]].
