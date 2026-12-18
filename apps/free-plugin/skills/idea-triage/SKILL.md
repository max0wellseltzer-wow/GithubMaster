---
name: idea-triage
description: "Pulls open ideas out of notes or documents in one unscored pass, then judges them in a separate harsh pass with info/(1+cost) and a DO/LATER/DROP verdict. Use when asked what to try next, to sort a backlog, mine notes for ideas, or pick the best idea to test."
---

# Idea triage

Two passes, never mixed. Judging while listing makes every idea look good.

## Pass 1: list, do not rank

- Scan the upload with `python3 -I scripts/scan.py <file-or-folder> --cap 15`. One marker regex (open question, unproven, conjecture, we predict, falsif, hypothesis, discrepancy, mismatch, surprising, hard-coded, ...); exact duplicates dropped; at most 15 lines per file.
- Read the hits plus any gap, claim or finding sections. Write each idea as one line: what to try and what would be checked.
- No scores, no verdicts, no "worth it". Dedupe near-duplicates.

## Pass 2: judge (a new message, or a new chat for fresh eyes)

Score each idea 0-3 on two scales, and be harsh; most should be 1 or 2.
- info: 0 nothing checkable or already known; 1 weak; 2 a real, checkable finding likely; 3 would change a decision or reveal an error.
- cost: 0 minutes, no real work; 1 light; 2 a sizeable run or eval; 3 heavy or unknown.
- score = mean over two passes of info/(1+cost). Run the second pass with the list in a shuffled order and without seeing the first scores.
- verdict: DO only if info >= 2 and cost <= 2. LATER if worth it but dear or premature. DROP if empty, vague, needs missing material, or a pretty name with no checkable step.
- why: under 14 words, concrete.

## Output

Table: idea | info | cost | score | verdict | why. DO items first by score. Say how many were listed, how many DO.

## Limits

The regex finds wording, not importance; a good idea with no marker word is missed. The scores are the model's judgement, not measured.
