---
name: cold-reader-round
description: The acceptance test for "another instance can execute this plan" - run a round of fresh cold readers over a plan (cards, sections), each given ONLY a brief naming what it may read (the plan, its appendix, the code; everything else forbidden) and a fixed report schema (BLOCKER / AMBIGUITY / NEEDS_MAX / VERDICT rows), then merge their reports into one deduped list (same kind, same card, word overlap; the usual markdown reports with '## 1. BLOCKERS', '**B1. ...**', 'B1.' and numbered items are parsed too), keep a round ledger with blocker counts per round and the trend, and stop only at zero blockers. Use this whenever Max asks whether a plan is followable by another instance, "could a fresh Claude execute this", before declaring a plan or a set of cards executable, after a rewrite of cards, and whenever you are about to hand-write a reader brief or hand-count reader findings. Run card-truth-check first (brief --truth does it) so readers spend their effort on meaning, not stale lines. Companion to card-truth-check, cold-replication (numbers, not plans) and handoff-pack (writes packs, does not test them).
---

# cold-reader-round

From the 2026-10-17..19 plan sessions (skill-mine report, candidate #6). Eight cold-reader rounds were run by hand:
5, 3, 1 and 2 blockers in rounds 1-4, then round 5B "9 of 11 cards not executable" and 5C "4". Each round needed a
hand-written brief (scratch round6_brief.md, round8_brief.md, rewrite8\WRITER_BRIEF.md) and a hand count of the
reports. Max (L13480): "What is preventing you from completing this plan so it is clear, actionable and makes absolute
sense and is followable by you or another instance of you? ... WHICH IS IT?" This skill makes the round repeatable:
the same brief every time, a count nobody does by hand, and a trend that says when to stop.

## Procedure

1. Mechanical pass first: `python ../card-truth-check/cardcheck.py <cards>`; fix what it finds.
2. Briefs: `python cold_reader.py brief --cards GT41,GT54 --section 14 --readers 3 --truth --out <scratch>/round9`.
   Cards are spread over readers by size; each brief carries card-truth-check's verdicts for its cards.
3. Launch one FRESH agent per brief, in parallel, with exactly: "Read the brief at <path> and follow it exactly."
   Give no other context (that is the point). Save each final report to `<scratch>/round9/out_<n>.md`.
4. Merge: `python cold_reader.py merge <scratch>/round9/out_*.md --ledger <scratch>/rounds.jsonl --round 9`.
   Exit 1 while any BLOCKER remains. Fix the plan for every BLOCKER (the reader's smallest fix is a draft, not an
   order), decide which AMBIGUITIES to settle, and pass NEEDS_MAX items to Max (decision-menu).
5. Next round with fresh agents (never reuse a reader: it has learned the plan). `trend` says DONE at zero blockers.

## The tool

```
python cold_reader.py brief --cards GT41,GT54,GT75 [--section 14] --readers 2 --out DIR [--truth]
                            [--plan C:/Autotrade/plans/PLAN.md] [--root C:/Autotrade] [--allow EXTRA_PATH]
python cold_reader.py merge out_1.md out_2.md [--ledger rounds.jsonl] [--round NAME] [--json]
python cold_reader.py trend --ledger rounds.jsonl
python cold_reader.py --selftest                     # 10 checks
```

Pure stdlib. `brief` reads the plan and writes only into `--out`; `merge` reads reports and appends one line to the
ledger. The brief's blocker kinds are round 8's seven (unclear outcome, existing test must change, red not red,
plant not caught, contract conflict or later-card dependency, open decision not assigned to Max, command not
runnable as written).

## Receipt (real data, 2026-10-19, read-only)

The 13 cold-reader reports of session beadd1d3 were pulled from its subagent transcripts (SubagentHandback
messages) into scratch, and two clusters merged as rounds:

```
ROUND round-A: readers 4, findings 40 raw -> 40 merged; BLOCKERS 5 (GT118, GT122, GT41, §25.7), AMBIGUITIES 30, NEEDS_MAX 5
ROUND round-B: readers 5, findings 59 raw -> 58 merged; BLOCKERS 10 (GT120, GT161, GT175, GT177, GT179, GT46, GT54, GT75, §14), AMBIGUITIES 48, NEEDS_MAX 0
round-B: readers 5, blockers 10 up, ambiguities 48, needs_max 0; ...
NOT DONE: 10 blockers in the last round
```

The blocker counts were checked by hand against the reports' B-markers (round A 2+1+2+0, round B 3+2+2+1+2).
Brief run: `brief --cards GT180,GT181,GT182,GT128 --section 14 --readers 2 --truth` gave reader_1 (GT181, §14) and
reader_2 (GT180, GT182, GT128) with the pre-check line `GT128: STALE ... CITE_DRIFT harness/panel.py:309 quoted
'rotation_p' now at [325, 541, 551, 629]`.

## Uses and limits

- The rounds above were different scopes, so "up" there compares unlike rounds; a real trend needs the same scope
  (or the whole plan) each round. The ledger records the blocked cards so a reader can see that.
- Dedupe is conservative (word overlap >= 0.3 within the same kind and card): two readers wording one problem very
  differently stay two rows; read the merged list before counting it as fixed work.
- A finding with no card id in its title takes the first id in its text, else `?`.
- The tool does not launch agents (that is the Agent tool's job) and cannot tell a wrong blocker from a right one:
  each blocker is a claim to verify against the code before the plan changes (doubt-mind, peer-verify).
