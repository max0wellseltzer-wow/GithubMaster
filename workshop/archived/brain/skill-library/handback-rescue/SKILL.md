---
name: handback-rescue
description: Recover a subagent's final report when its report file was never written - stream the session transcript .jsonl (100+ MB is fine, line by line) plus the sibling subagents/agent-ID.jsonl, collect every hand-back for that agent id (the agent-message frame in the parent, the SubagentHandback tool_use in the subagent's own transcript), keep the longest, strip the harness indent and preamble, mask key-shaped strings and save it. Use this whenever a subagent says it could not write its report, a hand-back scrolled away or was compacted, Max asks what agent X reported, or you need a past subagent's report as a file to diff or replay.
---
# handback-rescue

## The problem
On 2026-10-16 this session lost three subagent reports (the Write tool refused, or the hand-back was compacted out of
context) and rescued each one by hand: grep the 18 MB parent transcript for the agent id, find the
`<agent-message from="ID">` frame, cut after "The report follows:", remove the two-space indent the harness adds to
every report line. Done by hand it is slow, it risks printing whatever else sits on those lines, and a 100 MB
transcript cannot be opened in one read.

## Procedure
1. `list` the transcript (or the session folder) to see which agent ids have a hand-back and how long each is.
2. `get --agent ID --out FILE`: the tool streams the parent .jsonl and `<session>/subagents/agent-ID.jsonl`, json-parses
   only the lines that contain the id, and keeps the longest candidate.
3. Read the saved file, not the terminal. Key-shaped strings are masked as `<REDACTED>` in everything printed and
   saved; the count is in the FOUND line. Lower-case hex (shas, agent and session ids) is kept.
4. Before relaying the report's numbers to Max, replay them (report-replay).

## Tool
```
python handback_rescue.py list C:\Users\Max\.claude\projects\C--Users-Max\<session>.jsonl
  a0941010efaf19297   5736 chars   <session>.jsonl:6231 agent-message
  23 agent(s) with a hand-back
python handback_rescue.py get <session>.jsonl --agent a0941010efaf19297 --out rescued.md [--preview 5]
  FOUND a0941010efaf19297: 5736 chars, 49 lines, from <session>.jsonl:6231 agent-message, 0 key-shaped string(s) redacted
python handback_rescue.py list C:\Users\Max\.claude\projects\C--Users-Max\<session>     # the folder: subagents' own hand-backs
python handback_rescue.py --selftest                                                    # 14 PASS lines
```
Exit 0 found, 1 no hand-back for that id, 2 bad arguments. Real run 2026-10-16 on this session's 18 MB transcript:
23 agents listed; `get` took 2.3 s and saved a 49-line report identical to the one the parent received.

## Proof
Selftest 14/14 (longest wins, indent stripped, sk- and mixed-token masking, hex kept, agent filter with two frames on
one line, sibling subagent file found, SubagentHandback tool_use read, exit codes, nothing key-shaped printed or
saved). Planted 6, caught 6 (`_work/p_handback.json`).

## Provenance
skill-foundry dry run 2026-10-16: `handback-rescue: PASSES ALL GATES (dry run - nothing created)` (top finder hit
subagent-preamble norm 0.20; re-gated after transcript-grep landed: top hit transcript-grep norm 0.27, still passes).
transcript-grep finds and masks matching lines; this tool reassembles one agent's whole report, picks the longest
copy, strips the harness frame and saves it. Source [REAL: BUILD_SPEC3.md M_plans_meta item 3; unbuilt/UNNAMED_FOUND.md
item 7 "handback-to-file"; this session's three hand rescues].

Pairs with transcript-grep, report-replay, receipt-report and session-ledger.
