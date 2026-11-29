---
name: code-types-and-maestro-v10
description: 2026-10-19 - CODE types family (16 purpose-based coding types over one genome) built; skill-maestro v10 concept reading + SPARK; E35 pre-registered test FAILED; where the evidence lives
metadata:
  node_type: memory
  type: project
  originSessionId: 8d9e746c-4cdd-4dba-9da0-7966ee8e63d5
  modified: 2026-10-20T03:29:47.046Z
---

On 2026-10-19 Max asked for "CODE types": coding partitioned into 12+ named kinds, each with a full profile. He had
skill-maestro used on the three design decisions, then had Maestro upgraded first ("relying far to much on key words
and not enough on conceptual understanding"), then the family built.

- **Family:** `~/.claude/skills/code-types/`.
  - `types.json` is the single source of truth: the genome plus 16 types.
  - `code_types.py` handles detect, profile, check, learn and eval.
  - `build_family.py` renders the 16 type skills (keelwright, quind, rootmend, whetstone, trapsetter, intact,
    assayer, wardsmith, splicer, pruner, spatch, marvey, ferryman, crace, nightwatch, loomwright). Edit types.json,
    then run `build_family.py --write`, never the rendered pages.
- **Evidence:**
  - chimera: every pair of types clashes on >= 2 invariants.
  - 60 real prompts: 38 of the 42 coding prompts fit a type.
  - Two blind readers: kappa 0.69 on type, 58/60 on coding vs not-coding.
  - Cue-word auto-detect: only 19/42, so Claude reads requests by meaning and the script is a hint.
- **Hooks LIVE (Max's OK, 10-19):** type_guard.py runs as a UserPromptSubmit and a PreToolUse Edit-family hook in
  ~/.claude/settings.json. Sticky Marvey, Trapsetter or Spatch blocks out-of-scope edits; `#off` clears.
  11 of 16 done-checks are still advisory.
- **Maestro v10c:** `maestro.py ponder RUN` is the second think step (blunder check, failure-angle quorum, missing
  piece, taste, evidence). `fit works --quote` must quote real TRY output. PONDER DEBT shows on sheets.
- **v10d-e (10-19):**
  - Two ballots (words / meaning), and think-first is mandatory (no picks without --concepts).
  - Proven scouts from ponder, `used`, `lexical` (word-readers demoted), `breed` (proposals through foundry
    gates), and CODE-type aware ballots.
  - Roadmap: `skill-maestro-workspace/ROADMAP_2026-10-19.md`. Item 3 (a fresh test) waits on Max's LABEL_ME ticks;
    item 8 was skipped by Max.
  - Skill idea queue: `skill-foundry/IDEAS.md` (token-usage-guide, Max 10-19).
- **Bench after v10c:** 24 PASS. The FAILs E06, E13, E26 were already known, plus E25 (the documented
  wrong-statistical-test case).
- **Maestro v10:**
  - `cards/mechanisms.jsonl`: a domain-free mechanism line for all 687 skills.
  - `cards/vocab.json`: 71 operation tags.
  - `--concepts`, COVER, WONDER, NEEDED, plus the SPARK panel of creative operators on every sheet. Dials M19-M25.
- **E35 result:** pre-registered, FAILED P1/P2 (0/6 useful skills in a top 6). Study file:
  `skill-maestro-workspace/STUDY_codetypes_miss_2026-10-19.md`. Only Max's ratings of future sheets can show
  whether SPARK helps.

**Why:** Max's standard is conceptual, creative skill choice; this case is his named study example.
**How to apply:**
- Score with `--concepts` (THINK FIRST), use one SPARK operator, and rate sheets.
- Don't re-tune on the E35 tasks; a new test needs new tasks.

Related: [[finders-discipline]], [[no-repeat-skills]], [[skills-are-global]].
