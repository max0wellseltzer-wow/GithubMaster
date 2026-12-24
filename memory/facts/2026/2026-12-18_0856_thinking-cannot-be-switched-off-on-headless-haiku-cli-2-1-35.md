---
type: facts
date: 2026-12-18T08:56:09Z
generated: { by: claude-code, at: 2026-12-18T08:56:09Z }
verified:
sources:
stale_after: 
---
# Thinking cannot be switched off on headless haiku (CLI 2.1.352)

Probe 2026-12-18, claude -p --model haiku, a code task, 3 samples each: CLAUDE_CODE_DISABLE_THINKING=1 mean 1995 thinking tokens, nothing set 1727, a system-prompt 'do not deliberate' 1638; single probes of MAX_THINKING_TOKENS=0, --effort low, --settings alwaysThinkingEnabled=false also 1387-1947. Thinking was 70-85% of output tokens. So 'no thinking' in stacks (p4, x22 think-off presets) does not cut thinking on this model; read their savings as coming from elsewhere. Script: /tmp/bb/thinkprobe2.sh, copied to workshop/research/2026-12-18_burst-control/.
