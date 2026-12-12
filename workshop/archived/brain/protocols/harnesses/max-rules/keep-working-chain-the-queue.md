---
name: Keep Working Chain The Queue
purpose: max-rules
when: When Max says \don't stop\, \finish everything\, or the queue is gated on a long job, chain the gated steps to start…
source: C:/Autotrade/claude_components/memory/keep-working-chain-the-queue.md
---
---
name: keep-working-chain-the-queue
description: "When Max says \"don't stop\", \"finish everything\", or the queue is gated on a long job, chain the gated steps to start automatically and keep building useful code meanwhile"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f562dc10-7c7b-4c98-974e-28ac25ac02e7
  modified: 2026-10-11T11:15:11.683Z
---

On 2026-10-11 Max said repeatedly: "are you done with your tasks? if not do not stop the work", "move the que around so you can still finish when the build is done processing", "you have so much more work to do ... there is useful code to make now", and that underestimating how long the turn must run "sickens" him.

**Why:** he wants one long run that finishes everything, not status messages that wait on a long job. Idle waiting and "still running" replies read as stopping.

**How to apply:** (1) put steps that wait on a long job into one background chain that starts by itself (`tools/nightly.py --after-build` behind an `until ls receipts/...` waiter) so nothing needs me to wake up; (2) meanwhile build the next most useful, testable code with planted-bug proof, commit and push each piece; (3) do not report "waiting" as a result, report what was built; (4) never underestimate duration, say "estimate" with the basis; (5) scan the conversation for more ideas when the queue looks empty. Related: [[stop-means-stop-spending]], [[no-repeat-questions]], [[screener-fast-pipeline-2026-10-11]].
