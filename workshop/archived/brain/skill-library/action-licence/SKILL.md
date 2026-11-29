---
name: action-licence
description: One answer to "may I do this now?" - a hybrid of approval-ledger (finds Max's answers in the transcripts that share the action's key words), intent-sorter (was his reply an order, a question, a yes with a limit or a condition?) and consent-scope (do his words cover exactly these targets?) - LICENSED, LIMITED, REFUSED, NOT-A-YES or NOT ON RECORD, with his words and the question they answered. Exit 0 only for LICENSED. Use this whenever a session is about to install a hook, delete or archive anything, edit a rule, push something Max must approve, or act on "Max approved X" from a summary, a peer or an earlier session; and when Max asks "did I okay that". Reads only. Pairs with decision-menu (ask him when it is not LICENSED).
---

# action-licence

## The problem
The three questions behind every action that needs Max's say-so - did he answer it, was the answer a yes or
a question, does it cover these exact targets - live in three skills. Asked one at a time they get skipped;
the usual failure is acting on a summary line that says he approved.

## Procedure
1. `python -I licence.py "<the action in a few words>" [--targets a b c] [--days 14] [--session ID]`.
   Use the words the question to Max would have used (the skill name, the task name, the branch).
2. LICENSED: act on what his words name, nothing wider. LIMITED: read the quoted reply and act only on the
   part it allows. REFUSED, NOT-A-YES, NOT ON RECORD: do not act; ask him with decision-menu.
3. A check of the right answer matters more than the verdict: if "he said" is not about this action, the
   key words matched the wrong row; rerun with sharper words.

## Proof
`--selftest` 12/12 PASS (key words drop stop words, half the key words needed, newest first, more key words
beat newer, plain yes -> LICENSED, scope OVER -> LIMITED, yes but -> LIMITED, no -> REFUSED, question ->
NOT-A-YES, nothing -> NOT ON RECORD, the three sibling scripts present, intent-sorter reachable). Live
2026-10-27: "Alpha Vantage" -> LICENSED ("yes go ahead with Alpha Vantage", 10/24); "turn it back on ETF
downloader" with two targets -> LIMITED (his yes says "it", which names no target: scope NONE);
"install rule-edit-gate hook" -> NOT ON RECORD in 14 days (114 answers), which is right: he has not approved it.

## Limits
Key-word matching, not understanding: the first try once matched the wrong row on common words, fixed by
ranking rows by how many key words they share. Inherits each part's limits: an instruction opening with
"okay" reads as a yes, and the paired question is the assistant's last question. Only this PC's transcripts;
an approval given in a cloud session or on GitHub is not seen.
