---
name: do-not-reopen-lookup
description: Looks up the sealed do-not-reopen list before a question or path is reopened. Use when a task would revive a retired or failed approach, someone re-proposes an old idea, or a session re-explores it. Read only.
---

# Do not reopen (lookup)

Some questions are sealed: tried, priced and closed, with a stated condition for reopening. Reopening is allowed
only when that condition is met by something new, not by time or by wanting a different answer. This lookup finds
the sealed sections that match a proposed question and shows what would reopen them.

## Steps

1. Write the proposed question or approach in a few words, and pick 2 to 4 key words from it.
2. Look it up. The default list is GithubMaster's; pass `--list` with another file for a repo's own list:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/nodupes/do-not-reopen/reopen_lookup.py <word1> <word2> [<word3>] [--list <file>]
   ```
   It prints each matching section's heading, with its status and its requires-lines.
3. For each match, quote its status and its requires-line in one sentence. Then say whether the proposal names the new
   object the condition asks for. If it does not, the question stays sealed.
4. Report in this shape:
   ```
   DO NOT REOPEN: <proposal>
   sealed:   <section heading> (status: <status>)
   needs:    <the reopening condition, in its words>
   meets it: yes (<the new object>) | no | not stated
   verdict:  stays sealed | may be re-examined, under the full check cycle | no sealed section matches
   ```

## Rules

- Read only. The list is the owner's; this never edits it.
- "No match" means no sealed heading or text shares the words. It does not prove the question is open. Say so.
- Sentiment, time passing and the wish for a different answer do not meet a reopening condition. Say that plainly.

## When

Before reopening a question or path the owner has sealed, look up the do-not-reopen list - the sealed sections that match, their status, and the new object a reopening needs. Use when a task would revive a retired or failed approach, when someone proposes an old idea again, or when a session is about to re-explore a sealed question. Reads only.
