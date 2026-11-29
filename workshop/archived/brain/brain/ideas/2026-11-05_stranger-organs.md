# Stranger organs (2026-11-05): eight things the brain can now do that no brain file did before

Max, 2026-11-05: "create more brain files but make them extremely novel and even weirder than normal", then "discuss this
with every other available instance". Built by session 012R3Cna5cbq9ky5rcALYHAt on branch claude/hopeful-sagan-tizftg. The
discussion is `2026-11-05_council-of-instances.md`. What "normal" meant that morning: seven sibling PRs had already given
the brain a connectome, dreams, rhythms, cells, organs, four bred child brains, a structures atlas and a map of verbs
(PRs #80 to #86). So nothing here is a biology metaphor, and nothing here is a proposal: every organ runs on this repo
today, standard library only, and the receipts below are its real output. Each organ's selftest is its mechanism check;
`python -I -B brain/test_organs.py` runs all eight and the wax check (9/9 on 2026-11-05, after the lot.py fix below).

The breeder brief's rule is kept: for each organ, the mechanism, the first real subject, how you would know, and what
happened. One honesty note on "how you would know": only the golden record's bar was written to disk before its run; the
other bars were set in the session's plan before each run and are written down here afterwards.

## 1. `spore.py`: the brain reproduces somewhere else, from one file

Mechanism: a spore grows a whole minimal brain in a bare folder: map, CONTEXT, START-HERE, decisions, lineage (first line
names the parent and the generation), ideas/ with the four reproduction ways, _archive/, the charter byte for byte, a birth
record (SPORE.md) and a copy of itself with the charter sealed inside, so a spore moved alone still carries the genome.
`--kin` says whether a brain's charter is still the one it was born with; a changed charter is another species.
Subject: a scratch folder outside the repo. Bar: the child is generation 1 with the parent's charter, the child's own
spore grows a generation 2, a lone copy of the file grows a brain with no parent beside it, and bare ground is refused.
Happened: `grown: .../spore_child  generation 1, 11 files, charter sha256 df7966807552`; the child answered
`KIN: generation 1, charter unchanged since birth (2026-11-05)`; selftest 7/7 covers the grandchild, the lone spore,
ANOTHER SPECIES on a mutated charter, and the refusal. The first bug it caught was its own: regex replacement turned the
charter's `\n` into real newlines inside the child's source; the selftest went red before the fix, green after.

## 2. `2026-11-05_golden-record.md`: one file for a reader with nothing, and an exam with a control

Mechanism: the Voyager record of the brain, under sixty lines, written for a session, model or person with no other file.
Its test is an exam written before it was given, sat by two fresh agents: one with the record, one with nothing.
Subject: the brain itself. Bar (on disk before the run): record-holder at least 4 of 5, control at most 1 of 5.
Happened: record-holder 5/5, control 2/5. The record held; the exam part-failed by its own rule, because "14 days" and
"the archive folder" are guessable. Questions 1, 2 and 4 discriminate (3/3 against 0/3); 3 and 5 are to be replaced.

## 3. `benford.py`: forensics on the brain's own numbers

Mechanism: every quantity in the notes (dates, times, ids, shas, years, versions, ordinals and list numbers removed) is
checked against Benford's law of leading digits. The whole brain is judged by Nigrini's MAD; a single note by a
chi-square test with 8 degrees of freedom under 500 numbers and by the MAD bands from 500, because MAD bands assume large
samples and chi-square over-flags large ones. `--note REL` shows one note in full (sample size, both statistics, the
digit table, the commonest values); `--units` keeps only measured quantities (a number carrying a unit or a leading $).
Subject: all 167 notes outside _archive, _me, _sleep and library/texts. Bar: the whole brain within 0.015; flagged notes
explained by their range, not by invention; and, added by the council, an honest note must not flag.
Happened: `WHOLE BRAIN 25302 quantities in 167 notes MAD 0.0096 acceptable`, digit shares 0.31 0.21 0.11 0.08 0.08 0.07
0.06 0.04 0.04 against Benford's 0.30 0.18 0.12 0.10 0.08 0.07 0.06 0.05 0.05. The council (three sessions, see the
council note) predicted that per-note verdicts would call honest notes invented, and named a test note,
`savings/2026-11-02_context-rent.md`. They were right about the first design: under the MAD bands that note scored
0.044, nonconformity, on 49 numbers. The per-note statistic was changed to chi-square, under which the same note fits
(chi-square 10.0, below the 0.01 critical value of 20.09) while the narrow-range notes still flag: `library/INDEX.md`
(chi-square 1281, topic counts crowded between 729 and 741, which says the harvest is quota-bound, not world-bound),
`protocol-skills/KILL_LOG.md` (548, "covers 5x% of the query" percentages all between 51 and 65),
`prompt-colosseum/results.md` (tallies of 15 and 18). 27 of 92 notes with 30 or more numbers flag; the large ones
(`slop-mining/README.md`, 5,287 numbers, MAD 0.022) are flagged by the MAD bands and are reasons to look, not verdicts.
Measured quantities alone (`--units`, 5,478 of them) sit at MAD 0.023, nonconformity, with digits 5 and 8 too common:
round percentages. Tables: `library/benford.tsv` and `library/benford_units.tsv`. Overlaps named by the council: the
plan's reactor 4 (Benford on ledgers, never built), `.claude/agents/numbers-auditor.md` (purpose, not code), and PR #84's
brain_6, the liar, which plants known false numbers; the two would make a pair, one planting and one detecting.

