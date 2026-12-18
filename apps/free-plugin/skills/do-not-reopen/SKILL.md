---
name: do-not-reopen
description: "Keeps and checks a list of killed and settled ideas with the evidence and the new object needed to reopen each. Use when the user says 'we already tried that', 'why did we drop', 'should we revisit', 'kill this idea', or before building something that may repeat a dead idea."
---

# Do not reopen

Dead ideas get rebuilt when nobody remembers why they died. Keep a list; check it before building.

## Entry format (one block per idea)

```
IDEA: <few words>
STATUS: KILLED | SEALED (settled, decided)
WHY: <the evidence that killed it: a number, a test, a quote, a date>
REOPEN ONLY IF: <a named new object>
```

A reopening condition must name a new object: a new measurement, a new tool or feature, a new constraint, a new source. "When there is time" is not one. Sentiment, time passing and the wish for a different answer do not meet a reopening condition.

## Steps

1. Keeping the list: the user pastes or uploads it, or you write it in the chat; ask them to save the text in a Project file, since this chat will not remember it.
2. Before building or proposing: pick 2-4 key words of the new idea, scan the list for them, and show the nearest dead idea with its WHY and REOPEN line, even when it is only close.
3. Decide in one sentence: does the new proposal name the new object? Quote it. If yes, mark the entry REOPENED with the object and date. If no, say it stays closed and offer the nearest live alternative.
4. When an idea dies in the chat, write its block at once, with the evidence from the chat; no evidence means it is "paused", not killed.

## Rules

- Never kill an idea without evidence you can quote.
- Never delete an entry; set REOPENED and keep its history.
- Do not argue the old verdict again; only check whether the new object exists.
