# What the slop protocols could give the brain (experimental, 2026-10-27)

Asked by Max: "consider more overall process attributes and /skills and all the slop protocols we should be adding
to brain". Nothing here is adopted. The originals stay where they are, unedited
(`C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress`). If one is brought in, a copy goes into the brain with
its source file name and sha12 on its first line, and `_lineage.md` gets a line.

## Twelve attributes that recur across the protocols
Each one is named in at least one protocol file (shown in brackets). The last column says what the brain has today.

| # | Attribute | In plain words | Brain today |
|---|---|---|---|
| 1 | Memory is files | "MEMORY IS FILES, NEVER RECOLLECTION" [THE_LIVING_PROTOCOL_v1.md, rule 4] | sleep.py reads files only; CLAUDE.md says open the files first |
| 2 | Rent | every rule earns its place by being used, or is merged ("merge or earn") [PROTOCOL_RENT_LEDGER.md] | sleep `--replay` counts what sessions read; UNASSESSED until it runs |
| 3 | Seals with reopen conditions | a closed question stays closed until a named thing happens [DO_NOT_REOPEN_LIST.md, LIVING_FRONTIER_AND_REENTRY_CONDITIONS.md] | `_sleep/settled.tsv` (id, date, no, reopen when, note) |
| 4 | Append-only history | logs grow at the end and are never rewritten [BRANCH_LEDGER.md] | `_lineage.md`, `_decisions.md`, `_sleep/roots.tsv` |
| 5 | Stamped hashes | a census line carries each file's sha12 [THE_LIVING_PROTOCOL_v1.census.md] | sleep stamps one Merkle root over everything it read |
| 6 | Census | count what exists before judging it [THE_LIVING_PROTOCOL_v1.census.md] | sleep's READ line and manifest.tsv |
| 7 | Tiered boot | load a small core cold; read the rest on demand [PROTOCOL_LAYERS.md, KERNEL_PROTOCOL_v0_1.txt] | sources.txt: L1 loads, L2 when needed, L3 searched only |
| 8 | Antibodies, ratchet, closure gate | a found mistake becomes a check that never loosens; a turn ends only when its list is closed [SELF_CORRECTION_SUITE2.py, turn_closure.py] | none in the brain (skills `immune-memory`, `ratchet`, `finish-everything` exist) |
| 9 | Re-verification | key results are re-checked on a schedule, not only when doubted [AI_OPERATING_PROTOCOLS_26.txt, order 54]; other models' output is re-gated before it counts [order 87] | sleep marks files unchanged 30+ days as STILL (30 is proposed); nothing re-checks them |
| 10 | Object:meta floor | alarm after 3 META turns in a row, or when object:meta falls below 1:4 [GOAL_DRIFT_DETECTOR.md, HARNESS_COMPENDIUM.md] | none |
| 11 | Provenance | each result names how it was born [CROSS_POLLINATION_SETTINGS.md G07, "order 89"] | partial: every REVIEW line names file:line |
| 12 | Size budgets | at most three law files; gains flatten by about 6 KB [LOADOUT_CARD_v0_1.txt; KERNEL_PROTOCOL_v0.1.txt: under 10 KB] | sleep prints L1 size each night (30967 bytes on 2026-10-27) |

## What sleep.ps1 already carries
- Census, stamped hashes and append-only history (1, 4, 5, 6): every run adds one row to roots.tsv. A root that
  changes when nothing should have is the first sign of drift.
- Rent (2): `-Replay` counts which memory files sessions actually read. A file nobody reads for a long time is a
  DORMANT candidate (the days are proposed, not set).
- CONCEPT DIFF [AI_OPERATING_PROTOCOLS_3(#).txt]: "recurs in the archive" lists ideas said twice in old memory and
  nowhere live, which is the same check: a concept used often with no home.
- Seals (3): settled.tsv. An item Max says no to is not asked again until its reopen condition is met.
- Size budget (12): the L1 byte count is printed and kept, so a trend shows over time.

## Candidates not built (each would be its own seed)
1. **Fire drill** [AI_OPERATING_PROTOCOLS_26.txt, order 53]: now and then, a fresh session does one real task from the
   files alone and logs every gap. The protocol's own record says it was "still never actually run"
   [THE_MATHEMATICS_ONE_FILE71.md]. The brain could hold the drill card and its gap log.
2. **Goal-drift anchor** (10): the brain keeps Max's latest ask verbatim at the top of CONTEXT.md, and pulse counts
   how many recent brain commits changed only the brain itself (META) versus Autotrade work (OBJECT).
3. **The recurrence question** [RECURRENCE_ENGINE_FULL_DOCUMENTATION.md]: "What is the current protective success
   making impossible or invisible?" Sleep could end each REVIEW with that one question, unanswered, for Max.
4. **Closure gate** (8): sleep could refuse to stamp a new root while last night's REVIEW has unanswered items older
   than N days. It would be a suggestion, never a block (Max: proof gates are suggested, never required).
5. **Re-check schedule** (9): STILL files rotate through a Leitner box: checked again after 1, 2, 4, 8 sleeps.
6. **Provenance on births** (11): each `_lineage.md` line names its method: bud, cross, clone or compost.
7. **The import loop** [THE_IMPORT_LOOP.md]: before inventing a brain mechanism, import the classical one that owns
   the territory (as sleep imported minhash and Merkle trees) and say what it predicts before building.

## Skills that fit these
- Already used by sleep.py: `minhash` (near-duplicates), `merkle-tree` (the root), `memory-prune` (archive health).
- Could carry the candidates: `union-find` (group copies), `stigmergy` (leave marks that steer later work),
  `apoptosis` (a part retires itself), `homeostasis` (hold a size near a set point), `immune-memory` (antibodies),
  `leitner-recheck` (re-check schedule), `sediment` (layers by age), `write-ahead-log` (log before acting),
  `transcript-miner` (feeds rent), `retire-a-rule` and `rule-edit-gate` (any rule change goes through Max).

## Open questions for Max
- Which of the seven candidates, if any, should bud first?
- Should copies of the source protocols live in the brain (for example `brain/_protocols/`), or only be cited?
