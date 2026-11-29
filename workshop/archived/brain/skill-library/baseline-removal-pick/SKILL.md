---
name: baseline-removal-pick
description: Reads the pinned package list in env_baseline.chain.jsonl as the library to teach from and names the single removal that beats adding anything. Use this whenever a package or note is proposed for the baseline.
---

# baseline-removal-pick

1. Run `grep -oE '"[a-z_0-9.-]+":"[0-9]+\.[0-9][^"]*"' shared/env_baseline.chain.jsonl | wc -l` to count pinned specs.
2. Run `grep -o '"seq":[0-9]*' shared/env_baseline.chain.jsonl` to confirm which link this is.
3. Name one spec that no file of Max imports, and say what its removal saves.
4. Compare that removal with each proposed addition to brain/library/README.md and report which wins. Never edit either file.

Born from: wish. Lens: Taleb's via negativa. Parents: skill-maestro, baseline-autopsy-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
