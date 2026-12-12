---
name: readback-vs-built-commit
description: Checks whether the project named in a readback has commits after the readback time that match what it said it would build. Use this whenever Max wants to know if a readback was followed.
---

# readback-vs-built-commit

1. Read the project and time of the newest readback with `tail -n 1 shared/readbacks.chain.jsonl | python -c "import sys,json; r=json.loads(sys.stdin.read()); print(r['body'].get('project'), r.get('time_utc'))"`.
2. Run git log with --since set to that time_utc, limited to the project folder, and list the subjects.
3. Match each promised piece to a commit subject or file. No match is NOT-FOUND, not failed.
4. Name the decider you ran and list unrun ones as debt.

Born from: round-one. Lens: pilot. Parents: card-build-receipt, projection-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
