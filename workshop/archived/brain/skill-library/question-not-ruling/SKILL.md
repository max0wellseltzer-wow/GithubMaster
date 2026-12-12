---
name: question-not-ruling
description: Before recording anything Max said as a decision, rule or memory, label each clause - RULING (do X), QUESTION (why/would/should...?), PREFERENCE (I like / maybe), DELEGATION (you choose), or FACT he states - and record a question or an unclear clause as OPEN, never as a rule. Then check the row with scripts/check_max_rows.py - Max's own words quoted, the MAX_PROMPTS source cited, the quote really in that prompt, and not sitting next to a question mark. Use whenever you write a DECISIONS.md row, a memory file, a CLAUDE.md line or a plan item from something Max said, whenever a prompt mixes questions with orders, when a peer relays Max, and when someone says "Max decided".
---

# question-not-ruling

On 2026-10-12 Max wrote: "why would I want to delete old branches? they may hold clues. keep MAX_ONLY ...". It
was recorded as D78(1): "**no branch is deleted**, in any repo or remote". That was a rule he never made, and it was
then copied into memory and into peers' plans. A day later he asked, "so did you ever tell me why I would delete a
branch?" D153 had to correct D78(1): his words were a QUESTION, and the branch question is OPEN. The fix costs one
word at the moment of writing, and it compounds when skipped. Every session that read D78 treated the misreading as
law.

## The procedure (at the moment of writing, every time)

1. **Split the prompt into clauses** and label each one:
   | label | shape | record as |
   |---|---|---|
   | RULING | imperative or decision: "Run the nightly job at 2 am", "Alpaca only for now" | a DECIDED row, quoting it |
   | QUESTION | ends in "?" or asks why/would/should/can: "why would I want to delete old branches?" | an ANSWER owed to Max, plus an OPEN row if a rule hangs on it |
   | PREFERENCE | "I like", "maybe", "probably", "it would be nice" | a note, or OPEN; never a constraint |
   | DELEGATION | "however you recommend", "choose your favorite" | your choice, recorded as yours (D69 style), with his delegating words quoted |
   | FACT | "my broker is Alpaca" | the fact, with its source |
2. **A clause that follows a question is suspect.** "they may hold clues" explains the question; it does not answer
   it. When a reading needs that clause to be a ruling, it is OPEN.
3. **Answer the question in your reply** (D78's real failure was that nobody answered "why would I want to...?").
   Give the reasons both ways and a recommendation, then ask for the ruling (AskUserQuestion when it blocks work).
4. **Write the row in his words:** the quote, `MAX_PROMPTS_<date>.md P<n>`, the label, and the status (DECIDED /
   OPEN). The session that heard him writes it; a peer's paraphrase of Max is not Max (peer-handoff item 9).
5. **Check before landing:**
   `python .claude/skills/question-not-ruling/scripts/check_max_rows.py --repo <clone> --rows D157 --strict`
   - `QUESTION_NEARBY`: the quote sits in or right after a question. Relabel, or ask.
   - `QUOTE_NOT_IN_SOURCE`: the "quote" is a paraphrase. Use his exact words.
   - `NO_QUOTE` / `NO_SOURCE`: fail only with `--strict` (older rows predate the MAX_PROMPTS files).
6. **Memory files follow the same rule.** A memory that says "never X" must come from a RULING. When a ruling is
   corrected, rewrite or delete that memory in the same turn (never-delete-branches.md was rewritten when D153 landed).

## Tests and real run
`python -m pytest -q .claude/skills/question-not-ruling/scripts/test_check_max_rows.py` (7 tests): the D78 shape
caught, the OPEN correction exempt, a real ruling passing strict, "Run the nightly job at 2 am" in the same prompt
passing, a paraphrase caught, notes vs strict, and a plain mention of Max not counted as a claim. Real run over all
154 rows on main (2026-10-13): the only hard finding is D78 (QUESTION_NEARBY), the incident itself. D156 passes
`--strict`.

Related: peer-handoff (item 9: relays), receipt-report, session-ledger (the MAX_PROMPTS archive this checks against),
restriction-matrix (reading a prompt generously is not the same as inventing a rule).

Selftest: `python scripts/check_max_rows.py --selftest` (hermetic: synthetic DECISIONS.md + MAX_PROMPTS in a temp dir).
