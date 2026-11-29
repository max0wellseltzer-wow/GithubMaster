# Assay: predictions written before the first replay (2026-11-13)

Written by the session that built `assay.py`, after the selftest passed on planted worlds and **before** `assay.py run`
was ever pointed at this repo's history. `assay.py` hashes this file (sha256, line endings normalised) into `ASSAY.md`
and computes each outcome itself; nobody grades these by hand. The commit that adds this file is the seal: it is older
than the commit that adds `ASSAY.md`.

## What had been seen when this was written

- The soup's own reports (`REPORT.md`, `EMERGENT_2026-11-05.md`, `HARVEST_2026-11-05.md`) and `brain/structures/RUNS.md`,
  which is one run of each command, in the cloud, on one day.
- A static count: 2,533 skills, 1,168 with commands; 752 of the first three commands per skill pass the read-only gate
  and name no absolute path, git call or script.
- Nothing about how any command's answer behaves across history. No snapshot of this repo had been replayed.

## The predictions

| id | prediction | fails if |
|---|---|---|
| P1 | Fewer than 10% of scored probes are behavioural clones of another. The soup's judges killed 324 candidates as duplicates by description; the kept ones should behave differently from each other. | clone share is 0.10 or more |
| P2 | Among written probes (not bred), ODOMETER is the largest of the three classes INVARIANT, EVENT, ODOMETER: most soup-born checks are counts over growing files. | another class is largest |
| P3 | The minimum net picked on the first half of history notices more second-half moves than 95% of random sets of its size. | it beats fewer than 95% |
| P4 | The automated judge's usefulness score does not separate probes that answer from probes that are vanished, broken or absent (permutation p above 0.05). | p is 0.05 or less |
| P5 | At least 99% of repeated runs reproduce the same output. | more than 1% differ |
| P6 | The living judge's KEEP and KILL do not differ in the share of probes that answer (permutation p above 0.05). | p is 0.05 or less |
| P7 | Laws that held 3 or more edits in the first half survive the second half at 80% or more, and at least 20 points above the share of first-half movers that stay constant in the second half. | either number misses |
| P8 | Laplace's rule of succession under-predicts: more of those laws survive than it expects. A law that held is structural, not a run of luck. | observed is at or below expected |
| P9 | At least 90% of the standing laws whose files are clean give the same answer on the working tree as in the replay. | fewer than 90% reproduce |
| P10 | At least one `*.chain.jsonl` file shows a prefix break at some first-parent commit: bytes alone do not prove append-only once branches merge. | no chain has a break |

An outcome is HELD, FAILED, or UNREPRESENTATIVE (a group too small to say). A FAILED row stays in the report.

## What would kill the tool, whatever the predictions do

1. The engine check: every commit a move is pinned to must change that probe's own input files. One miss and `run` exits 2.
2. If Max reads the first 20 rows of "Long-held answers that changed" and fewer than 3 are worth knowing, the ranking
   finds edits, not events, and the page is a change log.
3. If `assay.py check` raises an alarm on a clean working tree, the laws are machine noise and the guard is worse than nothing.
