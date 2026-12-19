---
type: facts
date: 2026-12-18T11:41:05Z
generated: { by: claude-code, at: 2026-12-18T11:41:05Z }
verified:
sources:
stale_after: 
replaces: memory/facts/2026/2026-12-18_0856_a-one-call-headless-run-should-not-write-the-prompt-cache.md
---
# Prompt cache on headless calls: 5-minute unless lone AND unrepeated

Measured 2026-12-18, haiku, Reply OK, no tools, default system prompt, 3.5k input tokens, CLI 2.1.352. Cold 1-hour write, the default: 0.000573 USD. Cold 5-minute write: 0.000361 USD. DISABLE_PROMPT_CACHING=1: 0.000348 USD. The same call repeated within the TTL: 0.000037 USD, reads 3478 tokens and writes 0. So: 1. A second call with the same prefix DOES read the first one's cache, even a call made with another TTL setting; the older note's never-reads-it holds only for a prefix nobody repeats. 2. No cache beats a 5-minute cache by 3 percent on a lone call and loses by 89 percent on every repeat: disable caching only where the prefix is tiny or unique per call, as in leanp --oneshot with its 80-token system prompt. 3. Never leave the 1-hour default on a headless run: 5m is 37 percent cheaper cold. fixtests.py and recall_probe.py had it; fixed. 4. Supports cache warming for parallel same-prefix runs, handoff idea 3: one warm call, then N read at 0.1x.
