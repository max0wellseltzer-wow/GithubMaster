---
name: bus-source-share-vs-errata
description: Counts bus entries per source and sets them beside errata entries to show how much logged work feeds the nightly data steps versus method upkeep. Use this whenever a session feels busy but the bars are not moving.
---

# bus-source-share-vs-errata

1. Run `grep -o '"source":"[a-z-]*"' shared/bus.chain.jsonl | sort | uniq -c | sort -rn` to count entries per source.
2. Run `grep -c '^- ' tv-core/errata.md` to count method corrections.
3. Name the largest non-nightly source and the question it lets Max avoid.
4. Report only and edit nothing.

Born from: goal-drift. Lens: Hamming. Parents: bus-chain-population-count, screens-versus-errata-ratio.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
