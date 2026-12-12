---
name: repeated-run-lines
description: Use this whenever real_runs.txt grows, to apply a 25 percent verbatim overlap bar to its own lines and find what could be withdrawn.
---

# repeated-run-lines

1. Run `awk 'NF{n[$0]++;t++} END{for(k in n) if(n[k]>1) d+=n[k]; print d+0, t}' brain/library/skill-tools-proof/real_runs.txt` for repeated lines against non-blank total.
2. Divide the first number by the second. Above 0.25 fails.
3. List the worst with `sort brain/library/skill-tools-proof/real_runs.txt | uniq -cd | sort -rn | head -n 5`.
4. Name repeats that could contract. Edit nothing.

Born from: register. Lens: Tzimtzum. Parents: crucible-note-reads-vs-progress, halt-minute-run-finder.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
