---
name: lineage-outside-parent
description: Finds the parent in brain/_lineage.md that sits outside the repo and so cannot be checked, the one case hidden by 18 of 18 backticked paths resolving. Use this whenever you quote the lineage as fully verified.
---

# lineage-outside-parent

1. List parents in C:/Autotrade/brain/_lineage.md that are not backticked: for instance `grep -n "second-brain-blank-folder" C:/Autotrade/brain/_lineage.md`.
2. Test whether each exists with `test -d` (the blank folder lives under C:/SLOPGITREPOS_andOtherpeoplesFormats).
3. Report: entries total 9, parents checkable in repo, parents outside or only named in prose.
4. For the outside ones, say which snapshot or commit holds a copy, or that none does. PROV-O wants an entity for every derivation; this finds the entity that is missing.

Born from: mechanism-card. Lens: pilot. Parents: quote-source-resolves, lineage-ledger.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.
