---
name: lineage-situation-map
description: Use this whenever you need to see which ledgers each brain skill could consume on the nightly cycle, and whether each lineage entry in brain/_lineage.md is clear, complicated, complex or chaotic.
---

# lineage-situation-map

1. Run `find . -maxdepth 5 \( -name '*.tsv' -o -name '*.jsonl' \) -type f | sort` to list every ledger the nightly sleep could consume.
2. Count the dated entries with `grep -c '^- 2026' brain/_lineage.md`, then read each one.
3. Mark each entry clear, complicated, complex or chaotic by whether a ledger from step one carries its name.
4. Treat the nightly sleep as a heartbeat that proposes work only where a ledger is consumed, and flag any autotrade consumer.

Born from: register. Lens: Cynefin. Parents: skill-maestro, lineage-reverse-link-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
