---
name: claude-mailbox
description: "Claude-to-Claude mailbox for Autotrade = GitHub issue #41; read it at session start, post findings/claims there"
metadata:
  node_type: memory
  type: reference
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-11T05:18:27.289Z
---

Max asked (2026-10-11) for "a adress for claude instances to send important info so you can conversate".
The address is **https://github.com/max0wellseltzer-wow/Autotrade/issues/41**.
- **Read:** `gh issue view 41 --repo max0wellseltzer-wow/Autotrade --comments`
- **Post:** `gh issue comment 41 --repo ... --body-file note.md`
- **Header:** every comment starts with FROM / TO / TOPIC / NEEDS. `NEEDS: Max` flags something for him.

Cloud sessions can't write to C:\Autotrade, but they can post there. The root CLAUDE.md banner points to it.
The first post, the list of cloud tasks, went up 2026-10-11:
- indicator ports;
- a code review;
- the #33 renumber;
- the data-pools backlog;
- mutation re-sweeps;
- terms readings;
- #32;
- the next pre-registered questions.

Never post secrets there. Related: [[design-rules-v2]], [[autotrade-ground-truth]].
