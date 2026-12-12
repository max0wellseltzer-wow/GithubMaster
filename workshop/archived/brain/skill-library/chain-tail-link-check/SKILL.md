---
name: chain-tail-link-check
description: Checks hash links on a short tail of the forward chain before the full file. Use this whenever tv-forward/data/forward.chain.jsonl must be trusted, since its first line is a seal covering 38523 to 76859, not a start.
---

# chain-tail-link-check

1. Read line 1 of tv-forward/data/forward.chain.jsonl and report the sealed file name and range. The file does not begin at genesis.
2. Solve the easier problem first. Take the last 200 lines with Get-Content -Tail 200 and parse each with ConvertFrom-Json.
3. Check that each prev equals the prior line's hash and each seq rises by one.
4. If clean, double the window until it reaches line 1. Report the first break seq. Repair nothing.

Born from: birth-by-use. Lens: Pólya. Parents: segment-seal-recount, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Not yet run on real work.
