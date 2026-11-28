# SEAL: Ablation replay, run 2 (PREREG_run2.md)

- Sealed copy: `/home/user/Autotrade/agent-reports/prereg/2026-11-05-PREREG_run2.md` (byte-identical to the original; sha256 below)
- Original: `/home/user/Autotrade/brain/library/ablation/run2/PREREG_run2.md`
- Timestamp (date -u): Thu Nov  5 14:33:24 UTC 2026
- Checkout commit (git log -1 --format=%H): 0efc73c2192236c01f30748177210297fc67846e
- Branch (git log -1 --format=%D): HEAD -> claude/admiring-goldberg-ozyslv, origin/main
- Seal check: the plan names the exact test (analyze2.py, Fisher, exact paired sign-flip, bootstrap, five kill rules), the data
  (570 scored calls in one complete results.jsonl, arms built from origin/main commit 0efc73c2), the thresholds (formulas over this
  run's own data, defined in "Looks and thresholds"), and the number of looks (one scored look). Sizes checked: `questions_run2.json`
  holds 57 items (grep count of `"kind":` = 57).

## Hashes (sha256)

| File | sha256 |
|---|---|
| PREREG_run2.md | d5fbe0326853eaee03af87eeb13dc1f40c1d14f1f0042f877e9e9e69bc99b50f |
| questions_run2.json | dbc23541574d42e07f91dc457845f769fbad60f0b50f7285487e76d9327fb7be |
| analyze2.py | 09224f5b47df174eb9f8fd1c745dde1af263c8c30b9e46e7d35953939c99dcec |
| replay2.py | 732f78d8587a91684f62ea7cda7bed852f058e70dade0c31029de449e7184263 |
| build_arms2.py | 3bba436f31d6aab21fa486daf47cb77351c57163d7e3c8fb55dc7b84e51d722e |
| verify2.py | e8cdd52c225fa0ea2cfbc92fad4e61c882a66f1d54fab4a081972311d113c97f |
| verify2.log | b6099ad1bd587c5516d08177a31c5ec8f1ad1ca235228aa818e2dbfe1edecf3a |
| manifest.json | b20de17fc0607d7372c6a63a2045abdbb9fec1f0e3cd46ee92e839b3a92fbe19 |
| DRAFT_NOTES.md | 43763aea25d008053acc5ac8611b83b09042f413dec100e34e8f54c3b96f16bd |
| questions_v2_draft.json | 4a595e0f9f760e10e90ad4d18d9fa5fa772d6b5af7129c536c23518698283e38 |
| make_questions_v2.py | 03699b51420434d108a5556ca6c5de6479ec9874cf68a4241d4806be5d71991d |
| RUN1_ANALYSIS.txt | d9638420a5906aadbfe37ad4497f3fb1708927c7a5d2c20ef22db41a64f698cb |
| pilot/iso2_results.jsonl | 2e7362f4b91ad07d60da8a3e9febe3007ed0e22434016a9d8a41172048e0fbfc |
| agent-reports/prereg/2026-11-05-PREREG_run2.md (verbatim copy) | d5fbe0326853eaee03af87eeb13dc1f40c1d14f1f0042f877e9e9e69bc99b50f |

## What was promised

Run 2 scores five arms (full, pruned, minimal, none, and asked, the full brain plus a ask.py pointer line) on 57 questions (24 memory,
15 trap, 18 neutral) over 2 trials, which is 570 scored calls, run on Sonnet at effort medium with `claude -p` and a per-call cap of
$1 and a run-level stop at $30 list (expected $14 to $20). One error relaunch is allowed, and whatever still errors is reported as
not run, never as a pass or $0. There is one scored look: `analyze2.py` runs once on the complete `results.jsonl`, and the per-call
PASS/fail lines are not read before it. The five kill rules and their readings are fixed: (1) trimming is free, pruned against full,
if pass rates sit within the flip share and cost sits within the trial-to-trial USD spread on every kind; (2) the brain earns no
default place, none against full, with run 1's 2026-11-02 amendment that reads the result as "the brain works as a lookup, not as
something to read by default" when full beats none on memory by more than the memory flip share; (3) direct harm on traps, firing
on direction if full passes fewer traps than none; (4) H4, the lookup organ, asked against full, which earns its pointer line only if
every kind is within the flip share and the cost interval lies below zero, is a worse front door than Grep if any kind falls below
minus the flip share, and is "not tested" rather than "refuted" if fewer than half the asked runs used ask.py; (5) the stale backup,
reported and not ruled, counting stale answers on the 7 traps whose stale line sits in `brain/_me/DECISIONS.md`. Not run: set A, the
four code tasks, which needs dependencies this container lacks; nothing in run 2 is evidence about coding help. The thresholds are
formulas over this run's own data (flip share, USD spread, bootstrap over 10,000 resamples with seed 1, exact sign-flip over items),
copied unchanged from run 1's `../analyze.py`, and their values are not written here.

Anything done later that is not in PREREG_run2.md is a deviation to be reported, not a result.

## Notes for CHECK

- The plan's data window is stated by content (one complete results.jsonl, arms from commit 0efc73c2), not by a date range.
- Kill rules 1 and 4 and the statistics refer to run 1's definitions in `../PREREG.md`, which is not in the hash table above. A change
  to that file would change the meaning of this seal without changing its hash.
- The sealed copy is a verbatim copy with no header added, so its sha256 equals the original's. The header lives in this file.
- `results.jsonl` was not opened or created. No scored call was made by this session.
