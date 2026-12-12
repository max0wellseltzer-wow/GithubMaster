---
name: errata-plants-reconciliation
description: Use this whenever an errata entry in tv-lab says planted test lines were rewritten, to check that every plant still points at a line that exists.
---

# errata-plants-reconciliation

1. Surprise to note is that an append-only errata file records plants being re-pointed, so the tests themselves needed corrections.
2. Run `grep -n -i -E "killed|re-pointed|plants" tv-lab/errata.md | cut -c1-140`.
3. Read each entry as the plant would, asking where it now sits and who told it. The last line claims 15 of 15, so count the plants named across entries and report any gap. Report only.

Born from: birth-by-use. Lens: Synectics. Parents: card-truth-check, crispr-errata-immunity.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
