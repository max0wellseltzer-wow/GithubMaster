---
type: procedures
date: 2026-12-18T20:55:32Z
generated: { by: claude-code, at: 2026-12-18T20:55:32Z }
verified:
sources:
stale_after: 
---
# Coordinating sessions from a cloud session: what works

2026-12-18 merge queue. A cloud session has no send_message and list_sessions shows only sessions it started. What works: (1) session ids are in PR bodies and in commit trailers (Claude-Session:), and mcp get_session <id> reads any of Max's sessions: status, 'Waiting on permission', checkout_commits vs the PR head (unpushed commits). (2) Reach a session by a PR comment; it only sees it if subscribed. (3) One board issue the coordinator rewrites each check-in (issue 467 that day). (4) Check each PR's base: a stacked PR (464 on 448's branch) looks like INSIDE in queue_status --spent. (5) Permission cards cannot be cleared from here; list the session titles for Max. (6) Each subscribe_pr_activity call returns ~1.5k tokens of rules: subscribe to few. (7) Branches with no open PR can hold unmerged work (85 that day): audit them.
