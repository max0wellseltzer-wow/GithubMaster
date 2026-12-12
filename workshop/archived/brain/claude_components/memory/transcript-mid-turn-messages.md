---
name: transcript-mid-turn-messages
description: "Max's mid-turn messages live in transcripts as attachment entries of type queued_command, not as user messages; read both or miss over half his words"
metadata:
  node_type: memory
  type: reference
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-18T03:30:14.939Z
---

In `~/.claude/projects/C--Autotrade/*.jsonl`, a message Max sends while Claude is working is stored as
`{"type": "attachment", "attachment": {"type": "queued_command", "prompt": "<his text>", "commandMode": "prompt",
"timestamp": ...}}`, not as a `type: user` entry. On 2026-10-18 counting both raised his message total from 184 to 405
across 13 transcripts.

**Why:** a quote check and the MAX_PROMPTS archive both missed every mid-turn message ("Is the following plan ready to
be executed?", "what else ... quietly weaken ...") until this was found.

**How to apply:** any tool that reads Max's words from transcripts (archive-max-prompts, quote checks,
`plans/plan_proof.py --collect` on wip/pc/plan-ready-2026-10-17) reads both entry kinds. Pasted documents inside his
messages are his paste, not his typed words: a quote that appears only inside a pasted plan is secondhand. Related:
[[archive-max-prompts]], [[no-silent-limits-in-goals]].
