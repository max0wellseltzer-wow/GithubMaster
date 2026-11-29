---
name: five-bin-test-triage
description: Sort failing and doubtful tests into VERIFIED-NOVEL, VERIFIED-KNOWN, FAILED, UNVERIFIABLE-AS-STATED and OPEN-WITH-DECIDER with all counts. Use this whenever a test run leaves many items to explain.
---

# five-bin-test-triage

1. Put each test result in CLAIMS.json with a bin and a decider.
2. Run `grep -oE 'VERIFIED-NOVEL|VERIFIED-KNOWN|FAILED|UNVERIFIABLE-AS-STATED|OPEN-WITH-DECIDER' CLAIMS.json | sort | uniq -c` and copy every count. Write 0 for any bin that does not appear.
3. List the pieces still missing, meaning items with no decider.
4. Report the counts before any single story.

Parents: lot-acceptance (count claims by class) x johari-sort (sort by evidence) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
