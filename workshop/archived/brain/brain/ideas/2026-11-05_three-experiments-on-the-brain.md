# Three experiments on the brain (2026-11-05, cloud session 012R3CnZ)

Max: "execute the most complex coding work and experiments on the brain files you can fathom", then "do it with the help of the
other sessions you can message". Thirteen sibling sessions were already on the brain that hour (PRs 80 to 86: the soup revived, the
cross-pollination note, the connectome and rhythm, the structures, the four child brains, the verb map, LP-007). None of them was
measuring whether the brain helps a fresh session, which `library/research-2026-11-02/APPLY.md` calls the question everything else
rests on. So this session took the measuring: three experiments, each with a kill rule written before its data existed, each judged by
code or by a reader who did not write it. Every sibling got one message naming the claim and asking for exam questions; replies are
recorded at the end of this note.

## 1. Ablation replay, run 2: does the brain folder help a fresh session?
Run 1 (`library/ablation/PREREG.md`, 2026-11-02) had been made on the PC and never reported: 111 of its 216 calls timed out on the
memory-starved machine, trial 1 never completed, and so its kill rules could not be evaluated (`library/ablation/run2/RUN1_ANALYSIS.txt`
holds its own analysis, run here unchanged: memory items full 8/8 against none 1/8 at a lower cost per run, traps 7/7 everywhere, code
tasks passing in every arm that finished). Run 2 is the completion, in this container, with the design kept and the changes written
down before the first scored call and sealed by the prereg-clerk (`library/ablation/run2/PREREG_run2.md`, `SEAL.md`):
- the same four arms, built from a clean export of origin/main (commit 0efc73c2), plus a fifth, **asked**, which is the full brain with
  one more pointer line telling the session to query `brain/ask.py` first and Bash allowed for that command alone;
- 57 questions (24 memory, 15 trap, 18 neutral): run 1's 17 survivors after re-verification against today's files, and 40 new ones
  drafted by a subagent that read the files and checked mechanically by `verify2.py`; six of run 1's questions died because their truth
  left the project files (the root CLAUDE.md is empty since 2026-11-03; the money limits are 12x since D206);
- isolation proved by probes before scoring: every real path denied, a planted canary found only in the full arm, the none arm given
  no instruction file; the probe also found run 1's question keys inside the full arm's copy of the brain, so `brain/library/ablation/`
  is excluded from every arm;
- 570 scored calls, five at a time, one look at the data, a $30 cap;
- kill rules 1 to 3 as run 1 wrote them, the 2026-11-02 amendment reading of rule 2, a pre-stated reading for the asked arm (H4), and
  a count of how often the brain's own stale backup of DECISIONS.md misleads an arm;
- 🛑 the four code tasks of set A were not run: their test suites need the projects' dependencies this container lacks, and run 1 had
  every arm passing the tasks it finished. Nothing here is evidence about coding help.

**Result (`library/ablation/run2/RESULTS.md`, 570 of 570 cells, no errors, $18.62, one look):** the brain works as a lookup, and a cheap
one. Memory items: full brain 47 of 48, no brain 4 of 48, pruned 36 of 48, the map alone 2 of 48; the full brain cost 3.1 cents a run
against 5.4 without it, because a session without the brain searches longer, and over all 114 runs per arm the brain arms were the
cheapest (3.0 cents) and no brain the dearest (4.6). Traps: no harm, full 28 of 30 against none 23 of 30, stale answers 2 against 7. No
kill rule fired: trimming by run 1's rule is not free (it drops the savings notes: pruned 3 of 14 on those items against full 14 of 14);
no brain neither ties the full brain nor costs less; traps go the brain's way. The brain's own lookup tool, ask.py, tied the full brain
on brain facts and was cheaper there (minus 1.0 cent a run) but lost 4 of 36 project-file facts, so under the pre-stated reading it is a
worse front door than Grep for a session in general. The stale backup of DECISIONS.md misled no brain arm on the seven traps named for
it; read by eye, the one trap where the brain hurt (`t2_amp_policy`) is a case of a handoff newer than the ruling displacing the ruling,
and whether D205 or that handoff is the truth about AMP is Max's call. Exploratory: on Max's newest money instruction, which lives in a
toml comment, the no-brain arm answered with D206's row and the asked arm once answered from the stale backup; a D row would end both.

**Run 2b, the siblings' bank (`library/ablation/run2b/RESULTS_run2b.md`, sealed 15:17 UTC, 170 of 170 cells, $6.91, one look):** the
answer to run 2's stated weakness that its drafter knew the brain. Seventeen memory questions from ten sibling sessions that never saw
the design, keyed by four drafting and four refuting agents and checked against the arms: full brain 33 of 34, ask.py front door 34 of
34, pruned 18 of 34, the map alone 8 of 34, no brain 0 of 34; full cheaper than none by 1.8 cents a run. The pre-stated replication
threshold was a 0.50 gap; the gap is 0.97. The refuters had flagged twelve questions as guessable without the brain because the facts also
sit in pasted copies elsewhere in the repo; inside the arms the no-brain sessions passed none of them. On brain facts ask.py did at least
as well as Grep and cost less (minus 1.5 cents a run), so, with run 2, the ask.py line helps for brain facts and hurts for project facts:
its wording is the open question, not its existence.

