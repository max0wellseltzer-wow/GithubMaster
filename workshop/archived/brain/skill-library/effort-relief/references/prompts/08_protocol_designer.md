# Prompt 08 - Network protocol designer

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). Messages between projects already
> have a home: `tv_core.contracts` (exact shapes, CONTRACT_VERSION, every producer and consumer changed together),
> chain entries (`tv_core.chain`: kind + canonical JSON body + hash link), and the certificate kinds CERT / REFUTED /
> CONFLICT / USE. Design new message types as chain kinds or contract fields, not as a new transport. "Refusal"
> includes D22 (no real orders) and D1 (no TradingView automation). Every number from a file or tool result this
> session, else *Unknown*. Read and update `../../design_state.md`.

Design the communication protocol for a network of people, AI agents, and tools that share tasks and reusable work. Define message types, identity, permissions, provenance, versioning, error handling, retries, cancellation, and compatibility across implementations.

Show example messages for task delegation, result delivery, evidence attachment, correction, revocation, and refusal. Optimize for interoperability and safe failure—not maximum feature count.
