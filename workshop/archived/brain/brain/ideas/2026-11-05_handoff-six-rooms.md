# The handoff organ, five times more useful, from the charter's six rooms (2026-11-05, session 012R3Cnd...2sb1)

Max asked: "find the most useful thing about our brain files in autotrade and make the usefulness 5 times as much
from a 6 different perspectives". This note says what was picked, why, what was built, what the numbers say, and what
is not proven. Built: `brain/handoff.py` and its tests `brain/test_handoff.py`. Nothing in any handoff note was edited.

## What was picked: the handoff notes, and the evidence for picking them

The brain holds many things: the restart kit in `_me/`, the search in `ask.py`, the sleep pass, the savings lessons,
267 files under `ideas/` (37 entries at the top level), the library and its research, the skill atlas. The handoff notes
in `handoffs/` are the one part that every measure agrees on.

- They are the only thing that carries a session's state to the next one. The 2026-11-01 payback audit counted 150
  sessions in its week; each starts with nothing but the repo.
- They are read, with caveats. In `note_reads.json`, tool calls naming a path under `handoffs/` sum to 80 in its
  30-day window (globs count too, so that is an upper bound on distinct opens). The 2026-11-01 payback audit marks the
  `/handoff` skill PAYS (8 uses a week against a break-even of 0.6), the notes themselves UNKNOWN at a 55% read rate
  (36 reads of 11 distinct notes, of 20 written), and the start brief UNKNOWN.
- Five of the last six commits that touched the brain were handoffs; the sixth was the plan rename (checked on the
  full history of origin/main, 1,544 commits).
- Max's praise is on record for them: `_lineage.md` keeps "well done by the way" and "You are doing wonderful work so
  far" next to the birth of `handoffs/`, with the signal "a saver he can use with one word, and proof it costs less than
  it saves".
- The ablation study in `library/ablation/` measured what the brain is good for. With the whole brain, a session answered
  8 of 8 questions whose facts live only in the brain; with no brain, 1 of 8. On code tasks the brain made no difference
  (3 of 3 either way), and on trap questions it did no harm. Caveat: one completed trial per question, and 111 of the
  216 planned runs were stuck and not counted, so these are thin numbers that point one way, not a settled result. So
  the brain pays as a lookup for facts only it holds, and the handoffs are where the newest such facts are written.

## What a handoff is now: a baton, not a diary

A handoff carries three things: what was proven, with receipts (commit shas, paths, test counts); the exact next step a
session can start on; and what only Max can do. It names the baton it took over from. One file, read six ways by one
tool. The six ways are the six kinds of room Max's charter gives the brain (`_me/charter.md`: "conceptual, contextual,
concrete, constitutional, universal and technical").

| room | the view | before | now (computed by `handoff.py measure` on 2026-11-05) | gain |
|---|---|---|---|---|
| technical | `brief`: the open heads with their next step | 57,405 bytes of open notes to find the next step | 807 bytes | 71x less to read |
| contextual | `max`: what only Max can do, across every open note | 31 bullets (42 asks) spread over 4 notes, the same ask up to three times | 27 items, each once, the newest wording under it when it adds words, 4,164 bytes | 14x less to read; repeats are counted, not hidden |
| concrete | `check`: the note's receipts tested now | 0 claims tested by anything | 96 receipts tested (commit shas, repo paths, "root == origin/main"); all 27 commits found, 5 paths not on this machine | from nothing to 96 |
| constitutional | `lint`, `new`, `resume`, `close`: the shape, and the state in git | the shape lived in people's habits; "resumed" lived in a file on the PC that no other machine can see | 35 of 37 notes keep the shape and `lint` names the 2 that do not; `new` writes the shape; `resume` puts the state in the note itself | not a ratio: the shape is now written down and checked |
| universal | `lessons`: what a note says is worth keeping | 7 lessons buried in 3 notes, none in `savings/`, gone from view when the note archives | 7 lessons listed with their source and line, kept after archiving | from nothing to 7 |
| conceptual | `chain`: which note continues which | 4 open notes, all look current | 2 heads; 2 are history that a later note continued | 2x fewer notes to read for the live state |

