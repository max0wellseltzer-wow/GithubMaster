---
name: real-runs-failure-ledger
description: Use this whenever brain/library/skill-tools-proof/real_runs.txt is cited as proof a skill tool works, to state it as a past capture, list its failed runs and compare them with the tally line.
---

# real-runs-failure-ledger

1. State first that the log is a past capture, so a claim from it needs a rerun to count as current.
2. Run `tail -n 1 brain/library/skill-tools-proof/real_runs.txt` for the tally.
3. Run `grep -n -i -E "fail|error|traceback" brain/library/skill-tools-proof/real_runs.txt | cut -c1-120` and compare the failing lines with the tally.
4. Name the failed tools. Edit nothing.

Born from: borrowed. Lens: . Parents: skill-maestro, real-runs-name-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
