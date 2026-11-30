---
name: keep-going-latency
description: Timestamp every keep going, continue, proceed or MORE nudge in the transcripts, measure the idle gap since the assistant's last turn ended and classify what made it stop (waiting on an agent, asked a question, claimed done, blocked tool) then rank the stop reasons. Use this whenever Max asks why Claude keeps stopping, how often he has to say keep going, or which kind of stop costs him the most idle time. Pairs with chain-the-queue, prompt-genealogy and transcript-grep.
---

# keep-going-latency

Mined evidence: transform-fed-prompts found "keep going" in 14 of 157 archived prompts, and 7 of those came after Max had been away. Each nudge means the assistant stopped when Max wanted it to keep going. This tool measures how long each stop left the session idle and why it stopped, so the most expensive kind of stop can be fixed first.

## The tool (ships with this skill)

`nudge_latency.py` is pure stdlib and reuses prompt-genealogy's Max-prompt rule (`NOT_MAX`, `REMINDER`, `_text`). Selftest has 8 checks, including a planted 4-nudge session with known gaps and causes and a planted bad timestamp and broken JSON line.

```
python nudge_latency.py                         # every main-thread transcript under ~/.claude/projects
python nudge_latency.py DIR_OR_FILE --absence 30 --max-len 60 --list 20 --json
python nudge_latency.py --selftest
```

- **Nudge**: a real Max prompt that starts with keep going / continue / proceed / go on / carry on, or with an upper-case MORE. A prompt of at most `--max-len` characters that contains one of them also counts.
- **Idle gap**: the prompt time minus the end of the previous turn. The end comes from the `turn_duration` system record, or else the last assistant or tool-result record.
- **Stop reasons**, first match wins:
  1. blocked-tool: a denied or permission tool error.
  2. api-error: credits ran out, an overload or a rate limit.
  3. waiting-agent: an Agent/Task or background command launched with no notification yet, or the text says it is waiting.
  4. asked-question.
  5. claimed-done.
  6. said-continuing: "continuing unless you steer", yet the turn ended.
  7. other.

Real run, 2026-10-16, over all transcripts in 11 s: 83 nudges in 566 Max prompts, 14 of them after an absence of more than 30 minutes.

| Stop reason | Count | Median idle | Total idle |
|---|---|---|---|
| waiting-agent | 59 | 3.5 min | 1536 min |
| other | 9 | | 271 min |
| said-continuing | 5 | | 24 min |
| api-error | 4 | | 88 min |
| claimed-done | 3 | 206 min | 883 min |
| asked-question | 3 | | 9 min |
| blocked-tool | 0 | | 0 min |

Reading it:
- Ending a turn to wait on a background check or agent is the stop Max pays for most often. That points to chain-the-queue: keep working while the wait runs.
- claimed-done is rare, but each one cost hours because Max went away believing the work was finished.

## Uses and limits

- The stop reasons come from regexes over the last assistant text, so treat them as triage, not a verdict. Read the `--list` rows before acting on a class.
- The idle gap includes the time Max spent away for reasons of his own. "After an absence" marks the long gaps, which are not all caused by the stop.
- Sessions resumed from a copy are de-duplicated on (minute, text), as in prompt-genealogy. Subagent transcripts are skipped.
