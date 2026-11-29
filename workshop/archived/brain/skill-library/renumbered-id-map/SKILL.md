---
name: renumbered-id-map
description: Builds the map from branch-time decision ids to their main-line ids out of the '(was Dnn on branch)' notes, and shows where one old number names two different decisions. Use this whenever a branch-era file cites a D number.
---

# renumbered-id-map

1. Run `grep -o '^| D[0-9]* | (was D[0-9]* on [^)]*)' DECISIONS.md | sed 's/| (was / /; s/ on / /; s/|//' | awk '{m[$2]=m[$2]" "$1"@"$3} END{for(k in m)print k, m[k]}' | sort -t D -k2 -n`.
2. An empty map means no decision was renumbered and old citations can be trusted as written.
3. Any old id with two targets is ambiguous in every file from that time; list those ids first. Change no citation.

Born from: birth-by-use. Lens: Symbolon matching. Parents: decisions-unrecorded-links, errata-old-decision-ids.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 3, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
