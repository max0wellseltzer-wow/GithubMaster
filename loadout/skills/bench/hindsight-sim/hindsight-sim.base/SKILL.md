---
name: hindsight-sim
description: Replays this machine's past tool calls through proposed hooks to show what each would have stopped or saved. Use before adding or changing a hook, or asked 'what would this hook have saved'. No tokens; reads only.
---

# Hindsight sim

Asks each hook, about every tool call in this machine's past transcripts, what it would have done: which output it
would have replaced, how many bytes it would have kept out, and which calls it would have refused. Nothing runs
again and no session starts.

## Cost

None. It reads transcripts on this machine and prints a table. The newest N transcripts, or all of them without N.

## Steps

1. Run it on the newest 20 transcripts first (quick), then on all of them if the first run is useful:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --hindsight 20
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --hindsight
   ```
2. Read the header: how many transcripts and tool calls were asked again, and how many shell and read bytes they came to.
3. Read each hook's row: outputs replaced, bytes kept out, the share of all shell and read bytes, tokens kept out,
   and calls refused. A row of zeros means that hook would have changed nothing on this machine.
4. A hook with a large count here but a zero in a session test is an answer to ask about, not a fact: say which.
5. The transcripts stay on this machine. Quote counts, not command text.

## Report

```
TRANSCRIPTS: <n>, tool calls asked again: <n>
HOOK:        <name>: replaced <n>, kept out <bytes> (<pct>% of shell and read), refused <n>
ZERO:        <hooks with no effect here>
NOTE:        hindsight counts what the hook would have done, not what a session would have saved
```

## Rules

- Zero tokens is true; zero effect is not implied by a small count. Say which.
- Do not read or copy transcript contents into the report.

## When

Replay this machine's past tool calls through the proposed hooks, to see what each hook would have replaced, kept out or refused, with zero tokens and no session. Use before adding or changing a hook, to show its effect on real past work, or when asked what a hook would have saved. Reads transcripts only.
