---
name: not-in-context
description: Answers from notes only by quoting a line, else says NOT IN CONTEXT after fixed searches. Use when a fact may be missing, a quote is asked for, or a half-matching line must not be stretched.
---

# Not in context

The rule: quote the line you rely on, or say NOT IN CONTEXT. Never answer from memory of the topic.

## Steps

1. Find candidate lines with the key term and its number:
   ```bash
   grep -n -i "<key term>" <file or folder>/*
   ```
2. If one line answers the question in full, quote it with its file and line number. Stop.
3. If a line only half-answers (a range, a bound, an older value, a different quantity), go to step 4.
4. Climb the ladder, in this order, and stop at the first step that answers:
   1. Rerun a focused context with a bigger budget (see `focus-pack-one`, `--budget 2500`).
   2. Read the section that the outline names for the line you found (see `outline-read`).
   3. Grep the key number or term again and read only the hit lines, with a few lines around them.
   4. Answer NOT IN CONTEXT and list what you searched.
5. Never fill the gap from memory, from a guess, or from a line that is about something else.

## Report

```
ANSWER:   <the value, or NOT IN CONTEXT>
quote:    "<the line>" (<file>:<line>)
climbed:  <the ladder steps you ran>
searched: <for NOT IN CONTEXT: every term and file>
```

## Rules

- A quote must be verbatim. Copy it; do not tidy it.
- A range or an older value is not the answer to the question as asked: say what it is, then climb.
- Two passages that disagree: follow `current-version-resolver`.

## When

Answer a question from notes, docs or a memory file only by quoting a line from it, and when no line holds the answer say NOT IN CONTEXT after a fixed ladder of searches. Use when a fact may be missing from the text, when a quote is asked for, or when a half-matching line must not be stretched into an answer.
