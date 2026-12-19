---
name: focus-pack-one
description: Build the small verbatim context for one question from a big folder of notes or docs, within a token budget, and answer from it alone. Use when a single question must be answered from a large memory or documentation folder without loading all of it.
---

# Focus pack (one)

Picks the sections of a folder that best match one question, verbatim, and writes them to one file. Answer from
that file. For a list of questions, use `focus-pack-batch`.

## Steps

1. Get the focus script into a scratch folder (not the repo). Use step 1 of `focus-pack-batch`; it copies the
   script out of the longrun page.
2. Build the context. Put the question in quotes:
   ```bash
   python3 -S -B <scratch>/focus/focus.py <folder or files> -q "<the question>" --budget 1000 --out <scratch>/ctx.md
   ```
3. Read `<scratch>/ctx.md`. It holds the best sections, verbatim, and sometimes a correction line
   ("old -> new") that names a newer value.
4. Answer from it. Quote the line you use with its file and section. If the answer is not there, rerun once with
   `--budget 2500`. If it is still not there, use `not-in-context`.

## Report

```
QUESTION: <the question>
budget:   <tokens> (about), <sections> sections
answer:   <the answer>
quote:    "<line>" (<file>, <section>)
```

## Rules

- One context per question. Do not paste the whole folder beside it.
- Never fill a gap from memory. If the context does not hold it, say NOT IN CONTEXT.
