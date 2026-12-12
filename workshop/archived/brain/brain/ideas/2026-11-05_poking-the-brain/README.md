# Poking the brain: what its files did when we did fun things to them (2026-11-05)

Max asked: "study the way our brain files behave when we do fun things to them." This note is the study. Three things were
done to the brain's files, or had already been done and never looked at. Every number here comes from a script in this folder
or from `library/ablation/analyze.py`, with the output saved beside it, and the numbers-auditor agent checked each one against
its source (nine were corrected). No model was called for this study (the model runs it reads were made on 2026-11-02 and cost
$4.73 then). Nothing in the brain was changed except adding this folder, the ablation
write-up, three bookkeeping lines and the regenerated ideas index. Cloud session, branch `claude/fervent-rubin-8t6eo7`.

## Fun thing 1: we gave sessions less brain, and watched what they did
On 2026-11-02 a pre-registered experiment (`library/ablation/PREREG.md`) ran 105 Sonnet sessions against four copies of the
world: the full brain, a pruned brain, a two-file brain, and no brain. The results sat in `results.jsonl`, swept into the repo by
an unrelated commit, until this session read them. Full write-up: `library/ablation/RESULTS.md`. In short:
- **With the full brain, sessions found all 8 recorded facts. Without it, 1 of 8,** and that one from general knowledge, said
  plainly as such. A lookup cost about 3 cents, 3 turns and 21,000 tokens. Searching for a fact that was not there cost more
  (about 4 cents, 9 turns, 62,000 tokens).
- **The pruned brain found 2 of 8.** Its pruning rule kept the summary note and the newest ten handoffs and dropped the dated
  savings notes, which is where 5 of the 8 facts live. It answered everything it still held.
- **Of 20 missed facts, 19 misses said "I could not find it".** The one confident wrong answer came from a kept note that gives a
  different number than a dropped note (250 against 800 tokens for the skill list): two numbers for one fact in the brain.
- **No arm ever gave a stale answer** on the 7 trap questions, and the full brain, which held every stale note, did not even
  mention the stale facts. But 4 of the 7 truths sat in the root `CLAUDE.md` every arm loaded, a file that is empty today.
- **Code tasks and neutral questions passed in every arm at about the same cost.**
- **Half the experiment never ran.** After two timeouts and a two-hour pause, the 106 remaining second-trial runs failed between
  00:41 and 00:42 on 2026-11-03, each with no output at all. One trial each means no difference here is settled; the
  pre-registered kill rules need the second trial.

## Fun thing 2: we watched the always-loaded file get trimmed, grow back and vanish
`snapshot.ps1` left 22 dated copies of Max's global `CLAUDE.md` (the file every session on the PC loads; the brain calls it the
genome) in `_archive/`. `genome_history.py` reads them; `genome_history.txt` holds the whole table and the removed lines.

