---
name: required-context-set-size
description: Measure the size of the required context set for plan work and compare it with the 16 KB claim in CLAUDE.md. Use this whenever Max asks if the context set still fits.
---

# required-context-set-size

1. Run `grep -n -i 'required' C:/Autotrade/CLAUDE.md | cut -c1-200` to read the required-context line and the stated 16 KB.
2. Run `python plans/required_context_check.py set` with the session name from that line to list the files.
3. Pipe that list to `xargs wc -c | tail -n 1` and compare the total with 16384 bytes.

Parents: file-digest-cards-placeholder x numbers-pass (a number traced to its source) x LOADOUT gains flatten near 6 KB

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
