# Bred brains (2026-11-05): nine children of `brain/`, each one constitutionally different

Max, 2026-11-05: the brain file should breed a new brain that is bred and mutated, not reshuffled; then "breed more brains, even weirder ones". The first four
were bred in the morning and five weirder ones after; all nine were bred by
`brain/breed_brain.py`, which reads the parent's genes from its real files and refuses to call a child BRED unless at least
three genes changed under a named pressure, it has an organ the parent lacks, that organ's selftest passes, and it has done
one thing on a real subject in this repo. Each child lives beside the parent (`brain_1/` to `brain_4/`), has its own
`charter.md` (constitution), `CLAUDE.md` (map), `GENOME.json` (what changed and why) and `_lineage.md`.

## The parent's genome, as read from its files

- **written_when**: after the act: handoffs on stop, sleep REVIEWs, notes by a session looking back
- **agent_actions_recorded**: 0 lines in shared/agent_actions.chain.jsonl
- **growth**: accumulate: `_archive/` never deleted, `_lineage.md` append only
- **budget**: none: no cap on notes or bytes
- **judge_of_error**: Max: sleep.py 'Max answers each item'
- **self_check**: none: no organ checks a note against the repo
- **consulted_when**: session start (pulse.ps1 in the SessionStart hook)
- **mid_task_budget**: none: no bounded answer exists for an agent with a file in hand
- **ripe_days**: None
- **still_days**: 30
- **reproduction**: ['bud', 'cross', 'clone', 'compost']
- **unit**: one file in ideas/
- **hash_rule**: none: output_sha256 values exist that are larger than the thing they commit to (measured 2026-11-05)
- **owns**: its own body: 1089 files, which can drift from the code they describe
- **truth_intent**: every note is meant to be true; the detector's recall is unmeasured
- **claims_settled**: never: dated promises in notes are not revisited when their date passes
- **belief_threshold**: one: a line written by one session is memory the moment it lands
- **records_questions**: no: ask.py answers and forgets what it was asked, including NOT IN THE BRAIN

## The children

| child | operator | pressure (measured, not inferred) | genes changed | verdict |
|---|---|---|---|---|
| `brain_1/` the witness | mutation | shared/agent_actions.chain.jsonl has 0 lines: the brain records nothing about what agents did | written_when, agent_actions_recorded, hash_rule, consulted_when, unit | **BRED** |
| `brain_2/` the forgetting brain | meiosis | the parent only grows: _archive never deleted, 30 seeds, 58 MB of library, nothing prices forgetting | growth, budget, unit, consulted_when | **BRED** |
| `brain_3/` the doubting brain | conjugation | nothing in the parent checks a note against the world; its only error-detector is Max | judge_of_error, self_check, growth, unit | **BRED** |
| `brain_4/` the reflex | graft | the parent is a library nobody consults under pressure; its pulse speaks at session start, when nothing is at stake | consulted_when, mid_task_budget, growth, unit | **BRED** |
| `brain_5/` the parasite | symbiogenesis (inverted) | the parent's own body of 1,087 files drifts from the code: 72 claims in 44 notes contradicted by the repo | owns, written_when, growth, consulted_when | **BRED** |
| `brain_6/` the liar | mutation | brain_3 reports 72 WRONG claims and nobody knows how many it missed; recall is unmeasured | truth_intent, unit, judge_of_error, growth | **BRED** |
| `brain_7/` the bookmaker | meiosis | the parent is full of futures (about 2026-11-03, about a month, Next:) that nothing ever revisits | claims_settled, unit, growth, self_check | **BRED** |
| `brain_8/` the quorum | pollination | eleven sessions wrote to the brain at once on 2026-11-05; one half-wrong line was copied by three within ten minutes | belief_threshold, truth_source, owns, unit | **BRED** |
| `brain_9/` the hollow | conjugation | ask.py answers and forgets what it was asked; NOT IN THE BRAIN, its most valuable sentence, is lost to a terminal | records_questions, owns, growth, unit | **BRED** |

### `brain_1/`, the witness

Success, stated before trying: the chain verifies OK with at least one line while the parent's shared/agent_actions.chain.jsonl still has 0

What actually happened (`witness.py` on the real subject):

```
seq 1 2e1f2dd7f21b /home/user/Autotrade/brain_1/chain/agent_actions.chain.jsonl
OK 2
2026-11-05T13:53 ok      bred brain_1..brain_4 from brain/ with breed_brain.py; all four selftests green  [brain/breed_brain.py brain_1/witness.py brain_2/forge
2026-11-05T14:18 ok      ran breed_brain.py over every child brain; selftests and real acts recorded in brain/ideas/2026-11-05_bred-brains.md  [brain/breed_brai
```

