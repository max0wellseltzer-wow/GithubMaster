---
name: brain-ask-refusal-audit
description: Probes brain/ask.py with real questions and records which it refuses. Use this whenever Max wonders whether the brain's search is missing things.
---

# brain-ask-refusal-audit

1. Take 20 real questions from Max's transcripts using transcript-grep.
2. Find how the script refuses with `grep -n -i "refus" brain/ask.py | head -n 10`, then run python brain/ask.py on each question and save the output.
3. Grep the corpus by hand for those refused.
4. Report refused-but-present as misses and refused-and-absent as correct.

Parents: command-tour (many real invocations) x transcript-grep (real asks) x P2 grep before saying missed

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
