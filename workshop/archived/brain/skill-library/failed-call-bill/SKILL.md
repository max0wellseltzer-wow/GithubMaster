---
name: failed-call-bill
description: Count failed tool calls by tool and by kind of failure, across recent transcripts, totals only. Use to find which repeated failures are worth fixing at the source.
---

# failed-call-bill

`python -I -B scripts/fails.py [DAYS=7] [DIR]`.

Parents: Token board's Failed calls line x scar-to-rule

Status: Tool: its selftest passes; its usefulness here is not yet measured.
