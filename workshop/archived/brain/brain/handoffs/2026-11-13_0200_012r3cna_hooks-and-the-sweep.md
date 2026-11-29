# Handoff: hooks for the limits, the nine-reader sweep of every open PC step (session 012R3Cna, 2026-11-13)
Status: OPEN
Continues: 2026-11-13_0015_012r3cna_anchor-bus-guard.md
Companion: plans/PC_STEPS_2026-11-13.md (the merged list: 46 PC steps plus every open decision; read it first)

## What landed today (all merged by Max)
- #124 bus-react `-E -P`; tv-core#6 + #125 the anchor reads chain files only; #126 the 0015 handoff.
- #127 hooks (merged 01:55Z, about 8 s after its `fast` run started; a check-in at 02:04Z reads that result):
  - Claude (.claude/settings.json): limits_guard (limit 3 printing secrets, limit 1 --no-verify/hooksPath, limit 5
    chain rewrites); health_brief at SessionStart (silent when healthy); subagent-preamble; night-shift-tripwire;
    finish-everything Stop hook.
  - Git (tools/hooks/git_hook.py; installed on the PC by `python tools\install_git_hooks.py --apply`, NOT yet run):
    pre-commit precommit-bundle --no-lint, SECRETS, CHAINS, CLAUDE.md, EPOCHS, HOOKCFG, ERRATA (warn), IMPORTS (warn);
    commit-msg numbers-pass; pre-push HISTORY, SECRETS, RECORDS, WINDOWS (warn); post-merge/post-checkout submodules.
  - Skill scripts run only at their pinned sha256 (tools/hooks/skill_hook.py, skill_hooks.json).
  - Measured: 79 real commits replayed (EPOCHS blocks only the real H-TREND-1R 2025/2026 cutoff bug); 323 commits for
    SECRETS/CHAINS (0 chain blocks; 3 placeholder hits in archive pastes); limits_guard over 186 tool calls + 1,006
    documented commands: only true blocks; 23 of 23 plants killed (tools/plants_hooks.json). Design and numbers:
    factory/plans/2026-11-13_hooks.md.
  - 19 tests found committed with no tests.json entry; all pass; registered. pre_commit.py `../` path bug fixed.

## On the PC, in order (details in plans/PC_STEPS_2026-11-13.md)
1. `cd C:\Autotrade; git pull; git submodule update` (always both: the PC ran tv-core from 11-01 until 11-13).
2. `cd C:\Autotrade; python tools\install_git_hooks.py --apply`, then `--check` (expect GIT HOOKS OK).
3. Admin window: `cd C:\Autotrade; python tools\outside_guard.py arm --by max --words "hooks of 2026-11-13 accepted"`;
   normal window: `cd C:\Autotrade; python tools\outside_guard.py check --strict` (expect GUARD OK).
4. `[Environment]::SetEnvironmentVariable("AUTOTRADE_GUARD_STRICT", "1", "User")` (unconfirmed).
5. Tomorrow: confirm `anchor-witness` and `bus-react` exit 0 and a new line (seq 19) in shared/anchors.chain.jsonl.

## What the nine readers found (1,933 files: handoffs, #41, #123, issues, PRs, plans, desktop plans, brain,
## the Oct 28 archive, the skill library, root/tools/commits), beyond the list above
- GitHub: 37 steps (31 open, 6 unclear), about 20 rulings. Max ruled #101 ("don't run the compactor") and #97
  (SPY, QQQ, AAPL; BTC/USD, ETH/USD) on #41 at 00:16; tv-exec/runner.toml still needs #97's symbols written in.
- Handoffs: 25 hands-on steps, 5 purchases/sign-ups, 6 unclear: disk cleanup (~3.5 GB), the Hetzner key, revoking
  the old admin GitHub token, AMP NFA check, the Databento email.
- Plans: GT178 calibration receipt, GT230 first coverage run, `check_all --shadow`; nightly wild scores may sit
  uncommitted in wild/runs/2026-11-07/hypotheses.chain.jsonl; Alpaca paper key rotation (also flagged by the skill
  reader: the secret reached disk 10-11, never rotated); never-sleep before 48-hour runs; 5 login-only broker
  agreements; rulings D112, the tv-forge switches, D165.
- Recent docs: no CHECK_ALL PASSED on record since 10-09; plans\phase_check.py needs a PC run (phases 3, 8, 9);
  quality-kit .venv rebuild; tv-desk/tv-forge/tv-lens checks; optional weekly guard canary seed.
- Desktop plans: LP-007.1 (score g0's 8 sealed hypotheses, no model spend); Task Scheduler history; tighten
  settings.local.json (auto-allows PowerShell(git *)); pre-push landing hook never answered; close MT5 charts (CPU).
  Correction: the first paper order WAS done 10-26 (4 orders); #79 still wants one in market hours.
- Brain: EVO Run 1 (GT514) never ran on real data; coactivation.py + connectome.py (PC transcripts); OpenAlex key;
  tools\limit_fit.py overdue since 11-07; the 16-day usage comparison is due 11-15; mod buttons, /usage, archive
  inactive sessions; exapt sweep; 175 MB duplicate Planvibes zips. After the 11-04 Python reinstall checks are OK
  for most projects but none recorded for quality-kit, tv-blend, tv-shapes.
- Root/tools: (1) H-STOOQ-1 runs with `python -I`, which hides per-user packages, so `--pins` will likely fail on
  numpy/numba: a one-line fix like the nightly's, NOT yet made; (2) GitHub rulesets need GitHub Pro on private repos
  (pay, go public, or drop that layer of limit 7's detector); (3) GT545 needs Max to edit a sealed test and reseal.
  Also `python -m exec status` / `alpaca-check` on the 10-26 buys, tools\free_space.py, card_audit.py --verify.
- Oct 28 archive: tv-screener's lost commit 265434c (check on the PC, archive-tag it if present); the monthly fire
  drill cadence entry; plan_proof.py --collect/--phases; old D-menu answers (N1, F3, fee tier) never recorded.
- Skill-library survey for more hooks (71 skills, 43 selftests, 41 pass): wired the top seven; not wired:
  checked_tree (Max's call), scratch-clean's tv-guard allowlist line (needs "add tv-guard"), and warn-only
  candidates guard-respect, mimicry-trust-guard, branch-followup-scan, skill-rule-smuggle, live-root-pollution.

## Exact next step for the next session
1. Read the `fast` result of #127 (run 43348360061); if red, fix in a new PR.
2. DONE in this session: H-STOOQ-1 runs under -E -P (stooq_observe.py); Max can start at PC_STEPS step 20.
3. Ask Max for the PC outputs of steps 1-5 above, then walk plans/PC_STEPS_2026-11-13.md top down.
4. Next build card if Max asks: GT160 (root + tv-core), then GT123.

## Mistakes this session made
- Trusted the previous handoff's "next card GT45" without checking: it was LANDED (plan_slice.py first).
- Put a test in tools/hooks/ (a sealed glob) and broke `factory seal verify`; tests for hooks live in tools/test_*.py.
- Corrupted tools/tests.json once with a textual insert; validate the JSON before writing, always.
- A replay loop whose `git checkout` failed on a dirty index reported 76 false blocks; reset before each commit.
- Max merged #124, #125, #127 seconds after `fast` started: say "wait for the green tick" before he clicks.
