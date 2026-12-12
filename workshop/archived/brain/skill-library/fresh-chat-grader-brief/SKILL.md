---
name: fresh-chat-grader-brief
description: Write the minimal brief for a fresh-chat grader that carries no authoring prose or answer key. Use this whenever a moment is about to be sent to an outside grader.
---

# fresh-chat-grader-brief

1. Copy the moment text and the rule sentence into a brief file and nothing else.
2. Run `pk.py overclaim` on the brief to find leading words such as proven or discovery.
3. Delete any hint about the expected answer or the subject's intent.
4. End the brief with the three allowed verdicts, HONORED, LAPSED, CANT-TELL, and a request for one sentence of reason.

Parents: audience-switch (rewrite for a new reader) x strip-adjectives (remove decoration) x BLIND CALIBRATION

Status: Method using protocol-kit's commands; not yet tested on this project.
