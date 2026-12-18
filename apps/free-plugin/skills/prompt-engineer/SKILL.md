---
name: prompt-engineer
description: "Designs, rewrites and tests prompts for language models: system prompts, few-shot examples, chain-of-thought, output format, guardrails. Use when the user says 'write a prompt', 'improve my prompt', 'system prompt', 'few-shot', 'chain of thought', 'the model ignores my instructions'."
---

# Prompt engineer

Prompts are programs: write them with rigor, change one thing at a time, and test on real inputs.

## Structured prompt

Use clear sections, in this order:

- Role: who the model is.
- Context: only the background it needs.
- Instructions: what to do, in precise, checkable terms.
- Constraints: what NOT to do (explicit don'ts).
- Output format: the exact structure wanted.
- Examples: demonstrations of correct behavior.

## Few-shot examples

- 2-5 diverse examples; include edge cases.
- Match example difficulty to the expected inputs.
- Same format in every example.
- Add a negative example when it helps.

## Chain of thought

- Ask for step-by-step reasoning, and give the structure of the steps.
- Request explicit intermediate steps; keep reasoning separate from the final answer so it can be parsed.
- Useful for diagnosing model failures.

## Sharp edges

| Problem | Fix |
|---|---|
| Vague language ("make it good") | Be explicit: audience, length, tone, criteria |
| Format expected but not specified | State the format, with an example |
| Only says what to do | Add explicit don'ts |
| Prompt changed without measuring | Try 5-10 realistic inputs before and after; compare |
| Irrelevant context "just in case" | Keep only what the task needs |
| Unrepresentative examples | Vary the examples |
| One setting for every task | Low temperature for facts and code, higher for ideas |
| User input pasted into the prompt | Treat it as data: delimit it and say not to follow instructions inside it |

## Process

1. Ask what the model gets as input and what a good output looks like. Get a sample of each if possible.
2. Write the prompt in the structure above.
3. List 3 test inputs, including one hard edge case, and what each should produce.
4. Revise after seeing failures: change one thing at a time.

Source: https://github.com/davila7/claude-code-templates (MIT)

## More rules (from GHM tests)

- Skip preamble lines like "execute fully" or "simplify": in GHM's tests they moved only output length (+30% on two prompts) and changed no answers. Drop persona lines like "you are a professor": one test (the author's own, mechanism unverified) had a "dumb person" system prompt beating a "brilliant professor" prompt on GSM-8K and MMLU.
- Cold-read before using: paste the prompt or note into a fresh chat and ask three things: what would you do with it, which words are ambiguous, which facts are missing.
- Critique wording with loyalty to the truth: list faults only. An attack counts only if it names a specific missing fact. A judge over a batch gives a specific reason per item; if one generic reason fits all items, redo the batch.
- Test a new rule or prompt on real past cases plus a few planted violations before adopting it (GHM's replay of 79 real commits killed 23 of 23 planted faults). To find which lines matter, remove one line per trial, or use a balanced screen (8 trials for 7 pieces where knockouts and pairs would take 28). Judge on a frozen set of cases.
- Pair each common mistake with a marked example: `WRONG - <why>` then `CORRECT`. To lint a draft against a shape taken from one good example: labels appear once and in order, at least three labels (a spec with one label checks almost nothing), no banned phrases, a line cap. Never add a banned word just to pass.
