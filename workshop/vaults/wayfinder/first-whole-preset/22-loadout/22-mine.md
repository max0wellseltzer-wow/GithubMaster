# 22-mine: the deep mine (session 3 of 4, 2026-11-25)

**Goal anchor:** find, in Max's corpus, mechanisms that measurably cut tokens in long projects, and ship the top 3 as proven GithubMaster pieces. (Max's goal: long projects cut by more than 50%.)

**Scope read:** brain at 5d134a0. Files: protocols/harnesses has 1,589 (not covered by mine-1..3: roles/ 676 and roles-science/ 503, mostly), saved_prompts has 24, skill-library has 4,442 files (2,552 skills). Order: scan by script, then read the top-ranked files. Rows: `mine-4.tsv` (38 mechanisms, one per row, with source and bin).

## Five-bin tally (counted from mine-4.tsv by script)

| bin | n |
|---|---|
| SAVES-NEW | 3 |
| SAVES-KNOWN | 18 |
| COSTS | 3 |
| UNMEASURABLE-AS-STATED | 6 |
| OPEN-WITH-DECIDER | 8 |
| **total** | **38** |

**Finding:** most of the uncovered corpus is role prompts. Their token words ("context", "compress", "budget") are about the role's own subject, not about cutting an LLM's tokens. roles-science yielded 0 mechanisms. The real yield is in skill-library, and 18 of its mechanisms are already GithubMaster pieces. Dedupe was done against mine-1..3 and `loadout/kits` (see the PIECES map).

## The 3 built (each has `--selftest`, each was run on real data)

1. **reads.outline, fat-line gate** (now `loadout/kits/shrink/trim/trim.shell/read_outline.py`; the hook was retired 2026-12-24). A whole read of a file with at most 400 lines and more than 16,000 bytes (`GHM_OUTLINE_BYTES`) now gets an outline, or a byte map in blocks of at least 2 KB. Before this, only the line count was checked, so these files went through whole.
   Real data: 1,101 files in GithubMaster and brain fall in this gap. Read whole, they are 23,116,642 bytes; their maps are 1,032,264 bytes (4.5%). In GithubMaster alone: 32 files, 690,303 → 33,435.
   Selftest: `READ OUTLINE OK`.
   Caveat: the saving is real only if the next read takes less than the whole file. reads.outline already has this same unproven link.
2. **skills.shelf** (`loadout/kits/limit/skills/skills.shelf/install.py`, new). It finds skills that are listed and never used in the repo's own transcripts. Each one gets `skillOverrides: "user-invocable-only"`, so it leaves the listing but is still a /name away. No GithubMaster piece set this before (levers.tsv missed the setting).
   Real data (claude -p haiku, one run an arm):
   - `--settings`: 39,298 → 38,168 (-1,130, 2.9%).
   - Project `.claude/settings.json`: 39,300 → 38,151 (-1,149).
   - Plugin skills left the listing too, which public reports say should not happen.
   Selftest: `SKILLS SHELF OK`. On GithubMaster, `--plan` would shelve 42 and keep none.
3. **doctorGHM `twice`** (`loadout/doctorGHM.py`). It reports a hook registered in both `.claude/settings.json` and `settings.local.json` (or `~/.claude/settings.json`) whose commands run the same script by another path. A hook whose command is identical in both files is not reported, because it runs once.
   Test (2026-11-25, `claude -p` haiku, a fresh git folder, a SessionStart and a UserPromptSubmit hook each appending to count.txt):
   - Commands identical in both files: each hook ran **once**. The parent session (012R3Cnd) got the same result.
   - Same script content, but `a/h.py` in one file and `b/h.py` in the other: each hook ran **twice**.
   Real data: 7 of the 13 hooks in GithubMaster's settings.local.json are identical to settings.json and run once (the first version of this piece counted them; corrected). **6 run twice**: cache_keep, rtk_guard (PreToolUse and SessionStart), fractal, graph_fresh, readyGHM. They are the `.claude/hooks/` copy, or a whole path, next to the kit path. rtk and fractal are among the 6, so the ~830 chars at a start and ~4,130 at a resume still hold. This session's own start showed "RTK is on" twice.
   Selftest: `DOCTOR OK (14 cases)`, including "an identical command runs once, so is not twice".

## Top 10, each with its decider

| # | mechanism | state | decider (the cheapest test that settles it) |
|---|---|---|---|
| 1 | duplicate hooks (`twice`), 6 by-path pairs | built | find what writes the `.claude/hooks/` copies and whole paths into settings.local.json; make it write the kit path (then dedupe is free), and count the start text again |
| 2 | skills.shelf | built | one cloud session start with the project's skillOverrides set. Does the platform's listing shrink? Kill test: a Skill call that fails on a shelved name. |
| 3 | fat-line byte map | built | 20 transcripts: for each map given, did the next read take less than the whole file? |
| 4 | handback-rescue (recover a lost subagent report from its transcript) | open | count lost hand-backs in 20 transcripts × ~50k a rerun. No subagent transcript exists in this container. |
| 5 | fork vs fresh helper at a big context | open | price one fork at 150k (cache read 0.1×) against one fresh helper + brief (~50k write) at the real cache tier |
| 6 | subagents get the parent's open denials | open | count a denial repeated across sibling subagents in 20 transcripts |
| 7 | dead-line-sweep (cut standing lines that change no score) | open | one ablation pass over the lean-long preset lines, 5 v 5 |
| 8 | handoff-line-action-count | open | score 5 perm handoffs against the next session's commits |
| 9 | handoff-sessions-per-hash (read only the last handoff of a session) | open | partly answered here: 4 sessions wrote more than one perm handoff (one wrote 3). Open: the bytes the older ones add to a start. |
| 10 | open-threads-by-content-id | open | duplicate open rows across the perm handoffs |

