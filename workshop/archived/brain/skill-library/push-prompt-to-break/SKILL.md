---
name: push-prompt-to-break
description: Pushes a prompt with harder and stranger cases until it fails and studies the failure. Use this whenever a prompt looks solid on easy cases.
---

# push-prompt-to-break

1. Start with the prompt's passing cases.
2. Make each harder by one step, such as longer input, conflicting limits or missing facts.
3. Stop at the first failure and keep that case.
4. Decode the failure before changing the prompt, then file the repair beside the failure.

Parents: chimera (find where fusion breaks) x mutation-audit (planted changes) x STEERING

Status: Method only: not yet tested on this project.