| when | lines | bytes | what happened |
|---|---|---|---|
| 2026-10-27 03:18 | 43 | 3,167 | born (this copy is named without a time; its bytes match commit `d92481d4` of 03:18) |
| 2026-10-31 18:35 | 62 | 5,283 | peak, after four days of rules added at Max's request |
| 2026-11-01 01:42 | 21 | 1,976 | the trim on Max's word: 61 of the peak's 62 lines went, 20 new ones were written |
| 2026-11-02 11:37 | 24 | 2,445 | grew back 24% in 34 hours: three new rulings of 11-02, none of the trimmed lines |
| 2026-11-03 09:55 | 3 | 231 | replaced by a pointer to `_me/archive/startup_2026-11-03/` (Max's commit "Archive all session-start context") |
| 2026-11-03 10:05 | 0 | 0 | emptied (Max's commit "Empty both CLAUDE.md stubs"); the root `CLAUDE.md` went the same way |

- **One line survived the whole life word for word: the heading "## Never".** By the peak, 28 of the 43 birth lines still stood;
  the trim kept the bans and the asks but rewrote every sentence shorter.
- **Growth was the default.** Of the 21 steps between copies the file gained lines in 13, held in 3 and lost lines in 5, and
  every one of the five losses was a cut Max asked for, by the commit messages whose file sizes match those copies
  (`387c48fa` "Max's OK on cuts 1-5", `f36c1962` "rule batch approved by Max", `27a4414b` "cut hard on Max's word", and
  `fc749b0f` and `3d02ba80`, Max's own commits). Left alone, the file only grew.
- **A trim does not stay trimmed by itself.** 469 bytes came back in 34 hours, all new rules, which is the one kind of line the
  file was for. The research note (`library/research-2026-11-02/brain-memory.md`, section 1) predicted that auto-loaded text
  mostly does not raise success and does cost; Max's answer on 11-03 was to load nothing and keep the rules in `DECISIONS.md`
  and the archive. The backup in `_me/global-CLAUDE.md` is therefore empty by design, not broken; the last full text is
  `_me/archive/startup_2026-11-03/global-CLAUDE.md`, byte-equal to the 11-02 11:37 copy.
- **The file was changed in 23 commits between 10-27 and 11-03** (24 counting a merge), more than any brain file but the token
  board (32).

## Fun thing 3: we asked the brain's own search instead of a model, then took half its index away
`ask.py` is the brain's free lookup (no model, word matching over 6-line passages). `lookup_replay.py` asked it the same 23
questions the sessions got, twice: as the tool is, and with the pasted desktop transcript (`Planvibes/`) and the machine-made
idea drafts (the soup folders) left out. `lookup_replay.txt` has every row.
- **As it is:** the right passage was in the top 5 for 5 of the 8 facts (4 at rank 1), against 8 of 8 for a Sonnet session with
  Grep at 3 cents. For the 15 questions whose truth lives outside the brain, it rightly said "NOT IN THE BRAIN" 5 times and
  returned an unrelated passage 10 times. It never returned a stale passage (the stale notes sit in `_archive/`, which it skips).
- **Half the index is not notes.** 6,335 of 12,562 passages (50.4%; counts as of this run, which already includes the new
  ablation write-up) come from one pasted transcript and three folders of machine-written drafts, named in `lookup_replay.txt`.
  Three of the 23 top hits came from the transcript, three from the drafts.
- **Without that half:** 6 of 8 facts found, 6 of 15 correct "not in the brain", still 0 stale. One more fact, one fewer wrong
  passage, half the index. Small, and measured on 23 questions only.
- **The fact it could never find was the one every session found,** the Git Bash fix in `savings/savings.md:10`. The question
  is written in other words than the note ("gets turned into a paid prompt", "put in front"), and the tool needs the note's own
  rare words. Sessions rephrase; the tool cannot.
- **The study pollutes the brain it studies.** `lookup_replay_with_self.txt` is the same replay with this folder left in the
  index: `genome_history.txt`, which lists the trimmed lines, becomes the top passage for two trap questions and carries the
  stale answer for one of them (the old line "unless Max says so" about MCP features), and this README becomes the top passage
  for the one fact the tool could not find in its original note, because the README repeats the question's words. The clean
  replay skips this folder. A note written about the brain is read back by the brain; the research note's "feedback loop"
  (section 9, point 2) is not a figure of speech here.

## Side view: how the brain grew while all this happened
`brain_history.py` reads git (331 commits touched `brain/` between 2026-10-27 and 2026-11-05):

| day | commits | files | size |
|---|---|---|---|
| 2026-10-27 | 17 | 58 | 0.33 MB |
| 2026-10-29 | 10 | 75 | 44.5 MB (the media catalog) |
| 2026-11-01 | 90 | 694 | 64.3 MB (the soup, 5.6 MB of ideas; 8.1 MB in `_archive/`, 99% of it 27 dated zips of the max-buttons mod) |
| 2026-11-02 | 112 | 834 | 69.8 MB |
| 2026-11-05 | 4 | 1,087 | 83.4 MB (library 59.7 MB, `_archive/` 9.1 MB, ideas 8.8 MB, handoffs 1.0 MB) |

Since the startup context was archived on 11-03 the brain has had 4 commits a day, against 112 on 11-02. Correlation only:
Max also paused heavy jobs. Most rewritten files: the token board (32 commits), the genome backup (23), the max-buttons mod
source (21), the "remaining" list (20), the brain's own map `CLAUDE.md` (17), `CONTEXT.md` (12).

## What it means (measured first, my reading marked)
1. Measured: the brain's value in this test is lookup of recorded numbers, at about 3 cents a fact, and nothing else moved.
   My reading: that is enough to keep it, and no reason to load it by default, which is what Max did on 11-03.
2. Measured: pruning by "what sessions opened" kept the wrong files; the measured numbers live in dated `savings/` notes and in
   handoffs older than ten. My reading: any future pruning rule should be checked against `questions.json` before it runs.
3. Measured: two notes hold two numbers for the skill-list cost, and a smaller brain picked the wrong one. My reading: this is
   the supersession problem the research note ranked second; one line in the newer note naming the older one would fix this case.
4. Measured: the always-loaded file grew whenever nobody cut it, and regrew after the trim. My reading: an auto-loaded file
   needs a standing size rule or a standing cutter, or it ends where this one did.
5. Measured: half of the brain's search index is pasted or machine-made text, and leaving it out helped a little. My reading:
   `ask.py` should skip `Planvibes/` and the soup folders; it is a tool, not a rule, and the change is one line.

## What next, with the price and what would kill each
- **Finish the ablation's second trial** on the PC: `python library/ablation/replay.py`, about $5 going by the first trial and
  most of a day of wall clock (the first trial took 6.5 hours for 105 runs), after checking the arms still exist in Temp. Kills:
  if the spread between trials is as large as the memory gap, the gap was noise.
- **Rerun the pruned arm with a corrected rule** (keep all of `savings/` and all handoffs): under $1 for 23 questions (the pruned
  arm's 23 answers cost $0.63 in the first trial; a bigger pruned brain costs a little more). Kills: if
  the corrected pruned arm still misses facts the full arm finds, the brain cannot be trimmed by folder.
- **The `ask.py` skip list**, free; measured here as +1 fact of 8. Kills: a fact found today that the skip list hides.
- **A supersession line** for the two skill-list numbers, free. Kills: a third note with a third number, which would mean the
  problem needs a ledger, not a line.
None of these were done. They change tools or need model runs, and Max decides those.

## Files here
`brain_history.py` and `.txt` (git growth and rewrites), `genome_history.py` and `.txt` (the always-loaded file's life),
`lookup_replay.py` with `lookup_replay.txt` (the free search against the 23 questions) and `lookup_replay_with_self.txt` (the
same with this folder indexed, run with `--with-self`). All read-only, standard library, run with
`python -I -B <script>` from anywhere in the repo. The ablation write-up is `library/ablation/RESULTS.md`; its raw analysis is
`library/ablation/analysis.txt`.