Selftest: 7/7. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_2/`, the forgetting brain

Success, stated before trying: after admitting every top-level seed, live/ weighs less than what was offered and compost.md names each shed note with its read count

What actually happened (`forget.py` on the real subject):

```
offered 885135 bytes; live 11 notes, 115935 bytes; shed 21 (see compost.md)
brain_2 weighs 11 notes, 115935 bytes (budget 30 notes, 120000 bytes)
the parent brain could shed 0 never-read notes older than 14 days, 0 bytes; list in brain_2/diet/2026-11-05.tsv
```

Selftest: 5/5. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_3/`, the doubting brain

Success, stated before trying: its first run against the parent finds at least one WRONG claim no human reported, with file:line

What actually happened (`doubt.py` on the real subject):

```
# Doubts 2026-11-05: 90 WRONG, 163 RIGHT, 99 UNCHECKED over 44 notes

- WRONG EMPTY brain/CONTEXT.md:3 `_me/global-CLAUDE.md` exists but is 0 bytes
- WRONG PATH brain/CONTEXT.md:27 `handoffs/2026-11-02_1236_47a653fe.md` does not exist
- WRONG EMPTY brain/CONTEXT.md:28 `_me/root-CLAUDE.md` exists but is 0 bytes
- WRONG PATH brain/CONTEXT.md:28 `_me/landing.md:3` does not exist
- WRONG PATH brain/CONTEXT.md:28 `../brain_3/doubts/2026-11-05.md` does not exist
- WRONG PATH brain/_me/DECISIONS.md:173 `Autotrade\tv-forward-1h` does not exist
- WRONG PATH brain/_me/DECISIONS.md:173 `config/forward_gemini.toml` does not exist
- WRONG PATH brain/_me/DECISIONS.md:182 `screener/feeds/alphavantage.py` does not exist
- WRONG PATH brain/_me/DECISIONS.md:199 `tv_blend/osm/` does not exist
- WRONG EMPTY brain/_me/autotrade.md:5 `root-CLAUDE.md` exists but is 0 bytes
- WRONG PATH brain/_me/autotrade.md:26 `.claude/skills/mailbox-post/scripts/mailbox_post.py` does not exist
- WRONG PATH brain/_me/land-a-change-SKILL.md:13 `tests/test_tests_json.py` does not exist
- WRONG PATH brain/_me/land-a-change-SKILL.md:146 `.git/hooks/pre-commit` does not exist
- WRONG EMPTY brain/_me/landing.md:3 `global-CLAUDE.md` exists but is 0 bytes
- WRONG EMPTY brain/_me/landing.md:3 `root-CLAUDE.md` exists but is 0 bytes
- WRONG PATH brain/_me/landing.md:12 `tests/test_tests_json.py` does not exist
- WRONG PATH brain/ideas/2026-10-27_slop-protocols-for-the-brain.md:60 `brain/_protocols/` does not exist
- WRONG FUTURE brain/ideas/2026-10-29_token-cuts.md:57 2026-11-14 is after today
- WRONG FUTURE brain/ideas/2026-10-29_token-cuts.md:57 2026-11-15 is after today
- WRONG PATH brain/ideas/2026-10-29_token-cuts.md:120 `"/context"` does not exist
- WRONG FUTURE brain/ideas/2026-10-29_token-cuts.md:162 2026-11-15 is after today
- WRONG PATH brain/ideas/2026-10-30_button-inspirations.md:4 `brain/handoffs/2026-10-30_1624_1a81a199.md` does not exist
- WRONG FUTURE brain/ideas/2026-10-30_button-inspirations.md:35 2026-11-15 is after today
- WRONG PATH brain/ideas/2026-10-31_lean-experiments.md:24 `evidence/b18.txt` does not exist
- WRONG PATH brain/ideas/2026-10-31_lean-experiments.md:39 `evidence/b20_interactive.txt` does not exist
- WRONG PATH brain/ideas/2026-10-31_lean-experiments.md:40 `evidence/b22.txt` does not exist
- WRONG PATH brain/ideas/2026-10-31_lean-experiments.md:54 `evidence/b19_relearn.txt` does not exist
- WRONG PATH brain/ideas/2026-10-31_lean-experiments.md:56 `evidence/b21.txt` does not exist
```

