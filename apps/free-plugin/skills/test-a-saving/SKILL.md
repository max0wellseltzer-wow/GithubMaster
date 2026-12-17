---
name: test-a-saving
description: "Checks whether a tip, prompt style, habit or setting really saves usage or improves answers, by comparing against normal variation, counting its own cost, and refusing to trust the user's or the assistant's first impression. Use when the user asks 'does this actually save tokens'."
---

# Test a saving

A tip, its author, or the chat that just tried it will report the saving it hoped for. The one making a claim must not be the one who scores it.

## Grades (one per claim)

- BILLED: read from the plan's usage display (Free may have no exact display: then say "no display" and estimate from reply length, which caps the grade at PATTERN) or token counts, with totals that add up.
- REPLAYED: the same task re-run in a separate fresh chat, saving reproduced.
- PATTERN: one run or one task. Name the test that would decide it.
- AUTHOR'S NUMBER: someone's own "about 40% fewer". The weakest grade.

A conclusion takes the weakest grade among its inputs.

## Two gates, in order

**Gate 1: is the saving real?**
1. Measure the noise floor first: run the same task the same way (without the tip) at least 2 times, in fresh chats (reruns cost usage; 2 is the minimum, more is better). Differences between those runs are what luck alone produces. A saving counts only if it clearly beats that spread.
2. Plant a tripwire before the experiment: something of known size the measure must detect (a hard reply-length cap, a fact only the new method can carry, a deliberately wrong number). If the tripwire is not detected, the experiment is void whatever it shows.

**Gate 2: is it already known?** Name the lever by its standard name (prompt caching, context summarising, shorter outputs, model choice) and check whether it is already documented before calling it your discovery. Report KNOWN, KNOWN-REMEASURED (your numbers on your setup, still useful), or NEW-TO-SEARCH.

## Then the checks

- **Net:** subtract the tip's own load: the text of a skill or instruction is paid on every message.
- **Where:** which part moved: your input, the pasted context, or the reply length?
- **Horizon:** one chat, two chats, many? State the break-even point; a one-time setup cost may repay itself by the third chat.
- **Ruin:** did right answers survive? A terse style that drops a needed warning is ruined.
- **Result bin:** SAVES, COSTS, TIE, VOID or UNDERPOWERED. "It costs more" and "it is a tie" are results, filed with the same weight.

## Where to look

Under-studied places with cheap tests: the point where a chat is restarted, a long reply cut short, a summary replacing a long history. Push a setting until it breaks (the paste size where re-sending starts costing, the summary length where answers get worse) and study the break.

## Weak point

Every result assumes that the numbers you can see match what the plan actually charges. Until you compare a fixed task against the plan's own usage display (if Free shows none, estimate from reply length), say that the figures are estimates.

## One line

Plant the truth before measuring, let someone else score it, beat the noise before claiming, look up the name before saying new, count the load and the horizon, and file every failed saving as proudly as a kept one.

Adapted from GithubMaster harness discover/usage-discovery.md
