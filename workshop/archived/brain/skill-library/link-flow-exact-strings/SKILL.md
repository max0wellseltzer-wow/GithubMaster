---
name: link-flow-exact-strings
description: Use this whenever the idea-reproduction note and tv-lab/errata.md are said to be linked. It bans the side-by-side summary and counts only exact strings found in both files, reporting zero as no evidence of flow.
---

# link-flow-exact-strings

1. Name the banned skill in the reply, a side-by-side summary of brain/ideas/2026-10-27_how-ideas-reproduce.md and tv-lab/errata.md. Do not produce it.
2. Cage rule. A link counts only as an exact string present in both files, never a paraphrase.
3. Run `grep -o -E "[A-Za-z0-9_.-]+\.(py|md|json)" tv-lab/errata.md | sort | uniq -c | sort -rn | head -10`, then grep each string in the idea note.
4. Report zero shared strings as no evidence of flow. The note leaves routine to Max, so propose nothing.

Born from: cagewright. Lens: Mycorrhizal networks (contested). Parents: crispr-errata-immunity, handoff-link-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
