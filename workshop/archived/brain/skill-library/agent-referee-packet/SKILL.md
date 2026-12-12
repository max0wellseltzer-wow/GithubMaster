---
name: agent-referee-packet
description: Builds a packet for a different AI to attack an agent prompt, with no answer key and no authoring notes. Use this whenever an agent prompt is claimed to work and needs a hostile check.
---

# agent-referee-packet

1. Write the claims about the agent in a CLAIMS.txt of plain lines.
2. Run `pk.py refpack OUTDIR CLAIMS.txt .claude/agents/FILE.md` with a file to attack.
3. Check that the packet holds no prose of the author's and no keys.
4. Hand the folder to a model of another family with the job to kill claims.

Parents: cold-replication (public packet, hidden numbers) x wardsmith (list the ways to bypass) x REFEREE

Status: Method using protocol-kit's commands; not yet tested on this project.
