---
name: overclaim-line-scan
description: Find lines using new, law, proven or discovery without gate evidence. Use this whenever a draft of a finding is about to be sent.
---

# overclaim-line-scan

1. Run `python ../protocol-kit/scripts/pk.py overclaim FILE`.
2. For each flagged line, point to the check or query that supports it.
3. If none exists, lower the wording.
4. Re-run and report the final count.

Parents: mirror-image (negate claims to see which have no evidence) x polarity-flip (flip valence words) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
