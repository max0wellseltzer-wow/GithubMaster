# The golden record (2026-11-05): the brain, written for a reader who has nothing else

Made at Max's ask for brain files "extremely novel and even weirder than normal". The charter asks for *universal* room; this
is the Voyager record: one file, under sixty lines, meant to be read by a session, a model or a person with no other file,
no memory of this project and no idea who Max is. Its test is below, written before it was given.

## The record

WHO. Max is a person. He builds Autotrade, a system that researches trading rules and tries hard to prove them wrong
before trusting them ("falsification first"). He works with sessions of Claude, an AI, that come and go; each session
forgets everything when it ends. Everything a session should carry to the next one has to be written down.

WHAT. The brain is a folder, `brain/`, inside the Autotrade repository (`C:\Autotrade` on Max's PC, on GitHub as
max0wellseltzer-wow/Autotrade). It is the third memory, after `DECISIONS.md` (Max's rulings; it beats every other file)
and the CLAUDE.md files (standing instructions). Max's charter for it, in his words: a backup and a place to experiment,
"the most living memory we have", allowed to grow, reorganize itself and reproduce like a living thing.

WHERE THINGS ARE. `brain/CLAUDE.md` is the map. `brain/CONTEXT.md` says what is true now and what happens next.
`brain/_me/charter.md` is the charter. `brain/_decisions.md` holds decisions about the brain, one line each.
`brain/_lineage.md` records what was born from what, newest on top, append only. `brain/ideas/` holds one experimental
note per file, named `YYYY-MM-DD_name.md`; `brain/ideas/INDEX.md` lists them with how often sessions opened each one.
`brain/handoffs/` holds notes a session leaves for the next. `brain/_archive/` keeps dated copies and is never deleted.
`brain/savings/` holds lessons about tokens (the cost of a session's words), which Max watches closely.

HOW IT LIVES. `pulse.ps1` (or `pulse_brief.py`) prints the vital signs at the start of every session. A note in
`ideas/` is a seed; after 14 days without change the pulse calls it RIPE, and a session then does one of four things:
bud (it proved itself and becomes a skill, a plan card or a rule proposal), cross (two seeds combine: the goal of one
and the hardest limit of the other, never an average), clone (kept unchanged in `_archive/`), or compost (it failed;
one line in `_decisions.md` keeps the lesson, the file goes to `_archive/`). Each leaves a line in `_lineage.md`
naming its parents. `sleep.py` reads the memory files and drafts a review of what is said twice, points nowhere or
is never read; it moves nothing. `snapshot.ps1` backs up memory that lives outside git into `_me/`.

THE RULES THAT NEVER BEND. Never write `DECISIONS.md`; those are Max's words. Never add or change a rule in any .md
file without Max's yes. Never weaken a test, gate or seal to make something pass. Add files to git by name, never
`git add -A`. Code must run on Windows with Python 3.13 and 3.9 GB of RAM, standard library only unless Max approves a
dependency. Report honestly: paste real output, say what failed, say what you did not verify.

WHAT A GOOD SESSION LOOKS LIKE. It reads the pulse, reads the newest handoff if Max's message touches its topic,
does the work, leaves receipts (real output, commit shas), and writes a handoff or a seed before it ends.

## The exam (written before it was given)

Five questions, answerable from the record alone. Two fresh agents sit it on the same day: one is given this record and
nothing else, one is given nothing but the questions. Stated before the run: the record-holder scores at least 4 of 5;
the control scores at most 1 of 5. If the control scores higher than 1, the questions are guessable and the exam, not
the record, has failed.

1. Which file outranks every other file in this project when they disagree? (DECISIONS.md)
2. Name the four things a session can do with a RIPE seed. (bud, cross, clone, compost)
3. After how many days without change does a seed become RIPE? (14)
4. What is a cross never allowed to be? (an average)
5. Which folder of the brain is never deleted? (_archive/)

## What happened

2026-11-05, run by session 012R3Cna5cbq9ky5rcALYHAt with two fresh lean-reader agents; neither opened a file (both said so).

| sitter | 1 | 2 | 3 | 4 | 5 | score |
|---|---|---|---|---|---|---|
| with the record | DECISIONS.md | bud, cross, clone, compost | 14 days | an average | brain/_archive/ | 5/5 |
| with nothing | CLAUDE.md (guess) | promote, merge, discard, defer (guess) | 14 days (guess) | stale or unverified (guess) | the archive folder (guess) | 2/5 |

The record held: every fact it carries was recovered from it alone, 5 of 5 against a bar of 4. The control scored 2, above
the bar of 1, so by the exam's own rule two questions were guessable: 14 days is a common default, and "the archive folder"
is what anyone would say. Questions 1, 2 and 4 discriminate (record 3/3, control 0/3); 3 and 5 should be replaced before
the exam is given again. The exam part-failed and says so; the record did not.

<!-- wax: 9faabceaa4660c432920e566c70ca80a1025e01c42f3661b00d8e40dc5b5b3a8 -->