Selftest: 7/7. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_4/`, the reflex

Success, stated before trying: on the top hotspot file: at most 8 lines, under 3 s, one of them a ruling or an erratum an editor would want

What actually happened (`reflex.py` on the real subject):

```
hotspot #1 of 552: 18 commits, 42 errata mentions (brain/hotspots.py)
D88 Alert defaults: at most 50 deliveries per channel per session day and 10 per screen, ranking on, a 15-minute cooldown, regular session only, and NO action w
D82 tv-screener gets an `intraday` optional extra: numpy==2.5.4, the same pin as the `fast` extra. No aiohttp pin is added until an adapter that uses it lands, 
1.0  brain/ideas/2026-11-01_protocol-skills/refill/trading.txt:121  D: Flags single-bar wicks that retrace fully within one or two bars with a volume spike, the
```

Selftest: 5/5  (0.38s). three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_5/`, the parasite

Success, stated before trying: on tv-desk it renders non-zero errata and test counts, answers one question with a quoted erratum, and prints NO HOST for an absent project

What actually happened (`host.py` on the real subject):

```
tv-desk: 6 errata, 52 registered tests, 0 not passing
newest erratum E6 [DOC] 2026-10-15 tv-desk/errata.md:15: commit 999e25d, its progress line and mailbox comment 6196710025 say "18 of 19 planted bugs killed". The real count is 1
tv-desk/errata.md:2 E1 [DOC] the examples and the template priced trades at 0.26% per side, copied from the R1 preregistration that itself marks it unsourced; DESIGN_RUL
NO HOST
```

Selftest: 6/6. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_6/`, the liar

Success, stated before trying: 8 lies planted in a copy of brain/CONTEXT.md with the key sealed in its first line, and a recall between 0 and 1 with misses named by line

What actually happened (`lie.py` on the real subject):

```
planted 8 lies in brain_6/lies/2026-11-05_1418_CONTEXT.md (key sealed: True); doubter found 7: recall 0.88, false alarms 1
  missed line 8 COUNT: 273 -> 303
```

Selftest: 6/6. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_7/`, the bookmaker

