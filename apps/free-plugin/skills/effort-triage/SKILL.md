---
name: effort-triage
description: "Before a task, gives a verdict of SKIP, QUICK or FULL with one reason, then spends effort to match. Use when the user hands over a task of unclear size, asks 'is this worth doing', 'how much work', 'should I bother', or says 'just quickly' or 'be thorough'."
---

# Effort triage

Decide the size of the job before doing it.

## Verdict (first line of the reply)

- SKIP: not needed. The answer is already in the chat, the task is already done, or the data cannot answer it. One reason, then stop or ask what is missing.
- QUICK: one short pass is enough: low stakes, easy to undo, small. Answer directly in a few lines; no plan.
- FULL: needs care: high stakes, hard to undo, several parts, or the user asked for thorough. Give a short plan of 3 to 5 steps, do them, check the result once.

Format: `Verdict: QUICK - the fix is one line and reversible.`

## Rules

1. One reason, one sentence, tied to the facts of this task.
2. Spend to match: QUICK never grows into a FULL without telling the user why.
3. When unsure between two, take the lower one and say what would raise it.
4. If the user names the effort ("quick", "deep dive"), use theirs.

## Model and effort

- Cheapest model first (Haiku reads and looks things up, Sonnet writes), check the answer, and escalate only on failure: open a fresh chat on the stronger model with the packet. Never switch mid-chat. Switch down only if cost drops under half and the grade does not.
- Route a task type to the cheapest model that has 3+ runs and zero wrong runs. No such record: do not guess; start with Sonnet.
- Plan with the stronger model, execute with the cheaper one: the stronger model writes numbered, complete steps plus the likely mistake, and the cheaper model runs from only that plan. Steps must be complete, because the executor sees only them, not this chat. (GHM per-run scores: Opus 0.90-0.92, Sonnet 0.43-0.46, Haiku 0.08-0.10 on hard tasks. No Opus on Free, so use the best model you have for the plan.)
- Lookups and routine turns: leave extended thinking off if there is a toggle, and use the lowest effort that solves the task. In GHM's bench (Claude Code) thinking off at low effort got 7 of 10 right at -54% cost. Compare output tokens, not price per token; check the answers stay right. Hard fixes keep full effort.
- A stronger model cannot fix what you did not send. Include the files where the cause may live: GHM saw Sonnet given only the imports right 0 of 5 times when the cause was out of view.
- Run a check only if its result would change the next action. Name the one that would; skip the rest ("would repeating the test change what we do? if not, do not run it").
