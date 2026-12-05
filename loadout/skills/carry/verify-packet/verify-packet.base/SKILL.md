---
name: verify-packet
description: Check that a saved state packet still matches the repo - every line is made again from its source, and a stale or planted line is refused. Use before a new session trusts a packet, after a long gap, or when a packet looks wrong. Reads only.
---

# Verify packet

A packet is only as good as its last write. Before a new session trusts it, each of its lines is made again from the
repo and the transcript as they are now. A line that does not match is refused, so no stale fact goes forward.

## Steps

1. Run the check from the repo root. It gives the verdict on the packet saved now:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/packet/packet.receipts/packet_receipts.py check .
   ```
2. Read the result. A refused line is a packet line the repo no longer agrees with. A passing check means every line
   was made again the same way.
3. If it prints "no packet, or no receipt note", there is nothing to verify. Say so; do not write a packet by hand.
4. Give the report in this shape:

```
VERIFY PACKET
packet:   <saved | none>
verdict:  OK | REFUSED <count of lines>
refused:  <each refused line, with what the repo says now, or none>
trust:    <yes | no, and what to re-check>
```

## Rules

- Read only. A refused line is never patched by hand; the next Stop rewrites the packet.
- A check that cannot run is not a pass. Say it did not run.
