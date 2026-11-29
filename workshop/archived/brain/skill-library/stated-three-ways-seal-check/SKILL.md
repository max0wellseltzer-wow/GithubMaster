---
name: stated-three-ways-seal-check
description: Use this whenever tests.json may rely on a scorer or set that the seal chain can confirm or contradict, and you need the evidence printed.
---

# stated-three-ways-seal-check

1. List what the chain seals with `grep -o '"scorer":"[^"]*"\|"set":"[^"]*"' shared/layout_seals.chain.jsonl | sort | uniq -c`.
2. Count scorer mentions in the tests with `grep -o '"scorer[^,]*' tv-screener/tests.json | sort | uniq -c | head`. Empty output is itself a finding.
3. Restate the silent assumption three ways (one scorer, one set, dates inside seal dates). Keep the wording the two outputs can settle.
4. Report matches and gaps only.

Born from: counterweight. Lens: Shannon's restatement. Parents: layout-seal-chain-walk, seal-count-against-shapes.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
