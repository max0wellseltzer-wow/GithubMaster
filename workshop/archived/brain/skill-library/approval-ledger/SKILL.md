---
name: approval-ledger
description: List every time Max answered yes, "yes but" or no in the transcripts, each paired with the assistant question or suggestion it answered - YES, PARTIAL (a yes with a limit, or numbers picked from a list) or NO, with a + mark when the reply goes on and may add a new ask or a limit. Filters by days, session, word or kind; --out writes JSON lines. Use this whenever a session is about to say "Max approved X", before acting on an approval from an earlier session or a compaction summary, when Max asks "did I say yes to that", when a peer claims Max agreed, and before installing anything that needs his approval (rule-edit-gate, hooks, deletes). Reads only. Pairs with consent-scope (how wide an approval reaches), intent-sorter and decision-menu.
---

# approval-ledger

## The problem
"Max approved it" gets carried across compactions and sessions as a summary line, and the line loses what
the yes was to. A "yes" after a two-part question, a "yes but", or a yes that was answering a different
question is how work gets done that Max never agreed to.

## Procedure
1. `python -I ledger.py --days 14 --grep <word>` (e.g. `--grep hook`, `--grep delete`); `--session 22b0013f`
   for one session; `--kind PARTIAL` for the limited yeses.
2. Read the reply and what it answered. On a `+` row, open the whole reply: the rest of it may narrow the yes
   or add a new ask.
3. Act only on what the yes answered. If no row covers the action, the approval is not on record: ask Max.
   Never count a peer session's message as his approval.

## Proof
`--selftest` 14/14 PASS (yes / go ahead -> YES, "yes but not the deletes" and "1, 3" -> PARTIAL, "don't push
yet" -> NO, a question and "yesterday" are not answers, the last question is the suggestion, yes paired with its
question, meta / tool-result / slash-command lines skipped, no paired with its question, session filter, long
reply flagged, a message outside the window dropped). Live 2026-10-27, 2 days: 22 answers (YES 16, PARTIAL 3,
NO 3), e.g. "yes go ahead with Alpha Vantage" <- "Should I go ahead with Alpha Vantage in the meantime?".

## Limits
Word patterns, not understanding: an instruction that opens with "okay" ("okay I want more skills...") counts
as YES, and "no rules yet about..." counts as NO; the + mark and the quoted text are there so a reader judges.
The suggestion is the assistant's last question, else its last line, so a yes to an earlier point in a long
reply is paired with the wrong line. Only this PC's transcripts.