## 4. `ephemera.py` and `_canary/`: notes that die of being read, and a note that must never be

Mechanism: a note whose first lines say `reads-left: N` is DUE once sessions have opened it N times, by the same count
`ideas/INDEX.md` shows; `--burn` then moves it to _archive/ (dated, logged in `_archive/ephemera.tsv`). Without `--burn`
the script only reports. That is the council's doing: the real-brains session objected that a note archiving itself
would be the first brain tool to move a file without Max's yes, when sleep.py, snapshot.ps1 and every script so far
refuse exactly that; the structures session said the same more mildly. So the move is a session's act, as a compost is,
and the note's author consents in advance by writing the reads-left line. `reads-left: 0` is a canary: any open is a
fault, exit 1, the note stays so the fault stays visible. Every other organ grows the brain; this one forgets on purpose,
and forgets a note for being used up, not ignored (brain_2 in PR #84 sheds the least-read; this sheds the most-read).
Subjects: `2026-11-05_ephemeral_wave-of-thirteen.md` (the roster of today's sessions, worth three readers and then noise)
and `_canary/canary.md`. Bar: today both untouched, since the count is refreshed on the PC; DUE, the burn and the fault
proved in the selftest. Happened: `CANARY _canary/canary.md: silent, 0 opens`, `EPHEMERAL ...wave-of-thirteen.md: 0/3
opens, 3 left`; selftest 5/5 (without --burn a due note is reported and nothing moves; with it the note moves and is
logged once; a canary opened once is a fault and stays). Six council sessions objected that indexers and sleep would
trip the canary. Verified (council claim C1): the opposite. The read counter is built from session tool calls, so a
script's read never counts, and a glob or folder read is a key of its own, never credited to the files it matched, so
the first design was silent in exactly the case it was built for. Changed: `ephemera.py` now reports opens (a tool call
naming the path) and sweeps (a wildcard key that matches it), both faults for a canary, sweeps not counted toward an
ephemeral note's reads-left. The first run of that blamed the canary for two `*.md` sweeps recorded before the canary
existed, so a second change followed: a note born after the counter's last commit is reported as such, never faulted,
since a count with no dates cannot refer to a younger file; selftest 7/7. The refuter then found the larger fact: the
counter was committed once, on 2026-11-01 (91c5926d), by a scan that is not in the repo, and its "opens" are mentions
of a path in transcript text, a tool call or a printed result alike. So neither organ can fire until a producer exists;
the docstring and the canary say so, and the missing producer is the first follow-up this batch names. Still true: `ask.py` indexes `_canary/` (claim C2) and will point there for
a question about the canary, so following that pointer is an open by design, and the counts refresh only on the PC.

## 5. `lot.py`: sortition

Mechanism: one note drawn each day, the same for every session that day, re-read and graded HOLDS, STALE or DEAD into
`_lots.tsv`; nobody chooses, so rot is found evenly. Subject: all 165 candidate notes. Bar: the draw is reproducible,
never from _archive or INDEX, survives notes being added during the day, and the first draw gets an honest grade with a
checked reason. Happened, in order: the first design (sha256 of the date modulo the count) drew
`library/research-2026-11-02/APPLY.md`; it was read whole and graded STALE, because its Waiting-on-Max list says D203 is a
draft, unfiled, while DECISIONS.md has D203 (2026-11-04) and the factory resealed its tests, and lists the ablation replay
as waiting while `library/ablation/` has PREREG.md and 216 scored rows. Then the grade landed on the wrong note
(`ideas/2026-10-31_open-tasks.md`): five notes had been added since the draw, the count had changed, and the modulo had
moved. The organ was rebuilt as rendezvous hashing (the note whose sha256 of date plus path is lowest wins, so a new note
changes the draw only when it wins outright, one chance in the number of notes), `grade --note` pins the note that was
actually read, and the selftest now adds a note mid-day and checks the draw holds on most of 28 days (it held on 26).
The rebuilt organ drew `library/lean-study/digests/d04.md`, read whole and graded HOLDS: it describes sources, not the
repo, so nothing in it can rot. Both grades are in `_lots.tsv`, the first pinned with `--note`. An organ that mis-filed
its first result and was caught by its own receipt is a better organ than one that was never run.

## 6. `wax.py`: a seal for hand-written notes

Mechanism: `<!-- wax: sha256 -->` as the last line; `check` says OK, BROKEN or UNWAXED, and survives Windows line
endings. Not the project's sealed tests (those are Max's); until now a note had no seal, so an unrecorded edit looked like
the original. Subjects: this note, the prophecy, the testament, the golden record, the council note. Bar: an edit under the
seal is BROKEN, a reseal is OK, sealing twice leaves one seal. Happened: selftest 6/6; the five notes sealed at the end of
the session, and `test_organs.py` runs `wax check` so a quiet edit fails the brain's own test. The council said sleep's
Merkle root and manifest already show unrecorded edits (claim C3). Verified: partly. `sleep.py` does write a per-file
manifest, but only when someone runs it (nothing schedules it; the last run was 2026-10-27 17:37), it overwrites the
manifest each time, and its REVIEW names at most 8 changed paths; on 2026-11-05 its manifest still carried the 10-27 hash
of `brain/CLAUDE.md`, and the refuter counted its coverage: 17 of the brain's 256 notes have a row, none of the five sealed
ones, no handoff. A seal travels with the file and answers at any moment, so the kill rule that would retire wax did not
fire. The council also asked wax to use "the repo's chain recipe" so one verifier reads everything (claim C6).
Verified: there is no such recipe in practice. The shared chains hash the record minus its hash with ensure_ascii off;
PR #84's witness leaves ensure_ascii on and breaks on the first non-ASCII record; PR #86's ledger hashes prev plus the
body only. Each verifier reports the others BROKEN. A wax seal hashes a text body, not a record, and keeps its own rule.

## 7. `testament.py` and `2026-11-05_testament.md`: the brain's will

Mechanism: if no commit touches brain/ for 60 days, the switch trips and the will is printed: KEEP (the charter, the
decisions, the lineage, CONTEXT, handoffs, the archive, every note with a child or a HOLDS), MAY GO (script outputs,
catalogs, old sleep reviews, soup intermediates: candidates for Max, not decisions), TELL (spore the brain outside first,
then #41). Reads only. Bar: alive today; a date 400 days out trips it; a 0-day switch trips at once. Happened: `alive:
last brain commit 0 days ago ... the switch trips at 60 days (shallow clone ...)`; selftest 4/4.

## 8. `tune.py`: the commit history you can hear

Mechanism: each commit touching brain/ is a note in ABC notation; pitch from files touched on a pentatonic scale, length
from the silence before the next commit; written to `_songs/`. The charter asks for rhythms; this is the one organ that
makes one audible. Subject: `git log -- brain/`. Bar: a valid ABC header, every note on the scale, and the file says when
the clone is shallow. Happened: `_songs/2026-11-05_brain-commits.abc`, six commits visible in this shallow clone:
`a2 D2 C2 C2 | C C |]`, with the comment that on a full clone the song starts on 2026-10-27. Selftest 4/4.

## 9. `genome_drift.py`: the mutation rate of the genome

Mechanism: the dated copies of the global CLAUDE.md in _archive/ are generations; lines added and removed between each
pair are the mutation rate; a line removed and later put back is a flip-flop, a rule changed more than once; a copy of
0 bytes is named as a fault. Subject: 22 archive copies plus `_me/global-CLAUDE.md`. Bar: counts match a synthetic
history (selftest 3/3) and the real run names the empty copies. Happened: 23 generations over 7 days, 194 line changes,
27.7 a day. The genome grew from 44 to 62 lines by 2026-10-31 18:35, fell to 21 at 2026-11-01 01:42 (57 lines removed
in one step), to 3 at 2026-11-03 09:55 and to 0 at 10:05, and `_me/global-CLAUDE.md` is 0 bytes now. Four flip-flops,
the top one the branch-deletion rule (4 changes). The first run called the empty copies a fault. The council said they
were emptied on purpose, and that was verified (claim C9): commit 3d02ba80, Max, 2026-11-03 10:05, "Empty both CLAUDE.md
stubs", eight minutes after fc749b0f archived the full rules byte for byte under `_me/archive/startup_2026-11-03/`
(`global-CLAUDE.md`, 2,445 bytes, and `project-CLAUDE.md`). So the genome did not die; it moved, and the script now says
EMPTY without judging. The refuter went further: snapshot.ps1's copy of that minute shows Max's live PC file was 0 bytes
too, still so at 23:43, and the intent lives only in the commit title; `PLANS_IN_USE.md:20` still names the root
CLAUDE.md as "the limits that bind every session", which is standing drift for Max to settle (the ceedfaaa handoff of
2026-11-05 had seen it). What stands: the pulse's GENOME line cannot tell a chosen empty from a lost one, since live and
copy are equal when both are empty, and the archive copies are the only readable history of the rules.

## Three notes that are organs without a script

- `2026-11-05_prophecy.md`: nine sealed bets about this brain's next thirty days, with probabilities, to be Brier-scored
  on 2026-12-05. The strange loop is deliberate: the brain may read its own prophecy and act on it.
- `2026-11-05_council-of-instances.md`: thirteen sessions of the same model asked the same three questions at once; what
  they answer, verbatim, and what it changed. If they answer nothing useful, that is the finding.
- `2026-11-05_ephemeral_wave-of-thirteen.md`: the first note written with its own expiry.

## Kill rules and consumers (added after the council, 2026-11-05)

Two council objections apply to every organ at once. From the LP-007 session: nine files in one day breaks the soup
plan's "don't generate more than we can decide", so each organ needs the kill condition that retires it. From the soup
session: each receipt must name the file that reads it, or it is unpaid on arrival. Both are met here. The date is the
prophecy's scoring date, 2026-12-05, so one session can judge the batch and the bets in one sitting.

| organ | who reads its receipt | killed if, by 2026-12-05 |
|---|---|---|
| `spore.py` | `_lineage.md` (a spore grown anywhere but a scratch folder leaves a line naming the ground) | no spore has grown outside a scratch folder |
| golden record | `_drills/` (the next fire drill may give a fresh agent the record alone as the minimum) | a drill with the record alone scores more than 2 of 7 tasks below the whole brain |
| `benford.py` | `library/benford.tsv`, read by prophecy claim 9; the human half is `.claude/agents/numbers-auditor.md` | no flagged note has led to one corrected or sourced number |
| `ephemera.py`, `_canary/` | `ephemera.py` prints DUE; `_archive/ephemera.tsv`, read by prophecy claim 5 | the counter has not been refreshed since 2026-11-01 (then both organs are theory), or the first burn removes a note someone still needed (restore it, compost the organ) |
| `lot.py` | `_lots.tsv`, read by prophecy claim 3; a STALE or DEAD grade is read by whoever fixes the note | fewer than 5 rows, or no STALE grade has led to a fix |
| `wax.py` | `test_organs.py` (a broken seal fails the brain's test) | sleep's manifest shows the same per-file drift for every sealed note at any moment (council claim C3: verified false on 2026-11-05, the manifest is hand-run and was nine days stale), and Max does not value the seal travelling with the file |
| `testament.py` | the session that finds the switch tripped (the TELL section) | Max says the switch or the MAY GO list is wrong, or the switch trips falsely on a shallow clone |
| `tune.py` | nobody; it is an ornament | killed by default unless someone has listened: a `_songs/` file written by another session, or Max saying keep |
| `genome_drift.py` | `pulse.ps1`'s GENOME line cannot tell empty from empty; this report can | the genome is restored and quiet (under one line change a day for 30 days), after which it runs monthly or not at all |
| prophecy | the scoring session on 2026-12-05 | never scored by 2026-12-20: compost it with the Brier unfilled, which is itself the finding |
| council | this pull request and the replies in it | none; it is a record |

## What this batch found about the brain, apart from itself

- The genome backup is empty by Max's choice since 2026-11-03 (commit 3d02ba80), with the rules archived under
  `_me/archive/startup_2026-11-03/`; nothing in the brain's own notes said so until the council did, and the pulse's
  GENOME line reads SAME for two empty files. Prophecy claim 6 was placed before this was known and will likely lose;
  it stays as placed, since the prophecy's rule is that bets are not improved afterwards.
- `PLANS_IN_USE.md:20` still points every session at the empty root CLAUDE.md for its binding limits (council claim C9).
- The "opened" column of `ideas/INDEX.md` is a one-time count from 2026-11-01 of path mentions in transcript text, made by
  a scan that is not in the repo (council claim C1); every organ that reads it, this batch's and brain_2's, waits on a
  producer. The lean study's `library/lean-study/pipeline/goal_78.py` already defines a READ properly (a Read tool call or
  a grep, cat or sed naming the file, after its creation, outside the session that wrote it) and is the natural seed.
- The library catalog's per-topic counts sit in a narrow band near 740, so the harvest hits a quota before it hits the end
  of the subject.
- `library/research-2026-11-02/APPLY.md` is stale on two of its seven waiting items.
- The brain's numbers, taken as a whole, look like measured things (Benford MAD 0.0096).

## What was not done

- Nothing was planted in another repository: the spore's natural first host outside Autotrade is AutoTradeGIT, which is
  Max's call, so the receipt is a scratch folder.
- No organ runs at session start or in the nightly: that would be a rule or a scheduled task, and both are Max's.
- The read counts (`note_reads.json`) are refreshed on the PC, so ephemera and the canary cannot burn or trip from the cloud.

<!-- wax: b42a1031d74212bd8d82a2cb15bc2087cf2c317ec1b60b3a329884221d6b8b40 -->
