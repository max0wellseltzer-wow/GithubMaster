---
name: kill-birth-rescue-grid
description: Use this whenever you ask which kill rules in DECISIONS.md were tried, by crossing at birth against later and rescue against no rescue.
---

# kill-birth-rescue-grid

1. Run `awk '/^\| D/{k=/[Kk]ill/;b=/at birth/;r=/rescue/;if(k)c[(b?"birth":"later")" "(r?"rescue":"none")]++} END{for(x in c)print c[x],x}' DECISIONS.md | sort -rn`.
2. Any of the four cells missing from the output has no decision. Name it.
3. Cite the D id nearest each filled cell. Report only.

Born from: operation. Lens: Zwicky box. Parents: cross-cutting-check, review-items-settled.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