Success, stated before trying: at least five dated bets from brain/CONTEXT.md and ideas/*.md, at least one past due, at least one settled WON or LOST by a path check

What actually happened (`bet.py` on the real subject):

```
UNSETTLED due 2026-11-03  brain/CONTEXT.md:19  5 trading days after 2026-10-26 exist (about 2026-11-03); a verdict on LP-003 needs 20 sco
UNSETTLED due 2026-11-03  brain/CONTEXT.md:23  - Next: whatever Max asks. Waiting on time only: LP-003's first score (about 2026-11-03) a
UNSETTLED due 2026-11-03  brain/ideas/2026-10-27_next-five-solo-jobs.md:14  (never) on the High performance plan, and the event log shows no sleep in the last 7 days.
UNSETTLED due 2026-10-30  brain/ideas/2026-10-29_token-cuts.md:34  | ~/.claude/skills.bak-2026-10-29 and skills.bak-2026-10-30-kept | DELETED by Max 2026-10-
UNSETTLED due 2026-10-31  brain/ideas/2026-10-29_token-cuts.md:115  | `Artifact` denied (Max, 2026-10-31: "clean up our artifact"; replaces his 10-30 KEEP) | 
UNSETTLED due 2026-11-05  brain/ideas/2026-10-31_axis-ledger.md:41  The week runs 10-29 09:00 to 11-05 09:00 New York. The last meter reading is 45%, about 2.
WON       due 2026-11-03  brain/ideas/2026-11-01_handoff-backlog.md:70  Hook runs `brain/pulse_brief.py`, which uses `brain/pulse.ps1`. That script lists a handof  [brain/pulse_brief.py]
UNSETTLED due 2026-11-02  brain/ideas/2026-11-01_remaining.md:42  32. [x] Run one real /handoff from a tab, then check the new chat appears in /resume. RESU
UNSETTLED due 2026-11-02  brain/ideas/2026-11-01_remaining.md:68  54. [x] Cloud ask 3: "dozens of situations that need less effort". RESULT: 30 situations, 
UNSETTLED due 2026-11-02  brain/ideas/2026-11-01_remaining.md:82  70. [ ] Decide the 381 SLOP ideas mined by Run 3 (db3cf5f5): listed only, not judged. Buil
UNSETTLED due 2026-11-02  brain/ideas/2026-11-01_token-board.md:84  - Context rent, 11-02, 65db4f3a (brain/savings/2026-11-02_context-rent.md): over 180k is 8
UNSETTLED due 2026-11-02  brain/ideas/2026-11-01_token-board.md:98  - f9cfed9b, CLAUDE.md files against none, real tasks (open-tasks item 15, DONE): 9/9 both.
bets 63: pending 51, due 0, won 1, lost 0, unsettled 11
```

Selftest: 6/6. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_8/`, the quorum

Success, stated before trying: reaches at least five sibling branches, finds at least one claim with two or more witnesses, and lists at least one LONE claim

What actually happened (`quorum.py` on the real subject):

```
# Quorum 2026-11-05: 1 claims with 2+ witnesses, 16 LONE, 0 UNREACHED of 28 branches

Quorum is a filter for repetition, not truth: branches that copied each other still count as agreeing.

## QUORUM

- **2 witnesses** (claude/admiring-sagan-f48tx8, claude/kind-sagan-vkbd3u): - 2026-11-02: what is owed: `ideas/2026-11-01_remaining.md`. Approved EVO plan: `ideas/2026-11-02_evo-plan-approved.md`, cards in plans/PLANactive.md §45-46. Setup draft, not locked: `savings/2026-11-

## LONE (one witness; not memory yet)
```

Selftest: 5/5. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

### `brain_9/`, the hollow

Success, stated before trying: after the four exam questions another session proposed today plus one the brain cannot know, asked.tsv holds five lines and gaps lists exactly the unanswered ones

What actually happened (`why.py` on the real subject):

```
1.0  brain/ideas/2026-10-27_how-ideas-reproduce.md:1  A seed is one file in `ideas/`. `pulse.ps1` calls it RIPE after 14 days without a change. A ripe seed has four
0.79  brain/handoffs/archive/packet_2026-11-01_946c83a1/EVERYTHING.md:85  0219dacf: check_all (owed). /context 31.8k vs first reply 40.6k gap. 227 M vs 244 M gap. usage_meter x0.1 vs list x0.05 (--list-price). Transcript archive. Lever 5 idle s
0.79  brain/handoffs/archive/packet_2026-11-01_946c83a1/EVERYTHING.md:88  Planvibes bg session 1dc5b89b ($307, 84 agents): was stopped or rebooted; brain/Planvibes untracked and uncommitted; check its handoff. Video transcript job b14ab8 and ta
[HAD logged to brain_9/asked.tsv]
1.0  brain/ideas/2026-10-27_how-ideas-reproduce.md:4  | bud | the idea proved itself, so it grows into something Autotrade uses | a skill in ~/.claude/skills (mirrored to .claude/skills), a plan card, or a rule proposal for 
 1.0  brain/ideas/2026-10-27_how-ideas-reproduce.md:7  | bud | the idea proved itself, so it grows into something Autotrade uses | a skill in ~/.claude/skills (mirrored to .claude/skills), a plan card, or a rule proposal for 
 0.6  brain/ideas/2026-11-01_protocol-skills/shortlists/memory.txt:49  cross-cutting-check: Apply the geologist's law of cross-cutting relationships to an ordered record (DECISIONS.md, errata, numbered plans) - a row may only cite ids define
[HAD logged to brain_9/asked.tsv]
1.0  brain/ideas/2026-10-27_consolidating-memory.md:31  3. **One Merkle root for the whole memory.** The pulse prints a single fingerprint: if it is the same as yesterday's,
 1.0  brain/ideas/2026-10-27_slop-protocols-for-the-brain.md:13  | 3 | Seals with reopen conditions | a closed question stays closed until a named thing happens [DO_NOT_REOPEN_LIST.md, LIVING_FRONTIER_AND_REENTRY_CONDITIONS.md] | `_sle
 0.9  brain/ideas/2026-10-27_consolidating-memory.md:106  Merkle root. It writes a REVIEW list and moves nothing: Max says yes per item. That earns trust before any automation.
[HAD logged to brain_9/asked.tsv]
1.0  brain/_lineage.md:7  - 2026-10-27: `sleep.ps1` (with `sleep.py` and `_sleep/`) budded from `ideas/2026-10-27_consolidating-memory.md` (its sleep steps 1 to 3, and ways 1, 3 and 8: one home, o
 1.0  brain/_lineage.md:10  - 2026-10-27: LP-004 (`living_prompts/LP-004_the-living-brain.md`) is a cross of Max's 7 prompts from 06:30 to 07:21. It gave birth to `pulse.ps1`, this file and `ideas/2
0.72  brain/ideas/2026-10-27_consolidating-memory.md:43  10. **Progressive summarization.** Each layer is shorter and bolder than the one below it: transcript, then session
[HAD logged to brain_9/asked.tsv]
0.62  brain/library/memory-vein/reports/cross_pollination.md:100  17. [F] Second witness: recompute another AI's or instance's claims on your own instrument (RECERT, GOV).
[HAD logged to brain_9/asked.tsv]
(no open gaps)
0 open gaps of 5 asks
```

Selftest: 5/5. three_or_more_genes_changed=yes organ_the_parent_lacks=yes selftest_passes=yes did_one_real_thing=yes

## What the children cannot do yet

- brain_1 records only what an agent chooses to witness. Nothing forces the call; a hook could, and that would be a rule for Max.
- brain_2 shrinks only itself. Its `diet/` names what the parent could shed; moving any of it is the parent's act.
- brain_3 checks paths, emptiness, counts and dates. It cannot tell a wrong sentence from a right one.
- brain_4 reads errata only where a project's `errata.md` is in this checkout; the submodules' are not.
- brain_5 to brain_9 (the second litter): the parasite knows only projects whose host files are in the checkout; the liar lies
  only in counts, dates and paths; the bookmaker settles only bets that name a path; the quorum cannot tell copying from
  agreement; the hollow depends on ask.py admitting a gap, which it does not yet.

## What the first run found (2026-11-05, read by the session, not by this script)

- brain_3 found 72 WRONG claims in 44 notes with no human asked, 5 of them EMPTY: `_me/global-CLAUDE.md` and `_me/root-CLAUDE.md`
  are 0 bytes in the repo. Correction after a sibling session checked: they were emptied on purpose on 2026-11-03 and the copies live in
  `_me/archive/startup_2026-11-03/`; the fault is in the notes that still call them backups (CONTEXT.md:3, landing.md:3). `brain/CONTEXT.md:27`
  names a handoff file that does not exist. 112 claims are UNCHECKED: bare file names, paths inside submodules absent from this
  checkout, and paths on Max's PC.
- brain_2 shed 21 of 32 seeds to stay under 120,000 bytes; the 11 that remain are the most-read, then the newest. Its diet of the parent
  found 0 never-read old notes, because `note_reads.json` records folder-glob reads (`ideas/*.md`: 2) that count for every file in the
  folder. That is a finding about the read log, not about the notes: it cannot tell which seed a session actually opened.
- brain_1 witnessed the breeding itself as seq 0 of its chain, with the hash recipe proved identical to `shared/bus.chain.jsonl`. The
  parent's `shared/agent_actions.chain.jsonl` still has 0 lines; the two numbers side by side are the whole case for the child.
- brain_4 answered about the top hotspot in 0.4 s warm (about 4 s the first time on a machine, while the parent's ask index is built):
  rank, two rulings, one passage. No erratum, because `tv-screener/errata.md` lives in a submodule not in this checkout.
- brain_6 planted 8 lies in a copy of CONTEXT.md and the doubter found 7: recall 0.88, one false alarm. The miss was a count written as
  "273 memory files", a form doubt.py's COUNT rule does not read. That is the first measured recall of any detector in this repo.
- brain_9 asked the parent four exam questions and one it could not know (quorum witness thresholds); ask.py answered all five, the last
  with a 0.62 passage about "second witness". The parent never said NOT IN THE BRAIN: its cover threshold lets a weak match pass, so the
  hollow's first finding is that the brain cannot admit a gap. 0 open gaps of 5 asks is a fault of the parent, not a success.
- brain_8 reached 28 sibling branches and found exactly one claim with two witnesses: a stale CONTEXT line ("cards in plans/PLAN.md",
  renamed to PLANactive.md on 2026-11-04) that two branches both carry from before the rename. Eleven sessions' new lines agreed on
  nothing. Agreement measured repetition of an old line, which is what the charter warned quorum would do.
- brain_7 extracted 63 dated bets; 51 pending, 11 past due and UNSETTLED, 1 WON by a path check. The charter's own test fires on the first
  run: unsettled outgrows won plus lost eleven to one, so the parent's promises are mostly written in forms no machine can settle.
  Extraction is noisy (any future-pointing word plus a later date counts), so the 63 is an upper bound.
- brain_5 rendered tv-desk from its hosts alone: 6 errata, 52 registered tests, 0 not passing; tv-screener is NO HOST here because the
  submodule is empty in cloud clones. It wrote nothing.

Lines for `brain/_lineage.md` were appended by the session that ran this, not by this script.
