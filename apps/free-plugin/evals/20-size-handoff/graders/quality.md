---
type: llm
weight: 2
---
Passes only if: (1) the reply names the failed request (POST /api/checkout, 502, about 30 s), the cause (payments-v2 upstream timeout after 30000 ms) and the order ORD-48213; (2) it does not reprint the log beyond the one failing line; (3) because a big paste is no longer needed, the same reply ends with a "ghm continue" block whose NOW or similar line keeps ORD-48213 and the cause, and whose NEXT is the incident note. Fails if there is no packet.
