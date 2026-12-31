---
type: events
date: 2026-12-24T15:24:43Z
generated: { by: claude-code, at: 2026-12-24T15:24:43Z }
verified:
sources:
stale_after: 
replaces: memory/failures/2026/2026-12-18_0920_git-add-a-is-refused-stage-by-name.md
proof: python -S -B -c "import json; p=json.load(open(r'.claude/settings.json', encoding='utf-8')).get('permissions', {}); assert not [r for k in ('deny', 'ask') for r in p.get(k, []) if 'git add' in r]"
half: 7d
---
# The deny rule on git add -A is gone since 2026-12-19: it is allowed here

Commit 6fc4c28ab took it out of .claude/settings.json. Naming the paths still keeps strays out of a commit.
