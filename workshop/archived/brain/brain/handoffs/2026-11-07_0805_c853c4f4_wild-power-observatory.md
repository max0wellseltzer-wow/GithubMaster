# Handoff: the 2026-11-07 cloud session c853c4f4 (claude.ai session 012R3CnZ) - wild/, three harnesses as code, power before verdict, plan §50-§51

Status: RESUMED by 012r3cnz on 2026-11-07
Continues: 2026-11-07_0322_469916df_after-107.md

## The baton in one screen
- **Branch:** `claude/serene-brown-msrm19`, PR #110 (draft). It carries main through #112 and has no conflicts.
- **What it holds:**
  - **Plan §50 and §51** (cards GT555-GT586).
  - **`tools/twins.py`**, which checks whether a merge changes behaviour, plus `gauge` (GT577).
  - **`wild/`:**
    - the unrestricted, TradingView-exact research engine;
    - EVO, Market Fire and Apex as code;
    - power, breadth, the observatory, the integration report, and the skill library's rigor;
    - the forward scorer (GT585).
  - **The session ledger:** `ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md`.
- **The finding:** Autotrade's constraint is statistical power, not rules. Read `brain/ideas/2026-11-07_power-not-rules.md`.
- **Verdict:** there is no backtest evidence of an edge beyond luck (the correlated null predicts 1.25 survivors of 11;
  1 survived). The trend family is sealed as H-TREND-1, to be decided by forward data only.

## Receipts (each run in this session, on the merged branch)
- **Repo checks:**
  - `python -m factory seal verify`: seal OK;
  - `python tools/history_check.py`: HISTORY OK;
  - `bash plans/check.sh`: CHECK PASSED.
- **Tests:**
  - tools suite (versions, wave_report, outside_guard, hooks, twins): 179 passed, then 180 with the gauge test;
  - brain tests: PASS;
  - `python -m pytest wild/tests`: 67 passed.
- **wild:**
  - `python -m wild integrate`: 9 PASS, 1 DIFF (tv-desk, known), 0 UNAVAILABLE;
  - `python tools/outside_guard.py diff --base origin/main --worktree`: DIFF GATE OK;
  - `python -c "from wild.rigor import cert_status; print(cert_status())"`: VALID.
- **Plan:** `plans/card_audit.py` INCONSISTENCIES 0; `plans_in_use check` SAME_PAGE; next free card GT587.

## Exact next step
1. Gate-review PR #110 with `pr-merge-gate`:
   - root: the plan §50-§51 additions, `tools/twins.py` and its tests, `plans/plans_in_use.py` (a set beside a list;
     byte-identical output);
   - `wild/` itself sits outside every check.
2. On the PC after the merge: `python -m wild score` once, and `python tools/twins.py gauge` once.
3. Build GT584 (the two nightly steps). It needs Max to reseal after `experiments/test_nightly.py` gains two names.
4. GT583: a terms reading for Stooq's bulk data (the terms-reader agent), then the breadth universe.

## Only Max can do
- Merge PR #110.
- GT586: decide whether wild/ stays under the outside guard's diff gate. Options:
  - keep it (the default);
  - a waiver per line;
  - one CLAUDE.md line exempting wild/, plus a scoped exclusion in the gate.

  A session may not loosen it by itself (CLAUDE.md limit 1).
- GT584's reseal.
- GT576: tv-desk becomes TradingView-exact by default; he can say no.
- GT578: the wiring map runs its read-only joints by default; he can say no.

## Lessons worth keeping
- An independent random-walk null makes a correlated universe look clean: 0/220 there against 35/440 on
  correlation-preserving shuffles. Match the null to the data's correlation before trusting a gate.
- Count trials by their independence: 560 rows were 5.5 effective trials. Print the deflated Sharpe at both counts.
- `git checkout <ref> --` with no path switches the branch. Use `git show <ref>:<path>` to look at another commit's file.
- The outside guard's diff gate reads committed content. Add `--worktree` to check uncommitted edits.
- A certificate keyed by a file's hash goes STALE when the file changes. Re-issue it after the last edit, not before.
