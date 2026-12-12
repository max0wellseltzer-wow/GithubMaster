---
name: prereg-everywhere
description: Put a pre-registration gate IN FRONT of every scoring run in any lane (backtest-verdict, test-a-condition, a stock scan, an experiment script) - a wrapper refuses to start the command unless a pre-registration file is committed in git with no uncommitted edits and every frozen code file it names (pre-register's `path` sha256 lines) still hashes to the frozen value, then receipts the run with the pre-reg commit and the sha256 of every output it wrote; an audit labels result files REGISTERED, CHANGED-SINCE or UNREGISTERED. Use this whenever a run will produce a number that could become a claim, when Max says pre-register everything, "no run without a pre-reg", "which results were never pre-registered?", or before quoting an in-sample result. Paper-only research. Pairs with pre-register and significance-budget.
---
# prereg-everywhere

Catalogue name: `pollinate-preregistration` (row 0 of CATALOG_JUDGED.md, 2026-10-16).

## The problem
The 2026-10-16 catalogue judgement: a committed pre-registration is enforced only when a config is registered
for the forward test. In-sample runs in other lanes (backtest-verdict, test-a-condition, stock_scan) can still
produce claims with no pre-registration at all, and pre-register's own `prereg.py check` only works if someone
remembers to call it after the fact. A gate that runs before the command closes that gap: no committed hypothesis,
no number.

## Procedure
1. Write the pre-reg with pre-register (`prereg.py new`), paste `prereg.py freeze <code>` into its Frozen scoring
   code line as `` `path/from/repo/root.py` sha256: <hex> `` (one line per file), and COMMIT it.
2. Run the scoring command through the wrapper: `prereg_gate.py run --prereg ... --receipts runs.jsonl --watch
   results -- <command>`. It refuses (exit 2) on an untracked pre-reg, an uncommitted edit to it, no frozen code
   line, or any frozen file whose bytes changed after freezing.
3. Every allowed run appends one receipt row (pre-reg commit, code hashes, command, exit code, output hashes).
4. Before a result is quoted, `audit` it. UNREGISTERED -> it was not produced under a pre-reg; say so next to the
   number or rerun under one. CHANGED-SINCE -> the file was edited after the receipted run.

## The tool (example output is illustrative, not a recorded run)
```
python prereg_gate.py run --prereg plans/PREREG_longhold_2026-10-16.md --receipts plans/runs.jsonl --watch results -- python experiments/longhold.py
REFUSED: frozen file experiments/longhold.py changed since the pre-reg (sha256 9b7351946957 != 9945632d7d01)
python prereg_gate.py audit --receipts plans/runs.jsonl "results/*.json"
REGISTERED     results/longhold_result.json
UNREGISTERED   results/quick_look.json
python prereg_gate.py --selftest
```
The frozen-hash format is pre-register's, so one pre-reg serves both tools. Hashes are of raw bytes, like
`prereg.py freeze`.

## Proof
Selftest 8/8 in a temp git repo: an uncommitted pre-reg, an edited scoring script, an uncommitted edit to the pre-reg
and a pre-reg with no frozen code are each REFUSED; a clean committed one runs and receipts its output; audit
finds an unreceipted file UNREGISTERED and an edited receipted file CHANGED-SINCE.
Planted 5, caught 5 (dirty-pre-reg check off, hash compare off, CHANGED-SINCE branch off, outputs not recorded,
empty frozen list accepted).

## Pairs with
pre-register (writes and checks the pre-reg after the fact), significance-budget (how many tests the family may
still run), forward-score, backtest-verdict, test-a-condition, receipt-vault.

## Provenance
- skill-foundry dry run 2026-10-16: `prereg-everywhere: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 0 (PARTIAL: pre-register, forward-pipeline); CROSS_POLLINATION_SKILLS_2026-10-13.md line 25.
