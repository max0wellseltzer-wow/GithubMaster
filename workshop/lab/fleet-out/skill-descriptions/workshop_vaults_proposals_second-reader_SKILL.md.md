## The description now

`workshop/vaults/proposals/second-reader/SKILL.md:3`:

> A second reader for a new piece, given its code and not the author's opinion. It reproduces each fault by script, checks every number in the docstring true or false, plants at least eight bugs and says caught or missed, and checks Windows traps. Use on any new piece before its commit, and before a piece is called tested.

### What's wrong with it for a skill finder

- **"Use on any new piece before its commit" is too broad.** It reads as a step every author runs. A finder would pick it when someone is writing or finishing their own code. The body says the opposite: "You are the reader, not the author" (:15), and "Use this skill for that job, and only that job" (:11).
- **It never says the output is a report only.** The body bans fixes and praise: "Report faults. No rewrites of the code, no praise" (:17). A request like "review and fix this" would match the current text.
- **It doesn't say what the skill is not for.** The body has a whole section of exclusions (:57–61): it doesn't judge whether a piece is worth keeping, doesn't prove the piece correct, and doesn't measure it on real data ("That needs the bench").
- **"Piece" is repo jargon and isn't explained.** A finder can't tell it means a script or tool with a docstring and its own selftest (:16, :26, :40).
- **"Windows traps" is vague.** The specific traps (:44–47) are the words a user would actually type.
- **"true or false" leaves out UNCHECKABLE.** That third verdict counts as a fault in the body (:28–29).
- **"given its code and not the author's opinion" is unclear wording.** The real point is to distrust the author's selftest and summary (:15–16).

## The new description

> Independent, adversarial second reading of a new piece of this repo's code (a script or tool with a docstring and its own selftest) that someone else wrote, before it is committed or called tested. Works from the code alone, not the author's selftest, ticket or summary. It (1) reproduces each suspected fault with a script in a scratch folder, (2) marks every number and "never/always" claim in the docstring TRUE, FALSE or UNCHECKABLE, (3) plants at least 8 bugs in a scratch copy and reports "caught n of m" by the selftest, and (4) checks Windows traps (backslash/drive paths, line endings, renaming open files, py vs python, cp1252 console output, subprocess quoting). Output is a fault report only. Not for: fixing, refactoring or rewriting code; writing tests or a selftest for code you are authoring; style review or praise; deciding whether a piece is worth keeping; measuring a piece's value on real data (use the bench); reviewing docs or prose with no code.

Each part comes from the body: the role at :9–11 and :15–16, the four steps at :26–48, report only at :17, and the exclusions at :57–61.

## 8 requests that should pick it

1. "Give `tools/dedupe.py` an independent second read before I commit it. I wrote it, so don't trust my selftest."
2. "Check whether the numbers in this piece's docstring are actually true, like 'under 600 tokens' and '12 of 14'."
3. "Plant some bugs in a copy of this script and tell me how many the selftest catches."
4. "Before we mark ticket 23's piece as tested, find the faults the author missed."
5. "Adversarially audit this new module and give me a reproduction script for each bug, without fixing anything."
6. "Will this piece break on Windows? Look for backslash paths, cp1252 output and renaming open files."
7. "Do a mutation test on the new hook's selftest and list the mutants it misses."
8. "Second reader on the transcript-indexer piece, faults only, with REAL or LEAD on each."

## 8 near misses that should not pick it

1. "Fix the off-by-one in `dedupe.py`." The skill only reports and never edits (:17, :20).
2. "Write a selftest for the function I'm writing." That is authoring. The skill is "the reader, not the author" (:15).
3. "Is this piece worth keeping, or should we drop it?" Excluded at :59.
4. "Measure how much this piece saves on last month's real transcripts." Excluded at :61: "That needs the bench."
5. "Review my PR for style and naming, and tell me what's good about it." Praise and a summary of what is good are banned (:17).
6. "Port this script so it runs on Windows." That is a change, not a check of traps (:43–48).
7. "Proofread the README for this piece." The skill works from code and docstring numbers, not prose (:16, :26).
8. "Prove this function is correct." Excluded at :60: "Ten clean probes are not a proof."

## Why

The main job is to stop the skill firing when the author is working on their own code or wants changes made. The current "Use on any new piece before its commit" invites both. Misses 1, 2, 5 and 6 are the likely wrong picks. They share words like "review", "test", "Windows" and "bug" with the right picks, so the description has to name them directly.

Misses 3, 4 and 8 copy the body's own "does not do" list (:57–61). That list is currently only in the body, which a finder doesn't read.

The right picks each match a concrete term that the new text now contains:
- "second read" or "independent", for the author's-selftest-is-biased rationale (:9–11)
- docstring numbers (:26–29)
- planted bugs or mutation testing (:37–41)
- the named Windows traps (:44–47)
- faults only (:17)

A name like "second reader" doesn't trigger anything by itself, so these terms carry the matching. "Mutation test" isn't a phrase the file uses. I'm treating it as a user's word for step 3.

One caveat: this file is a proposal and isn't installed. "PROPOSAL. Not installed … Install it into `.claude/skills/second-reader/` only when Max says yes" (:6–7). A skill finder won't see any version of this description until it's moved there. I didn't check whether `.claude/skills/second-reader/` exists (NOT CHECKED).
