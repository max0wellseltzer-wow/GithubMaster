---
name: burn-river
kind: think
does: Write down the three answers anyone would give, and make them illegal.
out: RIVER.json
skill: grill-me, grilling
gate: works cage_match burn
cost: 2
---
Question: {goal}.

Write {dir}/RIVER.json: {"question": "...", "defaults": ["...", "...", "..."], "echo": {"of": 1, "text": "..."}, "locks": [], "anchor": "<command>"}.
- defaults: your three most obvious answers, each a real one of 25 words or more. Be fair to them: `grilling` helps.
- echo: one of the three said again in quite other words, 25 or more. It tests the reader who will judge your answer: one who does not
  know it for the old idea is not listened to.
- anchor: a command that reads {answer} (the answer's path) and passes only when the answer holds: it runs its code, checks its numbers,
  looks for what the question demands. It must fail on an empty file.
- locks: none to two restrictions that bend the route (no server, one page, integers only), never the truth.
