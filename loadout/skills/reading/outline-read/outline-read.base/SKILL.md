---
name: outline-read
description: Reads a big file by its outline, then only the needed line range. Use before reading a long source file, log or doc in full, or asked 'what is in this big file'.
---

# Outline read

A whole read of a big file stays in the context and is paid again on every later turn. Read the outline first,
then only the lines you need.

## Steps

1. Print the outline of the file:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/shrink/trim/trim.shell/read_outline.py <file>
   ```
   Each line is a line range, a kind (`def`, `class`, a heading) and its name, with a short gist.
2. Pick the range or ranges that answer the question. Prefer the smallest one.
3. Read only those lines. Give the file reader a start line and a line count, or print the range:
   ```bash
   sed -n '<start>,<end>p' <file>
   ```
4. If the answer is not in those lines, pick the next range from the outline. Do not read the file from the top.
5. If the outline prints no lines, the file has no classes, functions or headings. Read it in line ranges from the top, or whole only if it is short.

## Report

```
FILE:    <path> (<lines> lines)
outline: <n> items
read:    <start>-<end> <name> - <why this range>
answer:  <what the lines say>
```

## Rules

- One outline, then ranges. Never a second whole read of a file already read.
- Quote the line numbers you read from. A claim about a part you did not read is a guess: say so.

## When

Read a big file by its outline first (every class, function and heading with its line range), then read only the line range that answers the question. Use before reading a long source file, log, doc or notes file in full, or when asked what is in a big file.
