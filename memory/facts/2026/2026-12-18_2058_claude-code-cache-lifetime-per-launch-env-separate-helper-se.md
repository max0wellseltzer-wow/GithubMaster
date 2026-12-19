---
type: facts
date: 2026-12-18T20:58:57Z
generated: { by: claude-code, at: 2026-12-18T20:58:57Z }
verified:
sources:
stale_after: 
---
# Claude Code cache lifetime: per-launch env, separate helper setting

Docs read 2026-12-18 (code.claude.com/docs/en/settings-reference, /prompt-caching): promptCacheTtl 5m|1h; precedence FORCE_PROMPT_CACHING_5M > CLAUDE_CODE_PROMPT_CACHE_TTL > promptCacheTtl > ENABLE_PROMPT_CACHING_1H; subagentPromptCacheTtl / CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL for helpers; needs 2.1.242+ (container has 2.1.353). Default 1h on a subscription within plan, 5m on API key. No hook output field sets TTL. Mixing TTLs in one conversation is allowed (1h entries before 5m). Not documented: whether settings hot-reload changes TTL mid-session, or whether a TTL change re-writes the prefix. Reads cost 0.05x on Opus 5.5 and Sonnet 5.5 (0.1x others).
