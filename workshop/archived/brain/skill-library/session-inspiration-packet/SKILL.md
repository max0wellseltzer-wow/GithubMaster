---
name: session-inspiration-packet
description: "Turn a finished session into a packet of N distilled ideas for future projects - each idea tied to the real moment it came from (commit, file or D/E row), the lesson, a short copyable code kernel, where it would help next, and the receipt behind any number - checked by packet_check.py before it is pushed to its own branch. Use this whenever Max asks to convert a session into 'distilled inspiration', 'the N most fascinating ways', a packet, lessons for future projects, or a goodbye/hand-on letter of ideas, and before pushing any such packet. Pairs with handoff-pack, receipt-report, numbers-pass, transcript-miner and playbook-from-results."
---
# session-inspiration-packet

## The problem (2026-10-13, transcript 4443f5bc lines 1236-1278, 05:08-05:17Z)
Max asked for a session "converted, in the most fascinating 9 ways possible, into a packet of sheer distilled
inspiration for impressive, important and functional code". The packet (INSPIRATION_PACKET_2026-10-13_max-a1.md)
worked because each idea had four parts - the moment, the law, a code shape, where it would shine next - and named
the commit or erratum behind every number. Before pushing, the session had to stop and fetch "the result that
confirms one of the packet's claims"; the packet then went to its own branch, wip/max-a1/inspiration-packet, not main.
Nothing checked the shape: playbook-from-results ranks trading plays and transcript-miner audits completeness.

## Procedure
1. **Pick N ideas from what happened,** not from what you know: scan the ledger, commits, errata and receipts of the
   session. Prefer ideas that changed a verdict or prevented a loss. N is Max's number exactly (literal-execution).
2. **Write each as `## n. Title`** with: `**The moment.**` (or `Moment:`) naming a commit, file:line or D/E row;
   `**The law.**` (`Lesson:`) in one or two sentences; a fenced code kernel of at most 25 lines that runs or is
   clearly a shape; `**Shine next.**` (`Next:`) - where it would help; `Receipt:` for any number not already backed by
   the moment's commit ("none - no claim" when the idea makes no factual claim).
3. **Numbers pass:** every number re-read against its receipt (numbers-pass). Fetch the receipt now if it is missing.
4. **Check:** `python packet_check.py PACKET.md --n 9 --root <repo>` must print PACKET_OK (it also refuses secrets and
   e-mail addresses; a branch@sha reference is not an e-mail).
5. **Land on its own branch** (`wip/<session>/inspiration-packet`), secret-scan, push, tell Max the full path and link.

## The tool
```
python packet_check.py INSPIRATION_PACKET_2026-10-13_max-a1.md --n 9     -> PACKET_OK
python packet_check.py packet.md --n 10 --max-kernel 25 --root C:/Autotrade
PROBLEM MISSING_RECEIPT idea 7 (...)   PROBLEM NO_KERNEL idea 3 (...)   PROBLEM COUNT 9 ideas, asked for 10
python packet_check.py --selftest
```
Real run 2026-10-16: the max-a1 packet (read from its branch with git show) passes with --n 9. The first draft of
the checker flagged 3 of its ideas because they cite errata/decision ids (tv-forge E68, D78/D153) rather than commits;
D/E/GT ids now count as traceable records. eager-cray's INSPIRATION_PACKET.md (a different, sectioned shape) fails,
correctly, as a packet of ideas. Selftest 7/7. Planted 1, caught 1 - after the first plant (kernel check disabled)
SURVIVED and a NO_KERNEL case was added to the selftest.

Pairs with handoff-pack (jobs for others; this is ideas), receipt-report, numbers-pass, transcript-miner and
playbook-from-results.
