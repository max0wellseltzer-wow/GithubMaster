---
name: errata-path-attention-tally
description: Tallies which test files tv-harvest/errata.md cites most, to show where attention went and which stores were named once and never revisited. Use this whenever you wake dormant stores or ask what the errata trail actually watched.
---

# errata-path-attention-tally

1. Run `grep -o 'tests/[A-Za-z0-9_/.-]*' tv-harvest/errata.md | sort | uniq -c | sort -rn | head -n 15` to see which test paths carry repeated entries.
2. Run `grep -c 'red before' tv-harvest/errata.md` and compare it with `wc -l tv-harvest/errata.md` to see how many entries record a failing start.
3. List paths cited only once as dormant candidates and report them without editing anything.

Born from: register. Lens: Muraqaba. Parents: attention-tempo, branch-harvester.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
