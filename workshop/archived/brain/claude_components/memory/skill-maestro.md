---
name: skill-maestro
description: "SKILL Maestro (2026-10-18): Max's conductor skill for picking and really using skills; where it lives, its rule, its measured numbers, what Max wants it to grow into"
metadata:
  node_type: memory
  type: project
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-18T21:33:05.301Z
---

Max asked (2026-10-18) for "SKILL Maestro": a skill that considers, weighs, understands, selects and USES the best
skills for a task, never cutting corners (an easier skill wins only when actually more called for), tracking new
skills, built with /skill-creator and /skill-compose. Built: `~/.claude/skills/skill-maestro` (SKILL.md, maestro.py,
evals/), mirrored into `C:\Autotrade\.claude\skills\skill-maestro` (landed 398fb2a). Workspace with iteration-1 evals:
`~/.claude/skills/skill-maestro-workspace`.

Facts (v3, 2026-10-18): reads the task as written + full SKILL.md text (BM25) + the Pairs-with network (personalized
PageRank), fused; opening book + antibodies from ratings; phased AGENDA (UNDERSTAND/BUILD/VERIFY/LAND); CONTEXT from
plans/PLAN.md §0. Frozen TEST half (29): finder 5/7/21 vs Maestro 4/7/23 (@1/@3/pool@40) - wider net, first pick no
better; Max accepted two finders with different strengths. Tool = net, Claude = judge. Options may
stand anywhere; `--project` or running inside a project adds its `.claude/skills`. State lives in
`~/.claude/skill-maestro-state` (ledger, registry, favourites, caches), never inside a skill folder.

v4 (2026-10-18, later the same day): rules from Max's own corpora (SLOPOG, SLOPprotocols): excitement tax
(fascination never evidence; at most one bonus-owed pick, marked), ratings need a READ receipt (RATE_REFUSED),
AUDIT DEBT line, S1/S2/S3 grades, ranking labelled ORGANIZED, settings as a dial panel `maestro_dials.md`
(EXPECTED_DIALS 18, LOCKED spine, HALT on mismatch, panel hash in each run). Tested and NOT adopted: doc2query
intents as a ranking signal (DEV top1 19 -> 14; now shown as one example query per pool line instead), lexicon,
feedback, the plain reading. No magician's force (221 distinct first picks on 300 nonsense tasks). Triggering from
the description alone was 0/10 with 669 skills installed, so this memory, `/skill-maestro` and skill-finder pins
are what make it run. Max's best help: tick `C:\Autotrade\LABEL_ME_skill_maestro_2026-10-18.md` (60 real prompts)
-> an independent test set. Never run skills-land blindly (it would delete project-only skills; it now refuses).

v5 (landed 7026c47): PURPOSE line (the task vs the first phase work can move; phases waiting on Max apart),
`reflect` (useful, traps, wallflowers, duets), learned duets as network edges, `encore [RUN]` (next move of a run
until CLOSED, one taxed curiosity pick from the wallflowers). Selftest 19/19. Use encore to keep a session moving.

v6 (2026-10-18): MENUS A FIT / B CURIOSITY / C CREATIVE / D RESEARCH / E LOVED on every sheet (distinct skills);
Max's 14 metrics (INNER fascination..abilities, TOPIC generation, research, task, relevant_research, understanding)
via `rate RUN <skill|menu:X> --by max|claude k=v`; `metrics` board with SELF_INFLATION calibration. Only Max's topic
ratings are evidence; Claude's are S3 self-reports and need a READ. Offer Max the menus and rate your own picks.
Experiment bench: `skill-maestro-workspace/experiments/run_experiments.py` (E01-E25, PREREG.md hashed first; run it
after any maestro.py change). It found and fixed: neighbour-only margin rule (E09), unlinked NEW skills buried by the
network reading (E07), metrics teaching nothing (E13). Still failing as found: off-topic sentence moves rank 1 (E06),
ratings bleed into unrelated tasks (E13); menus B-D do not beat random on labels (E25 post-hoc). Max does NOT want
auto-triggering (2026-10-18).
v7 FIT GATE (2026-10-18, after Max's anger at two misfit picks): before trusting any pick, name the subject,
write a one-line use plan per pick, `maestro.py try RUN SKILL -- <cmd on the subject>`, then `fit RUN SKILL
works|misfit "why"`. Good ratings refused without FIT works; encore not CLOSED without FIT verdicts; Claude's
misfit = antibody. A keyword "input kind" flag failed bench E26 and is withheld (KIND_FLAG_SHOWN False).
v8 (2026-10-18 evening): start from `references/PROTOCOL.md` (the Conductor's Protocol: subject, questions, cards,
taste, commit 4-6 with a use plan, verdict, learn; pause points). 687 skill cards in `cards/cards.jsonl` (shown on
the sheet; they do NOT rank: E29 lost to words). TASTE is UNCALIBRATED (E28 FAIL). Pass `--questions` to score so
the record reads per question; novelty is out of the ranking (E32 PASS: drift 13/36 -> 5/36). `close RUN "why"` for
runs never used. Max kept both skills: skill-finder is the fast engine, Maestro the front door. Companion skill:
open-steps-sweep (sweep the transcript yourself before "what's left" / "done").
Crafting passes (same evening): `plan RUN SKILL --on SUBJECT "..."` + `baton RUN` (the protocol as state: record a
use-plan line per pick, then check the baton before reporting); STABLE marker on the sheet (E34: stable picks right
32% vs 9%). Twelve uses of Maestro on the plan: plans/MAESTRO_ON_THE_PLAN_2026-10-18.md.
FORWARD LOG (v9a, Max asked for it): whenever Max rates a run in chat, record it immediately with
`maestro.py rate last menu:X --by max topic=<n> "<his words>"` (his 6/10 -> topic 3, 3/10 -> 1.5); `maestro.py forward`
is the honest scoreboard (Maestro vs skill-finder on his ratings, picks frozen at decision time).
Max's ratings come IN CHAT (2026-10-18, "yes option 1"): he declined the LABEL_ME tick file ("Why would or should I
tick some dumb note pad document"); never push it again. Show him the menus after real work; when he says "B was
best" / "research one 4/5", record it yourself: `maestro.py rate RUN menu:B --by max topic=4 "<his words>"`.
Settings Max asked for (applied 2026-10-18, ~/.claude/settings.json; backup settings.before-maestro-2026-10-18.json):
skillListingBudgetFraction 0.03, permissions allow Skill(skill-maestro), skillOverrides name-only for 548 of 687
skills (kept 139: Skill-tool usage, Maestro ledger, finder pins, probe labels, named in CLAUDE/memory/plan).
Regenerate after new skills or use: `python skill-maestro-workspace/make_name_only.py --apply` (never overrides a
hand-made entry; new skills default to listed).

**Why:** Max kept writing "use your /skills"; he wants the selection checkable and improving, and said "I bet we can
create a feedback loop ... masterful context control"; he wants it to become "the perfect motivation engine".

**How to apply:** when Max says "use /skills", "consider our skills", "which skills": run
`python ~/.claude/skills/skill-maestro/maestro.py score "<his words>" --pool --graph`, judge the pool, record reads
with `read`, rate afterwards with `rate`. Re-run with a plain restatement when his wording is unusual (both test
runs needed it). Next growth he asked for (plan file step 4): motivation engine, context budget, re-fit of weights
from ratings guarded by the held-out probes, score sheet as the session agenda. Related: [[max-working-style]],
[[session-skills-2026-10-13]].
