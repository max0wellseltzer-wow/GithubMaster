---
name: open-queue-pointer
description: "Where Autotrade's open queue lives (updated 2026-10-16) - every mergeable branch is landed; open items are listed here with their owners; the 7 skill merges wait on the intraday run"
metadata:
  node_type: memory
  type: project
  originSessionId: 4443f5bc-3467-49bf-bde7-783800f0d15c
  modified: 2026-10-16T06:27:41.486Z
---

State on 2026-10-16 (root main 284452c and later; every project repo pushed, pointers ok, tree-status clean):
- LANDED 10-15/16: all mergeable branches (merge-all, D161-D165, context-v5 + PLAN_KERNEL + plan X18, GT34/35/37,
  GT44-core, tv-blend GT01/02/36, E81/E82 trackrec nulls, 85 mined skills + code-kaleidoscope). #41 posts
  6204389708 and 6207648850. Next free decision D166.
- RUNNING / WAITING: the intraday captures 5-6 + one 60-min live run (scratchpad intraday_runner.py, starts 14:05Z
  2026-10-16, then push tv-screener wip/pc/intraday-fixtures-2026-10-16 and post #41); the nightly catches up by ~Sat
  10-18 ([[nightly-capacity]]), then score screens forward.
- QUEUED (Max, 10-16): the 7 skill merges (scratchpad MERGE7_NOTES.md holds his verbatim ask, the reserved skills and
  max-88's conditions), to start only when the intraday run is done.
- FOUND, waiting for Max's word: tv-forward schedule.tick() check-then-append (E42 shape); tv-screener intraday/lab.py
  propose() stores caller evidence unchecked (E48 shape); stock_scan/condition_pnl still use the per-stock null (E81's
  flaw); great-brahmagupta archive tag points at 54932b7, branch at 5dec046 (re-tag before any delete); 2 skills with
  blind selftests (mem_gate, symmetry_break) and 118 weak ones (library mutation audit, 62% caught, archive file
  ~/.claude/skills_archive/2026-10-16_mutation_audit_library.txt); hooks built but not activated (precommit-bundle,
  finish-everything stop hook, subagent-preamble, night-shift-tripwire, judge guard is active).
- Old queues (SESSION_LEDGER_2026-10-12_max-a1.md, MERGE_PLAN_2026-10-12.md waves) are closed.

**Why:** Max, 2026-10-11: "make very sure you maintain and sustain the context ... so nothing qued or open ... is left
unfinished"; 2026-10-16: "clean up, verify, organize, touch up".
**How to apply:** at session start read #41's newest comments and this note; re-check each item against git before
acting (items may have moved). Related: [[archive-max-prompts]] [[take-max-literally]] [[design-rules-v3]]