Honest reading of "five times": two rooms clear it by measurement (technical 71x, contextual 14x), two go from nothing
to something (concrete, universal: a ratio over zero means nothing, so the counts are given instead), and two do not
reach five (constitutional is a written shape rather than a number; conceptual is 2x). That is what the numbers say.

## How to use it

- At the start of a session, `python brain/handoff.py brief`. It prints the open heads and their next step in under a
  second and about 200 tokens. Read a note only when Max's message touches its topic.
- `python brain/handoff.py max` is the one list of what Max is asked for. An item marked `x3, 3 notes` has been owed
  through three handoffs.
- Before trusting a note, `python brain/handoff.py check <note>`. It says which commits exist, which paths exist, and
  whether "root == origin/main" still holds, now.
- When a session ends with open work, `python brain/handoff.py new "title"` writes the shape, and `lint` says what is
  missing. When a session takes a note over, `python brain/handoff.py resume <note>` flips its Status line in git, so
  every machine, not only the PC, sees it was taken.
- `lessons` and `chain` are for a session or Max looking back: what was learned, and which line of work is live.

## What is not proven, and the test that would settle it

- Whether a session that starts from the brief does its next step as well as one that reads the notes. The test is
  cheap and already half built: `note_reads.json` counts opens of handoff notes. If sessions that saw the brief still
  open the full notes before acting, the brief saved 800 bytes and nothing else, and this note should say so.
- The clustering in `max` and `lessons` is word overlap, not understanding. It merged three wordings of "empty the
  Recycle Bin" and three of "buy Alpaca Plus" correctly, and it will also merge two different asks that share most of
  their words. The `x3` tag is a reason to read, not a verdict. An adversarial review of this change (three lenses,
  the repo's merge-gate agent, two refuters per finding, 20 agents) found that the first version hid asks inside merged
  groups (the OVH purchase under an Alpaca sentence) and that a test failed about one run in forty because its fixture
  commit's sha was random. Both are fixed: a group's label is now its shortest wording, the newest wording is shown
  under it when it adds words, an ask that only a continued note carries is marked, and the fixture's dates are fixed.
  The review refuted six other findings and listed nine small ones; the cheap ones were fixed too (a file name mistaken
  for a sha, submodule commits named as such, a clear line when git is missing, CRLF and BOM kept on `resume`, the slug
  sanitised, real line numbers in `lessons`, notes ordered by commit time within a day).
- `check` says "not in this clone" rather than "missing" when a sha is absent, because a shallow clone hides history:
  in a 50-commit clone it could not see 13 of the 27 commits the open notes name; after the clone was deepened to the
  full 1,544 commits, all 27 were found. Paths under submodules that are not checked out are named as such. A path the
  PC has outside git (`agent-reports/`, `SESSION_DUMPS/`) reads as "not found here", which is true and not the note's
  fault.
- The PC's session-start hook, `pulse_brief.py`, still shows a note's title where the note has no "Exact next step"
  heading; only its crash outside Windows was fixed, because every line that hook prints is paid in every PC session
  and Max priced them.

## Only Max can decide

1. Whether `python brain/handoff.py brief` runs at the start of every cloud session. That is a SessionStart hook in
   `.claude/settings.json`, which is his file.
2. Whether the two notes that fail `lint` (`handoffs/2026-11-05_fd671581_wave1.md` and the archived console-agents
   hardening note) get an "Exact next step" heading. They are other sessions' notes and were left as written.
3. Whether the seven lessons `handoff.py lessons` lists move into `savings/` or become a rule. A lesson in `savings/`
   needs no permission (D197); a rule needs his word.

## Lineage

Budded from `handoffs/` (LP-005) crossed with the charter's six rooms and the ablation result. Twelve cloud sessions
were working on the brain at the same time; each was told which files this one touches.
