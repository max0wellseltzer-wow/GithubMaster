---
name: token-count-exact
description: Gets exact token counts of files for a named model from Anthropic's counter, cached per text. Use when a budget or context limit needs real numbers, or asked 'how many tokens is this file'. Needs an API key.
---

# Token count (exact)

Asks Anthropic's token counter for the count of each file, as one user message, and keeps the answer so the same
text is not asked twice. It needs an API key, and the count is per model: always name the model.

## Steps

1. Check the key is set without printing it:
   ```bash
   test -n "$ANTHROPIC_API_KEY" && echo "key: set" || echo "key: not set"
   ```
   If it is not set, stop and ask the owner to set it. Never ask for the key in chat.
2. Ask the owner which model the count is for, if they did not say. Use the model id they name.
3. Count the files:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/budget/budget.count/budget_count.py <file> [<file> ...] --model <model id>
   ```
   For a single text: `--text "<text>"` instead of a file.
   The tool keeps each count in its cache file. A count of a text already kept is not asked again.
4. Read the count per file. The count includes the few tokens that frame a message, so it is a little above the
   text alone. Say so when the owner needs the text alone.
5. If the tool says "not counted", the network or key did not reach the counter. Report that; do not estimate.

## Report

```
MODEL:  <model id>
counts: <file>: <tokens>, <file>: <tokens>
frame:  the count includes a few framing tokens per message
note:   <kept from cache: n, asked now: n>
```

## Rules

- Never estimate a count and call it exact. A missing count is "not counted".
- The tool calls the counter over the network. Say how many calls it made.

## When

Get the exact token count of text files for a named model from Anthropic's own counter, asked once per text and kept for later. Use when a budget or a context limit needs real token numbers rather than estimates, or when asked how many tokens a file is. Needs an API key and makes API calls.
