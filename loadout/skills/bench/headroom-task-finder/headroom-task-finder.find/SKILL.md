---
name: headroom-task-finder-find
description: Finds a task where bare is right 3 to 7 of 10 runs, by running candidate sheets. Use when no sheet has headroom (headroom-task-finder-check finds none) or a new task needs one. Real sessions; costs money; asks first.
---

# Headroom task finder (find)

Runs bare on candidate sheets, ten runs each, and keeps the one whose bare answers fall in the 3-to-7-of-10 band.
A candidate must first pass the honest-grade check, or its wrong answers may be the grader's fault.

## Cost (say this, then ask)

- Bare on a haiku task costs about $0.06-0.12 a run on the wide-resume task (23-the-80-playbook.md). Ten runs of one
  candidate: about $0.60-1.20. A sonnet candidate costs several times more: check the rows.
- Ask: "Run bare ten times on <sheet>, <model>, about $<estimate>? Then I keep it only if it lands in 3-7 of 10." Wait for yes.

## Steps

1. Keep check, free: `memory-exam-keep` on the candidate. It must pass, or the candidate is not used.
2. Run bare ten times on the candidate (each call adds rows):
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <candidate.toml> --model haiku --arm bare
   ```
   Repeat until ten bare rows exist for that sheet.
3. Read bare's right count with `headroom-task-finder-check`.
4. In the band: keep the sheet and say which. Too easy (10 of 10) or too hard (0 of 10): drop it and try the next candidate.
5. A resume-style task (two sessions with a handoff) must also be checked for leaks: search each transcript for
   `.claude/projects` (the resumed session must not read the first session's files from the machine).

## Report

```
CANDIDATE: <sheet> <model>: bare right <r> of 10 (<cost range>)
RESULT:    IN BAND | TOO EASY | TOO HARD
LEAKS:     <transcripts that read .claude/projects, or none>
```

## Rules

- Do not change the task to move it into the band. Pick a different task.
- The band is a test of the grade too: a sheet whose bare is always WRONG may have a broken grader.

## When

Find a task where bare answers right on 3 to 7 of 10 runs, by running bare on candidate sheets, so quality tests can show a change. Use when no sheet has headroom (headroom-task-finder-check finds none), or a new task needs one. Starts real sessions; costs real money; asks first.
