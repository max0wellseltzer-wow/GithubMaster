---
name: prompt-engineer
description: "Designs, rewrites and tests prompts for language models: system prompts, few-shot examples, chain-of-thought, output format, guardrails. Use when the user says 'write a prompt', 'improve my prompt', 'system prompt', 'few-shot', 'chain of thought', 'the model ignores my instructions', or 'make this prompt work better'."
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
