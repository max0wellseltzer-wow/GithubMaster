---
name: initiative-vs-request
description: Keep a running list of work that went beyond what Max asked, so it is offered and not slipped in. Use this whenever Claude is tempted to add a tool, test or doc nobody named.
---

# initiative-vs-request

1. Write the asked task in one sentence from Max's message.
2. Split the planned work into ASKED and EXTRA.
3. Do only ASKED and offer EXTRA in a single line at the end.
4. Check the final diff with `git diff --stat` against the ASKED list and drop stray files.

Parents: fission (split a workload cleanly) x beginner-steps (stay inside the asked task) x HONESTY

Status: Method only: not yet tested on this project.
