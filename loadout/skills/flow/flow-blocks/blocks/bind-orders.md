---
name: bind-orders
kind: think
does: Find for each order the code that holds it here, or say it is only words.
in: ORDERS.json
out: HOLDERS.json, LAWS.md
skill: source-labels, do-not-reopen-lookup
gate: works law_compiler bound
cost: 4
---
Orders: {dir}/ORDERS.json. The gate said: {last}.

For each, search this repo (`git grep -niE "<words>"`; in GithubMaster also CONSTITUTION.md, which names the holders, and `lookGHM.py what <piece>`) for what
makes it happen here. {dir}/HOLDERS.json, a row each: {"id", "strength", "file", "name", "how"}, and for `built` and `checked` also "run" and "shows": a command that puts the order
to that code and what it prints (it is run again with the file taken away, where it must not show it), where strength is `refused` (a hook or gate that is switched
on here says no; a PreToolUse hook also brings "act": {"tool_name", "tool_input"}, which is played to it), `built` (the only path does it this way), `checked`
(a test fails afterwards) or `told` (text in a page), and `how` says what part of the order is not held; or {"id", "strength": "words", "why": "<why no code holds it, or what could>"}.
Do not flatter the protocol: `words` is the honest answer for most matters of taste, and the best next piece to build is usually among them.
