---
name: empty-hub-claim-crucible
description: Use this whenever a skills-archive entry is trusted for what it covers. It lists which archived skill names tv-tests/tests.json never mentions, then grades each claim under the Crucible protocol.
---

# empty-hub-claim-crucible

1. Quote one real line from skills-archive/README.md as the claim with `head -n 3 skills-archive/README.md`.
2. Run `grep -o -w -F -f <(ls skills-archive) tv-tests/tests.json | sort | uniq -c | sort -rn | head -n 20`. Names missing from the output are the empty space.
3. Per harnesses/audit/crucible.md, a name never tested is restricted, one tested and passing is kept, one contradicted is discarded. Grade S0 to S3.
4. A null result counts as a full success.

Born from: crucible. Lens: Laozi's empty hub (ch. 11). Parents: skill-maestro, skill-graph.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
