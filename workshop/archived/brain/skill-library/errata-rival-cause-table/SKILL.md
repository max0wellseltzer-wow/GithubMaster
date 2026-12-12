---
name: errata-rival-cause-table
description: Turns errata entries into symptom, rival cause and discriminating check rows, flagging entries that name no check. Use this whenever an errata fix is about to be trusted on one explanation alone.
---

# errata-rival-cause-table

1. Run `grep -nEi "red|fail|wrong|clean" tv-core/errata.md | cut -c1-100 | head -20`.
2. For each hit, write a row with the symptom, one rival cause and the check that would tell them apart.
3. Flag rows where errata.md names no such check, starting with the last entry about check.bat and checklog. Edit nothing.

Born from: borrowed. Parents: shared-cause-kill-errata, errata-introduction-lag.

Status: Read and kept by a living Claude (useful 2, fascinating 2): symptom, rival cause, discriminating check is a real test of fixes; the borrowed glycobiology table did real work. Commands checked, status PASS. Not yet shown to help on a real task.
