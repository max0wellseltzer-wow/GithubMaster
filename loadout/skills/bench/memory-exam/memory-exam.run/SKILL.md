---
name: memory-exam-run
description: Sits a repo's question sheet in fresh sessions and grades with the repo's own code. Use when asked how well a session knows the repo, or to test a memory or index piece. Costs money; asks first; run memory-exam-keep first.
---

# Memory exam (run)

Each question is put to a fresh session, which answers. The repo's own code grades the answer: a build question
is graded by a test, a recall question by its check. Each run appends one line to `workshop/bench/exams.d/`.

## Cost (say this, then ask)

- A haiku recall question costs about a cent or less: $0.00293 a run on lean-long (workshop/research/2026-11-25_stack-experiments/FINDINGS.md).
- A build question on sonnet costs far more: $0.42-0.47 a run for the wide task (23-the-80-playbook.md).
- Estimate: questions x runs x cost. Show the total before you ask.
- Ask: "Put <n> questions to <model> in fresh sessions? About $<estimate>. It appends to exams.txt." Wait for yes.

## Steps

1. Run `memory-exam-keep` on the sheet. If it is not kept, stop.
2. Run the exam (haiku is the default model; add `--model` to change it):
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <sheet.toml> --model haiku
   ```
   If the repo has `<repo>/config/exam.toml`, leave out `--questions`.
3. Read the summary line: right answers out of the questions, and the cost.
4. Read the wrong answers: a WRONG answer on a recall question is what the repo's memory got wrong.
5. The line is appended to `workshop/bench/exams.d/`. Do not edit it.
6. Sheet has `resume` questions (two sessions each)? Add `--keep-phase1 <dir>` to step 2. If one fails in its
   second session, re-try only that session, at the cost of one session (no exams line, no usage row):
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <sheet.toml> --from-phase1 <dir>
   ```

## Report

```
REPO:     <repo>, model <model>
RIGHT:    <r> of <n>
WRONG:    <question>: <one line of why>, or none
COST:     $<total>
LINE:     exams.txt, appended
```

## Rules

- Fresh sessions only: the exam measures what a session knows without help from this chat.
- Keep check first. A sheet that is not kept gives an answer key, not an exam.

## When

Sit a repo's question sheet in fresh model sessions and grade the answers with the repo's own code, so the bench can tell how well a session knows the repo. Use when a repo's memory of itself is asked about, or to test a memory or index piece. Starts real sessions; costs money; asks first; run memory-exam-keep before it.
