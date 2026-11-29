---
name: Peer Sessions Coordinate Silently
purpose: max-rules
when: Max 2026-10-20 - Claude sessions coordinate directly via SendMessage (lanes, landing order, shared files) and do NOT…
source: C:/Autotrade/claude_components/memory/peer-sessions-coordinate-silently.md
---
---
name: peer-sessions-coordinate-silently
description: "Max 2026-10-20 - Claude sessions coordinate directly via SendMessage (lanes, landing order, shared files) and do NOT relay that chatter to him; report only results and his decisions"
metadata:
  node_type: memory
  type: feedback
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-20T07:14:56.394Z
---

Max, 2026-10-20 (02:00, while two sessions worked on PLAN.md): "do not relay your communications just make full use of them with eachother".

**Why:** He wants the sessions to do the coordinating so he doesn't have to read it. Relayed peer messages are noise to him; what he wants is results, numbers, and the decisions only he can make.

**How to apply:**
- Talk to the peer with SendMessage, replying to its `from=` address.
- Agree lanes by file and repo, a landing order for any repo you both touch, and quiet windows for heavy jobs.
- Land a shared tests.json in ONE push together with every test file it names; otherwise the pushed repo fails its own registration step.
- Never run tools/plant.py while a peer's check runs on the same repo, because plants edit source files for seconds at a time.
- To Max, report only:
  - what landed, with SHAs;
  - what was found, with numbers;
  - what needs his call.
- Related: [[working-with-max]], [[claude-mailbox]], [[keep-working-chain-the-queue]].
