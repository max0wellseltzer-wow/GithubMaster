---
type: facts
date: 2026-12-24T00:04:44Z
generated: { by: claude-code, at: 2026-12-24T00:04:44Z }
verified:
sources:
  - session 82dcc524, scratch/cost-lazy.log and scratch/cost-33.log
stale_after: 
---
# Headless --append-system-prompt makes the whole first call uncached

Measured 2026-12-23 (apps/free-plugin/bench_cost.py, sonnet, one-question chat, 3 runs): no extra prompt 26.7k tokens in, 11.3k not cached, $0.048; the same chat with one memory line passed by --append-system-prompt 26.3k in, 26.3k not cached, $0.106. An arm that stands in for saved memory or instructions this way pays about twice on short chats for a reason the app does not have (the app caches its system prompt). Compare such an arm only against a base that appends a same-length neutral text, or measure the app itself.
