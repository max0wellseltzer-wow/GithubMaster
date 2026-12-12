---
name: repeated-question-guard
description: Checks whether Max already answered a question before asking it again. Use this whenever a session is about to ask him something.
---

# repeated-question-guard

1. Run `grep -rn -i "ruling" DECISIONS.md brain/_decisions.md brain/handoffs | cut -c1-200 | head -n 20`, swapping in the topic word for the real question.
2. Search the session transcript.
3. If an answer is found, quote it and use it.
4. Ask only if none is found.

Parents: open-steps-sweep (sweep earlier answers) x rule-provenance (find the originating message) x P2 grep the corpus

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
