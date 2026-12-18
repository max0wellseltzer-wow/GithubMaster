---
type: facts
date: 2026-12-18T08:56:09Z
generated: { by: claude-code, at: 2026-12-18T08:56:09Z }
verified:
sources:
stale_after: 
---
# A one-call headless run should not write the prompt cache

claude -p with no CLAUDE_CODE_PROMPT_CACHE_TTL writes a 1-hour cache (2x input); a call that is never resumed never reads it. DISABLE_PROMPT_CACHING=1 for a lone tool-less call: input billed 1x. Seen 2026-12-18 (cacheCreationEphemeral1hInputTokens 1121 on a 'Reply OK' probe).
