# Breeding the brain: twelve ways to remake it (2026-11-05)

Asked for by Max on 2026-11-05 and approved for wave 1. This file has the twelve ways. Mechanism 1 was tried once, on its
real subject, and the result is at the end. The other eleven are proposals: none of them has run.

**Read first so as not to rediscover.** On 2026-11-05 sibling sessions opened draft PRs that already cover some ground.
#84 bred nine child brains: witness (hash-chained agent acts), forgetting (byte budget plus epitaphs), doubting (paths,
emptiness, counts and dates checked against the repo), reflex (8 lines about the file in hand), parasite (lives inside
the host projects), liar (planted lies to measure the doubter's recall), bookmaker (dated promises settled), quorum
(claims count only with two witnesses) and hollow (records the questions it was asked). #88 added uptake: material
taken in from outside at a repair moment. #81, #83 and #85 cross-pollinated the map, built structures and turned the map
into verbs. **None of the twelve below repeats one of those.** Where a way builds on one, it says so.

Tags: **[V]** a variation on bud, cross, clone or compost (at most four allowed; three used). **[F]** forgets or
shrinks. **[M]** useful to an agent mid-task. **[W]** notices the brain is wrong without a human telling it.
None of them needs Max to do anything. Two would change a format another file names (5 and 6's chain variant). Those
stop at a proposal and name the ruling they need.

---

## 1. Replay: re-run the measurement behind a claim  [W]  (TRIED, results below)

**Mechanism.** A claim the brain calls "measured" is stored with what measured it. Replay runs the same measurement
again from the repo and gives each claim a verdict: SAME, DRIFTED (grew), SHRANK (got smaller on an append-only
file), WRONG (the meaning fails, not only the number) or MOVED (the quoted text is gone). The doubter (#84 brain_3)
checks that a path exists. Replay re-does the arithmetic and re-reads what the measured thing actually is.

**First subject.** The "measured, not inferred" chain claims in `plans/research/BRIEF_section7_2026-11-05.md` §7.5 and
§7.6, which were copied into `BRIEF_FINDINGS_2026-11-05.md` §5 and `AGENT_WAVES.md` line 36. These are the two faults
the brief told me to look at first.

**Worked if (stated before running):** every claim gets one of the five verdicts with no human judging it, and at
least one claim comes back as something other than SAME. If all 28 come back SAME, replay produced nothing on this
subject and that gets reported.

## 2. Contradiction pairs: two notes about the same noun with different numbers  [W]

**Mechanism.** Gather every sentence in brain/, plans/research/, AGENT_WAVES.md and `.claude/skills/*/SKILL.md` that
puts a number next to a counted noun (skills, seeds, tests, chains, lines). Group them by noun. Any group whose numbers
differ by more than 10% gets surfaced as a pair, and the newer measured one is marked to win. This checks note against
note. Replay checks a note against the repo. The pair can be found even when nobody knows how to measure the noun.

**First subject.** Skill counts. `.claude/skills/librarian/SKILL.md:3` says "~1,220 custom skills", and that is the
text every session sees in its skill list (this one did). `AGENT_WAVES.md:214` says 2,496, and `ls skill-library |
wc -l` gives 2496 today.

**Worked if:** the first run surfaces the librarian/AGENT_WAVES pair plus at least one other pair that #84's
`doubt.py` does not list. It failed if the pairs are mostly units mixing (KB against lines) or more than half are noise
on a hand check of the first 20.

## 3. Forecasts: the brain bets on in-flight work and keeps a Brier score  [W]

**Mechanism.** When agents post CLAIM lines on #41, the brain writes one probability per card before the work lands:
P(PR opened), P(its check.sh passes), P(it reports a kill-rule refusal). Each forecast is drawn only from what the
brain holds, such as hotspots, errata counts and lineage. When the DONE lines arrive, each forecast is scored. The
bookmaker (#84 brain_7) settles promises the notes made. This one measures whether the brain knows anything about the
project: a brain whose forecasts are no better than a coin knows less than it seems to.

**First subject.** The seven wave-1 claims posted on issue #41 at 2026-11-05 22:13Z: GT128, GT124, GT541, GT542,
GT543, GT10 and 1F.

**Worked if:** the mean Brier score over the 21 forecasts is below 0.25, the score of always saying 0.5. Above 0.25
means the brain's picture of the project is worse than ignorance, and that is a finished, useful result.

## 4. Apoptosis: an organ that never fires schedules its own death  [F] [V: compost of an organ, not an idea]

**Mechanism.** Every organ (a chain, a script, a folder) whose file has had no writes for 28 days writes a death date
into a ledger beside itself, together with the one writer that would revive it. Sleep checks the ledger. If the writer
fires before the date, the notice is withdrawn. If not, sleep lists the organ as DEAD with its reviver named, and the
emptiness stops looking like coverage. Compost retires an idea that failed. Apoptosis retires a part of the body that
was never used.

**First subject.** `shared/drift.chain.jsonl`: 0 lines, created 2026-10-08. Its writer is `tv-core/tv_core/drift.py`,
and HUNT_RING0 cand_7 found that only an experiments caller uses it. (`agent_actions` is left alone: GT542 claimed it
at 22:13Z.)

**Worked if:** after one sleep the ledger names drift.chain with a date and `tv_core.drift` as its reviver, and the
count of empty chains with no named reviver goes from 3 to 0. Whether a DEAD organ is then deleted is a format question
for Max. This mechanism only stops the empty file from lying.

## 5. Copy to pointer: a mirror that is a prefix of its original becomes a hash and a byte count  [F]

**Mechanism.** For each copy the brain keeps of a file that lives elsewhere, test whether the copy equals the original
or is a byte prefix of it. If so, the copy carries nothing the original does not. It is replaced by one line: path,
byte length and the sha256 of that prefix. That is about 100 bytes for a 149 KB file, so here the hash really is
smaller than what it commits to. A copy that has diverged is the interesting case and gets kept and flagged.

**First subject.** `brain/_me/DECISIONS.md`. Measured: 149,004 bytes, and `cmp` says it is identical to root
`DECISIONS.md` up to its own end ("EOF on brain/_me/DECISIONS.md after byte 149004, line 206"). It is the original
minus its last 6,153 bytes, the four newest rulings.

**Worked if:** the pointer line verifies against `DECISIONS.md` (the sha256 of its first 149,004 bytes matches). The
same test over all of `brain/_me/` (4.8 MB) should find every pure-prefix or identical copy. Success is a measured
byte count that could go with nothing lost. `brain/_me/*` is regenerated by `snapshot.ps1`, so the change belongs
there and not in a hand edit.

## 6. Git is the archive, the tree is the cortex: fold closed notes to one line plus a commit  [F]

**Mechanism.** A closed note (a handoff whose next step is "None", a RESUMED one, or an archived packet) is folded to
one ledger line: date, title, next step, and the commit sha where its full text lives. The file then leaves the
working tree. Nothing is lost: `git show <sha>:<path>` brings it back. The charter's "never deleted" is kept by git
rather than by the disk, which is 98% full on the PC. The forgetting brain (#84 brain_2) sheds by read count under a
budget. This sheds by status and keeps an exact address for every byte.

**First subject.** `brain/handoffs/archive/`: 69 files, 1.1 MB.

**Worked if:** the tree shrinks by at least 1 MB, and on five questions whose answers were in archived handoffs,
`ask.py` still points to the ledger line and `git show` returns the original. Note that this sandbox's clone is shallow
(`git rev-parse --is-shallow-repository` → true), so the round trip has to be proven on a full clone.

## 7. Confidence half-life: claims fade by kind instead of being deleted  [F] [W]

**Mechanism.** Each claim the brain shows is given a measured-at date and a half-life by kind. A count of a growing
file lasts about 3 days, a path about 30, a ruling never decays. When it is read, a claim past two half-lives is shown
marked `~stale (measured 2026-10-27)`, or left out of the auto-loaded brief. The brain does not need to know a claim is
wrong to stop pushing it.

**First subject.** `brain/CONTEXT.md` (4,079 bytes, every line dated). It has counts such as "272 memory files" and
"273 files", paths such as `handoffs/2026-11-02_1236_47a653fe.md`, and rulings.

**Worked if:** decay predicts error. Replay (1) and #84's doubter are run over CONTEXT.md. The share of WRONG or
DRIFTED among claims marked stale is at least twice the share among fresh ones. If stale and fresh are wrong at the
same rate, half-life is just age and should be composted.

## 8. Claim-time briefing: the brain answers the CLAIM line, not the session start  [M]

**Mechanism.** When an agent posts `CLAIM GT<n>` on #41, the brain puts together a packet of at most 10 lines about
that card: the lineage that names it, errata and verdict rows that mention its files, open PRs touching the same paths,
and sibling claims on the same chain or module. It replies under the claim. Reflex (#84 brain_4) answers about the file
in hand. This answers about the job, at the one moment every agent is guaranteed to stop and write.

**First subject.** GT542 (trial ledger, writes `shared/agent_actions.chain.jsonl`, claimed 22:13Z). The packet should
say that `tv-forge/forge/api.py:44` already writes ACTION entries to that chain, that PR #84's witness chain uses the
same recipe, and that BRIEF_section7 §7.5 explains why the chain matters.

**Worked if:** on GT542 and two other wave-1 claims the packet holds at least one fact the claim text does not mention,
and the agent's PR uses it or cites it. A packet nobody uses is noise and counts as failure.

## 9. Rebuild tripwire: a new card that matches a REJECTED verdict is stopped and shown why  [M]

**Mechanism.** The 2,840 lines that say REJECTED in `plans/plan_appendix/HUNT_RING*_VERDICTS_2026-10-31.md` are indexed by the
files and nouns they name. When an agent opens a branch or a CLAIM whose files or nouns match one, the brain answers in
one line with the old reason and the condition under which it would no longer hold. This stops the project paying
twice for the same refusal. It is aimed at the moment of action, not at reading time.

**First subject.** HUNT_RING0 `cand_7.md`: "`shared/drift.chain.jsonl` empty since 10-08 | REJECTED | `tv_core.drift`
has only an experiments caller and needs captured AI calls, which nothing makes today".

**Worked if:** the last 30 CLAIM/DONE lines on #41 are replayed through it and it fires on at least one, with false
fires at or below 1 in 5 on a hand check. Zero fires on 30 lines means the verdict files and the live work no longer
overlap, which is worth knowing too.

## 10. Antibodies: one-line falsehoods matched against outgoing posts  [M]

**Mechanism.** When a falsehood has spread once (one session wrote it and others copied it), the brain stores an
antibody in one file: the false sentence pattern, the disproof command and the correction. Before an agent posts to
#41 or writes a PR body, its text is matched against the antibodies, and a match prints the correction. Errata record
what went wrong in code. Antibodies block a repeat of a specific false statement that sessions make.

**First subject.** The "0-byte `_me` copies mean the backups are broken; refill them" falsehood. It was posted
2026-11-05 13:57Z, corrected 14:07Z (emptied on purpose in 3d02ba80), and had already been copied by PRs #81, #83 and
#85 within minutes.

**Worked if:** the PR bodies of #81, #83 and #85 are re-run through the antibody and all three are matched. The 14:07Z
correction post is not matched (it contains the pattern only to negate it). In the next wave, no PR repeats the
falsehood.

## 11. Bud into an invariant, then delete the prose  [V: bud] [F]

**Mechanism.** A measured claim that is stated again and again in prose is budded into one executable check (a pulse
line or a test). Each prose copy is then replaced by a pointer to the check. The fact keeps being true or loudly stops
being true, and the brain carries it once instead of eighteen times. The ordinary bud turns an idea into code. This bud
also removes the prose it came from.

**First subject.** The empty-chains fact: `agent_actions` appears in 18 `.md` files outside `ALL_PLANS_2026-10-28/`.
The core statement ("three chains are empty") is copied in BRIEF_section7, BRIEF_FINDINGS, AGENT_WAVES, two
`workspace_limiters.md` copies and HUNT_RING0. Replay's chain-lines rows are already the check.

**Worked if:** a pulse line `CHAINS empty: agent_actions capability drift` appears, and it changes on its own the day
GT542 lands a line. It failed if the prose copies stay because each is quoted as evidence somewhere. In that case the
pointer has to sit beside the prose, not replace it, and the shrink is zero.

## 12. Frozen control: clone the brain at a commit and race it against the living one  [V: clone]

**Mechanism.** The brain at a fixed commit is kept as an untouched control (a commit id, not a copy). The living brain
and the control answer the same fixed exam through `ask.py`. The exam includes questions whose answers changed after
the freeze, and questions the brain cannot know (where the right answer is NOT IN THE BRAIN). Growth that does not beat
its own past self is accumulation, not learning.

**First subject.** Control is root commit `8c40424b` (main at 2026-11-05 22:00Z). The exam is #84 brain_9's five
questions plus five written from DECISIONS.md rulings added after 8c40424b.

**Worked if:** at the next sleep after 2026-11-19, the living brain beats the control by at least 2 of 10 questions,
counting a correct NOT IN THE BRAIN as a win. A tie means two weeks of growth added nothing an agent can retrieve.

---

## Count against the rules

- At most four variations: three ([V] on 4, 11, 12). The other nine (1, 2, 3, 5, 6, 7, 8, 9, 10) are mechanisms that
  bud, cross, clone and compost cannot express.
- Forget or shrink, at least two: five (4, 5, 6, 7, 11).
- Mid-task, at least two: three (8, 9, 10).
- Notices it is wrong, at least one: four (1, 2, 3, 7).
- Needs Max: none to run. Two would change formats other files name: 4's deletion step, and the registry fold in the
  results below. Both stop at a proposal.

---

## What happened when mechanism 1 (Replay) was tried

The cheapest with a real subject, because the subject had numbers in it and the measurements are a single pass over
files in this checkout. Code: `2026-11-05_breeding-the-brain/replay.py`, standard library only. It streams the chains
(the largest line is 1.7 MB) and takes 0.1 s. `python replay.py --selftest` → `selftest 7/7` on a planted repo. Full
output: `2026-11-05_breeding-the-brain/replay_2026-11-05.txt`.

```
replayed 28 claims: SAME 19, SHRANK 4, UNCHECKABLE 1, WRONG 4
```

**SAME (19).** The line-length numbers are exactly right: median 1,842, p90 2,948, max 1,701,111, the output_sha256
field 652,668 and the outputs field 358,500. So are 14 of the 17 chain line counts. The three empty chains are still
empty.

**WRONG (4): the numbers hold but the reading of them does not.** CONTRACTS.md defines `outputs` as "absolute paths of
the files the run produced".

- "It stores `outputs` (358 KB of content)": the field is **4,326 file paths, no content** (`C:\Autotrade\tv-screener\cache\kraken_ohlcvt\...csv`). The leaf holds no data.
- "The hashes are larger than the content they commit to" (BRIEF_section7 §7.6, copied into BRIEF_FINDINGS §5): of
  the 652,668 characters of `output_sha256`, **276,864 (42%) are hash digits**. **349,848 are the same paths again, as
  dict keys.**
- The proposed fix, "move `outputs` and `output_lines` to content-addressed files", has nothing to move. The real
  bloat is **the same 4,326 paths written three times**, as the outputs list, the output_sha256 keys and the
  output_lines keys: 1,049,544 of the line's 1,701,111 characters.

What that changes: folding the three fields into one `path -> [sha256, lines]` map, measured over the whole registry,
shrinks the chain from 8,097,935 bytes by **1,579,604 bytes (19.5%)**. Nothing leaves the chain, so the Trillian caveat
in BRIEF_FINDINGS ("a chain of hashes is useless if the blobs are lost") does not arise. There is no content store to
lose. It is still a format change for `tv-core/tv_core/registry.py` and CONTRACTS.md, and lines already hashed cannot
be rewritten. So it is a proposal for Max, not something this file does.

**UNCHECKABLE (1).** AGENT_WAVES.md:36 says "some `output_sha256` values are larger than the thing they commit to".
Each value is 64 hex characters. Whether any file is smaller than 64 bytes needs the files, which are on the PC. Every
one of the 4,326 has `output_lines` = 3 or more. That is not a byte size, so this stays unproven either way.

**SHRANK (4), the result nobody asked for.** Three append-only chains have **fewer** lines in git than BRIEF_section7
counted: registry 3,496 against 3,519, bus 285 against 301, packets 87 against 88. The registry is 7.7 MiB against the
stated 7.8. The section says it measured `C:\Autotrade\shared\*.chain.jsonl` on the PC. The likeliest reading is that
the PC's chains are ahead of what is committed by 23, 16 and 1 lines. That is unverified (this clone is shallow, one
commit touches these files, and the PC is out of reach). If it is true, the git copy of the record lags the record.

**Was it worth it?** Yes, by its own criterion: 9 of 28 claims came back other than SAME, with no human judging. Four
of them show the most-copied fault in the brief was misread. It was not a "hash larger than payload". It was the same
path stored three times, and the fix the brief proposes would not have found it.
