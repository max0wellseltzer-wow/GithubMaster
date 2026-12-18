---
type: working
date: 2026-12-15T00:00:00Z
generated: { by: claude-code, at: 2026-12-15T00:00:00Z }
verified:
sources:
stale_after:
---
# Review of the 2026-12-14 fold (items 39-41)

39 CONSTITUTION.md (b4801e24): two edits only. (a) new `checked heardGHM.py heard_articles` line under the holders rule; (b) practice-rows promise reworded "6 of 10" to "9 of 13". Tally line still "18 articles. 5 refused, 7 built, 6 checked" = 18; no rule added or removed. The "9 of 13" count was not re-derived here.
40 stacks: safe gained guard.injection (and guard.curlpipe in a5bb1922); max gained cut.ask, envdump.refuse, guard.curlpipe, secrets.write (vaccineGHM max: 8 of 9 payloads met no refusing hook). Every listed piece path exists. Defect: max (`stack full`, not safe) lacked guard.injection, the piece the vaccine finding produced; added. Receipts: injection has "no bench row (cost not measured)" in its docstring; the max guards cite vaccineGHM.
41 guard.injection: selftest OK. mutantsGHM: 13 survivors before. Real gap: tool_response as a list (the usual MCP shape) and JSON-list strings were untested; mutant "list branch returns None" crashed nothing in the selftest (survived), now killed by two new attack cases. Still surviving (constants and edge guards, not bugs): CAP 400000->400001, SPAN 8->9 and `<`->`<=`, 400 chunk size, depth +2, `and`->`or` at the JSON size test, scan() file/dir branches, return (),0 -> (),1, return [] -> None at depth cap.