Not in the top 10: semantic-fingerprint (likely small after trim.quiet).

COSTS, each by its own record:
- prove-the-read: turns spent before any work.
- /btw fork near 215k: 219,478 subagent tokens.
- playoff: doubled the tokens to break a tie.

## Single point of failure: the meter

Every number above is input tokens or bytes from one run an arm. That is about 2 digits of precision, not a bill. Here is the same thing under three weightings:
- **List-price weights:** skills.shelf and `twice` are per-request cuts, but they sit in the cached prefix, so they cost 0.1× after the first request. 1,149 tokens × 0.1 per turn is about 115 token-equivalents a turn. That is small next to the >50% goal. The fat-line map is a one-time cut per read, at full price.
- **Cache tier 5m vs 1h:** under 1h writes (2×), a smaller prefix also lowers every re-write after an idle break. The ranking does not change.
- **Read weight 0.1 vs 0.05:** halves the per-turn value of #1 and #2. The ranking does not change; #3 stays first by size.
- **Helpers counted:** if subagents carry the same listing and hooks, #1 and #2 multiply by the helper count. This was not measured.

**Missing pieces:** a subagent transcript (for #4 and #6), and a cloud-start measure of skillOverrides (#2).
**Next decider:** #1 and #2 are done (see "Applied"). Next: does a cloud session started from claude.ai honour settings.local.json skillOverrides the way the headless start did? Read the next session's `skill_listing`.

## Applied to GithubMaster's own clone (2026-11-25, after Max said "apply all upgrades")

GithubMaster's own settings.json is protected, so both cuts went into `.claude/settings.local.json`, which git never sees. Each arm below is one headless `claude -p` haiku start in GithubMaster, counting all input tokens (plain + cache read + cache write):

| arm | input tokens | skills the model says it sees |
|---|---|---|
| original | 24,759 | 42 |
| duplicate hooks removed (13 local hooks that settings.json already runs) | 23,977 (−782, 3.2%) | 42 |
| + skills.shelf `--local` (42 shelved; none used in 3 sessions) | **16,551 (−8,208, 33%)** | 0 |

Kill test: `/anthropic-skills:sutra` still started, and the model answered in sutra mode. A shelved skill stays a /name away.
The shelf cut here is 7× the headless test's 1,149. GithubMaster's start carries the full skill text the listing budget allows (`skillListingBudgetFraction`), not only names.
Root cause fixed: `presetGHM.apply_local` no longer wires into settings.local.json a script that the repo's committed settings.json already runs (matched by script name). New selftest case; it fails on the old code.
reads.outline is not in the lean-long preset, so its fat-line gate is live wherever the piece is installed, not here. Installing it here would change the benched preset; that is Max's decision.

### The session folder too (2026-11-27)

A cloud session that holds several repos starts in their parent folder (`/home/user` here). It loads that folder's `.claude/settings.local.json`, not GithubMaster's, so the first apply never reached this cloud session: it still listed 42 skills on resume. `skills.shelf --local /home/user` then shelved the same 42. One headless start from `/home/user`: **22,316 → 14,885 (−7,431, 33%)**. doctorGHM finds no `twice` there (that folder has no settings.json). Rule: apply a cut to the folder the session starts in.

## Gate 2 (searched on the standard name)

- skillOverrides is missing from the documented settings: https://claudeissues.com/issue/56494-docs-settings-reference-missing-skilloverrides-setting-and-its-off-user-invocabl
- plugin skills are reported to ignore it: https://claudeissues.com/issue/76156-skilloverrides-silently-ignored-for-plugin-provided-skills-runtime-hard-codes-so (not what happened in this version)
- an older report says it had no effect: https://claudeissues.com/issue/50631-bug-skilloverrides-in-user-project-settings-has-no-effect-g7h-is-a-stub-returnin
- only identical hook commands are deduped: https://claudeissues.com/issue/76297-identical-hook-commands-registered-in-settings-and-in-a-plugins-hooks-json-are-n , https://code.claude.com/docs/en/hooks-guide

## Ledger

- OBJECT: the first `twice` counted 13 duplicates, and the parent session showed identical commands run once. The retest split them: 7 identical (run once, no longer told) and 6 by path (run twice, told). 3 pieces built, each selftest passes, each measured on real data. 38 rows binned.
- META: brain was cloned only after Max granted access; the add_repo denials were not worked around. Helpers used: 0 of the 2 allowed. Token counts come from one run an arm. "Chars" were never turned into "tokens" without a measurement.