## 2. Stale law: text that still states a ruling DECISIONS.md has since changed
DECISIONS.md is append-only: a changed decision gets a new row naming the old one. Nothing walked the other way and asked which notes,
skills, harness files and plan cards still state the old row. `brain/stale_law.py` does, read-only: it parses the 202 rows into a
supersession graph (supersedes, replaces, amends, narrows, lifts, retires, "no longer applies", "SUPERSEDED by"), tells a full change
from a partial one, and then finds files that cite a superseded ruling on a line that asserts a rule about the part that changed and
never name the superseder, or that carry a literal of the old rule (its dollar figures, its quoted phrases). Report:
`library/stale-law/REPORT.md`; edges in `edges.tsv`; every hit in `hits.jsonl`; `precision.py` scores a reader's labels.

**Version 1 was killed by its own rule.** It drew 311 hits; a reader who had not seen the script labelled a seeded sample of 20:
4 FINDING, 16 NOISE (precision 0.20, exact 95% interval 0.06 to 0.44; the rule said fewer than 5 of 20 is noise). The reader's patterns
were mechanical and are built into version 2: nine of the noise rows were dated dumps older than the ruling; OPEN rows that a later
ruling merely answered were counted as reversals; "replaced by Dn" inside a row's text was read as being about that row; an old-literal
hit named the wrong line; and a citation of an id in a sentence that is still true (a stale id, not a stale claim) was counted. Version 2
keeps a hit as live only in a file a session reads today (skills, harnesses, rule files, brain notes, plan cards) or dated after the
ruling, counts answered questions apart, reads the passive form only in the status cell, requires the citing line to assert a rule and
share a topic word with the part of the ruling that changed, and names the right line. Dates are real: the checkout was unshallowed
(1,542 commits) for this, which also changed the novelty result below.

**Versions 2 and 3, each read blind by a fresh reader** (`library/stale-law/PRECISION.md`): version 2 kept 59 live hits in 42 files and drew
10 FINDING of 20 (precision 0.50, interval 0.27 to 0.73); version 3 added the second reader's fixes (ledger mirrors and SUPERSEDED banners
are history, generic literals dropped, partial rulings need a distinctive word, only the active plan is live), kept 41 live hits in 33
files and drew 9 of 20 (0.45, interval 0.23 to 0.68). Rule files and skills are where it earns its keep (15 FINDING of 22 judged);
harness and brain-note hits need a human more often than not. A fourth pass was not made: two readers in a row put it near one half, and
tuning further would be tuning to the readers. The third reader's leftover patterns are listed in PRECISION.md for a version 4.

**The findings themselves, confirmed by the first reader whatever the detector's precision:** rule-like files still tell a session
"never automate TradingView (D1)", lifted by D187 on 2026-10-24; "Kraken is never contacted (D74)" and "no scripted pulls from Kraken
(D74(c))", lifted by D183 on 2026-10-22; "paper only (D22), ever", replaced by D173 and D191; "sessions never switch MCP features (D172)",
replaced by D196. They sit in `skill-library/effort-relief/SKILL.md`, `skill-library/screener-ask/SKILL.md`, `skill-library/terms-gate/SKILL.md`,
`harnesses/projects/pc-instance-brief.md`, `harnesses/projects/pc-feed.md`, `MASTERFILE.md` and `LIVE_PATHS.md`, among others. Nothing was
edited: which of these to correct, retire or mark as history is Max's call (rule files are his), and this note only points.

## 3. Novelty: does the brain's past predict a new note beyond its vocabulary?
`library/research-2026-11-02/APPLY.md` had parked a zlib-dictionary test as a health score with no significance test. A subagent wrote
`library/novelty/PREREG.md` first (design, statistics, kill rule), then `novelty.py` (standard library, `--selftest`), then ran it.
**Run 1, ALIVE:** on the 60 newest datable notes, the brain's own past compresses a new note 2.0 share points better than the same past with
its words shuffled (paired mean difference -0.0195, bootstrap 95% interval -0.0264 to -0.0137, sign-flip p at the floor of 0.00005);
3.7 points better than other-project text; 9.3 points better than no dictionary. 19 of 60 notes are predicted beyond vocabulary by more
than 0.02. The least predicted notes (candidates for the most new information): the GT526-535 and GT516-525 result pages, card-hunt-lessons,
the fd671581 handoff, online-layouts, the final-touch prompt, applied, usage-atlas-lessons. Compression is not understanding: a low share
can be a template, a high share can be a log of numbers. Run 1 could date only 81 of 242 notes because the checkout was shallow.
**Run 2 (real git dates, 241 of 246 notes dated), KILLED:** the past predicts a new note no better than its shuffled words (paired mean
difference -0.0018, interval -0.0076 to +0.0039, p 0.55); only 5 of 60 notes beat vocabulary by 0.02. Run 1's effect was an artifact
of the narrow filename-dated slice, and the pre-registered verdict is the one with real dates: the measure is not adopted as a health
score. **Run 3, exploratory and post-hoc, not a verdict:** with vendored third-party skill copies under `_me/archive/`, archived handoff
scripts, this session's own outputs and notes over 64 KB taken out of the corpus (189 notes), the difference returns to -0.0152 (interval
-0.0252 to -0.0066, p 0.0014) and 20 of 60 notes beat vocabulary. So run 2's null came largely from text that is not the brain's own
notes; run 3 was designed after seeing run 2 and can only explain, not rescue. If Max wants the health score, the honest route is a run 4
pre-registered with run 3's corpus rule on notes written after today.

