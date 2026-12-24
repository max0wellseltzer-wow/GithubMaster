# edit.near and callers.sig

## edit.near, replayed

`near_replay.py`: 662 real edits (hunks of commits in GithubMaster, Deck and dechch), each tried as it was and with the slips
sessions make when they copy the old text.

| old text | tries | file's exact text handed back | part of it | silent (Claude Code's own error stands) | wrong text |
|---|---|---|---|---|---|
| right | 662 | - | - | 662 passed | 0 |
| tabs for spaces | 414 | 413 | 0 | 1 | 0 |
| one indent level off | 371 | 370 | 0 | 1 | 0 |
| a double space | 656 | 653 | 0 | 3 | 0 |
| Read's line numbers left in | 662 | 645 | 0 | 17 | 0 |
| one word wrong | 657 | 623 | 0 | 34 | 0 |
| a line left out | 144 | 94 | 38 | 12 | 0 |

Without it the session gets "String to replace not found in file" and reads the file again: 15 to 47 KB for the mean file here,
against about 430 bytes handed back. Claude Code 2.1.358 was tried on the two plain cases and failed both. How often real
sessions slip was not measured (there are no transcripts on this machine), so the saving a session is not known.

## callers.sig: an A/B changed what it is

First built as Deck has it: each edit that changed a function's parameters was answered with the calls that no longer fit.

- Replayed over 400 commits of Deck and all 71 of dechch: 1,774 changed files, 603 functions whose calls could break; 41 times a
  call did not fit right after the edit. Nearly always the same commit put it right.
- Two helpers with it and two without did the same job in Deck's code (a parameter dropped, two swapped, a function renamed;
  15 calls in 5 files). All four got everything right. With it: 7 and 4 tool calls, about 149,700 tokens each. Without: 3 and
  3 calls, about 145,300. They look for the callers themselves, so being told gained nothing and cost a little.
- What is left is the call a session misses. In those 471 commits that is one, and it is real: a function removed from Deck,
  still called in a bench script inside `try: ... except Exception: pass`, so nothing failed and nothing said so.

So it now waits for the stop and speaks only about calls still broken then. In the replay that is one line in 471 commits, and no
false one. GithubMaster's own last 600 commits (981 changed files) gave none.