## What the other sessions contributed
Eleven of the thirteen answered the 14:07 broadcast (the replies reached this session between 14:49 and 14:54, after run 2 was
sealed, which is why their questions became run 2b rather than entries in run 2). None was measuring whether the brain helps a fresh
session, so no design was folded. What they gave:
- **A second question bank, written by sessions that never saw this design, which became run 2b** (PRs 81, 83, 84, 85, 86, 87, 88, 90, 91, 94): 20 questions
  after removing duplicates, two facts that leak into AGENTS.md (issue 41, the 3.9 GB of RAM), two whose truth sits in files the arms do
  not carry (plans/, living_prompts/), and the ripe-seed question, which six sessions sent and which PR 90's own control run showed a
  no-brain agent can guess. PR 81 added the rule that the sleep-thresholds question must match both numbers, since STILL alone gives
  away 30. `library/ablation/run2b/sibling_bank_raw.json` holds them as sent.
- **Cautions taken into the record:** PR 84: `note_reads.json` records folder-glob reads, so a pruning rule that leans on read counts
  prunes little (run 1's pruned rule keeps the ideas files that file names; it kept 323 files of 1,040 here). PR 82: in-degree from the
  connectome favours tool files, so it was not used to define the pruned arm. PR 84 also withdrew the 0-byte-backup finding: those
  copies are empty on purpose, with the archive beside them.
- **Hooks offered to the stale-law detector:** PR 83 asked for the count of rulings its citation column misses (8 old rulings, 16 of 37
  edges; sent) and will fold the edge list into decisions_map. PR 94's doubt.py keeps `brain/_doubt/latest.tsv` (on PR 94's branch, not on main) in six columns and checks
  that a cited D-number has a row but not whether it was superseded; `stale_law.py` now also writes `latest_stale.tsv` in that shape so
  the two halves can be read by one pulse line once PR 94 lands. PR 88's hybrids check flags a hybrid whose parent changed by sha, a
  narrow cousin. PR 91 found that the soup's `living_judge.py` cites "D203, 2026-11-02" for a rule that has no D row at all: a phantom
  citation, which is doubt.py's kind of finding, not this detector's.
- **Proposals not taken, with the reason:** PR 87's arm "the start brief is the output of `brain/handoff.py brief`" (a file on PR 87's branch, not on main) (803 bytes against
  57,405 of open notes) needs a file that is on PR 87's branch, not on main; it is the right next arm once PR 87 lands. PR 86 proposes
  the stale-law detector as a second scorer for LP-007's offspring (a hypothesis resting on a superseded ruling dies before scoring);
  that belongs to LP-007's owner.
- **The doubting brain (PR 84) ran `brain_3/doubt.py` against this note and the four result pages** at commit 4cb234c6, in its own
  worktree: the four result pages 0 WRONG once its tokenizer learned a file name with a space and a `file:line` receipt; this note 3
  WRONG PATH, all three being files that live on sibling branches (named as such above now). It also rescored all 570 answers with the
  sealed key and `score()`: 0 mismatches against `results.jsonl`, every per-cell tally reproduced, the key's sha256 equal to the seal's,
  no pass regex that accepts "I could not find it". What it could not check: that the 24 memory facts are in the brain only, isolation
  beyond the 0-of-570 path count, and the statistics beyond the tallies.

## What this does not show
The ablation measures lookup of recorded facts by a fresh agent in one environment, not judgment and not coding; run 2's drafter knew
the brain, and run 2b answers that with questions from sessions that did not know the design (but did know the brain); four limits traps
are one event; a difference under about 0.15 in a pass rate is unresolved at run 2's size and about 0.2 at run 2b's. The stale-law detector finds ids and literals, not meaning; a ruling that changed without naming the row it changes leaves no
edge. The novelty measure is vocabulary and layout as much as content. None of the three says the brain should be reorganized; they say
where to look.

## Files
`brain/stale_law.py`; `brain/library/stale-law/`; `brain/library/novelty/`; `brain/library/ablation/run2/`; `agent-reports/prereg/2026-11-05-PREREG_run2*.md`.
Parents: `library/ablation/PREREG.md` (run 1), `library/research-2026-11-02/APPLY.md` (the parked tests), PR 83's `brain/structures/decisions_map.py` (on PR 83's branch;
citation counts; this is the complement, supersession).
