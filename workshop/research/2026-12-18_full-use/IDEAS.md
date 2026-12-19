# 77 ideas: getting full use out of GHM (and the glue between GHM, Deck, graphify and the brain skill library)

Asked by Max, 2026-12-18: "we are not using even a tenth of GHM's potential ... brainstorm 77 systems, skills, Claude
implements, programs, code strings, and actionable ideas ... and glue code between what we built."

## What the evidence says we are wasting (measured this session, 2026-12-18)

| Fact | Source |
|---|---|
| 546 pieces in `PIECES.md`; 466 of them are kits (find 125, limit 110, remember 84, test 76) | `grep -c` on `workshop/maps/PIECES.md` |
| This repo fires 16 SessionStart hooks, 7 PreToolUse groups (8 commands), 6 Stop groups (9 commands), 5 PreCompact | `.claude/settings.json` |
| Deck: 40 braces switched on, never used; 122-123 job-map commands never used (the count fell as this session used Deck); 5 default MCP tools never called | `deck lace uptake --days 14` |
| Deck: handoffs written 0, reached a later session 0 | same |
| A cloud session starts with GHM start text, Deck's CLAUDE.md, graphify's start text and ~90 skill listings at once | this session's own start |
| `rejected.py list`: nothing turned down in the last day (before this session added 2) | `.claude/hooks/rejected.py list` |
| 322 of 546 pieces say `not benched yet` | `grep -c 'not benched yet' workshop/maps/PIECES.md` |
| `ghm` is not on PATH in a cloud session (`command not found`); `python -B loadout/ghmGHM.py` works | this session |
| `ghm compile` refuses `deck brief`: GHM buttons cannot call Deck | `ghm compile "morning: deck brief, ..."` → `REFUSED` |
| Largest hooks by output (fed `{}`): subagent_start.py 4,270 B (paid by every helper agent), fractal.py 1,875 B, card.py 1,339 B | code string #65, round 2 (round 1 missed subagent_start.py) |

The pattern: pieces are built and benched one by one, then installed side by side. Nothing routes between them, nothing
measures which ones earn their bytes in real sessions, and two systems (GHM, Deck) each inject their own start text.
The ideas below go after that. Each has **Win** (why) and **Start** (the first concrete step).
Code strings #65-#71 were each run in this session; #69 and #70 through `python -B loadout/ghmGHM.py` (no `ghm` on PATH).

---

## A. Token savers (1-14)

1. **One start packet** (extend `.claude/hooks/state_packet.py` and `workshop/research/2026-12-17_start-layers`). Merge GHM's 16 SessionStart outputs, `deck brief` and graphify's notice into one ranked,
   byte-capped packet (target 1.5 KB; the real total is not measured yet, see #2). *Win:* start text is re-read every
   turn, so each byte cut is saved once per turn.
   *Start:* `startpack.py` that runs the hooks, dedupes lines, keeps top-N by a priority table.
2. **Start-text ledger** (mostly built: `kits/limit/cache/cache.hookbytes` sums bytes per hook per transcript; `nap.timings` prints them; the gap is running it every session). Log bytes each hook injects per session to `~/.githubmaster/startbytes.tsv`. *Win:* you can't
   cut what you don't count. *Start:* wrap `loadout/hookd/hookrun` to record `len(stdout)` per hook.
3. **Rent for hooks, like skill-rent.** A hook whose advice was never acted on in 20 sessions gets demoted to
   on-demand. *Win:* auto-pruning. *Start:* reuse `loadout/skills/forge/skill-rent` logic on the ledger from #2.
4. **Skill listing diet.** This session's start lists about 90 skills (counted), on every request. Keep 10 always-on; the rest behind one `librarian` door
   (Deck already does this with `deck_tool` for MCP: 1.6 KB vs 30 KB). *Win:* smaller on every request (size not measured). *Start:*
   `skill-shelf` the idle ones, measured by `ghm usage`.
5. **Hook daemon everywhere.** `loadout/hookd/hookc.c` exists but no stack names it (grep of `loadout/stacks`): one resident process instead of 30+ Python start-ups.
   *Win:* wall time per tool call and fewer timeout-dropped hooks. *Start:* make `hookd` the default in the `full` stack;
   bench before/after with `speedGHM.py`.
6. **Diff-only re-reads.** A PreToolUse hook on Read: if the file was read this session and is unchanged, answer
   "unchanged since turn N" and give only changed hunks if it did change. *Win:* stops paying twice for a file (how often that happens is not measured: `ghm pulse` found no transcript here).
   *Start:* extend a `kits/shrink` piece with a per-session hash cache.
7. **Output fuses on Bash.** Cap any Bash output over 4 KB to head+tail+file path (the harness cut this session's
   output off at about 30 KB; 4 KB is a guess, so bench it). *Start:* PostToolUse piece in `kits/limit`.
8. **graphify-first router.** PreToolUse on Grep/Glob: if the pattern looks like a symbol, answer from
   `graphify def/callers` instead. *Win:* one 200-byte answer vs pages of grep. *Start:* regex `^[A-Za-z_]\w+$` → graphify.
9. **Deck `x` commands as the default reader.** Route `cat`/`sed -n` on big files to `deck x outline` first.
   *Start:* a guard that suggests (not blocks) once per file.
10. **Compaction carry list** (exists: `.claude/hooks/compact_keep.py`; the idea is to fold the other 4 PreCompact hooks into it). PreCompact writes the 10 facts that matter (goal, done-command, files touched, rejected
    ideas) so the summary is short and the session doesn't re-derive. *Start:* merge GHM's 5 PreCompact hooks into one.
11. **Subagent briefs from a template** (`.claude/hooks/subagent_start.py` already passes the session's start text: 4,270 B per helper, so the idea becomes *trim* it to the brief). `ghm brief` exists; make apex-reader/worker prompts get it auto-filled.
    *Win:* fewer wasted subagent tokens on vague briefs. *Start:* SubagentStart hook prints the filled brief.
12. **Cheapest-model routing for helpers.** ALREADY DONE for lean-reader and apex-reader (`model: haiku`, line 5); what's left is measuring it. Reading/counting agents on the smallest model by default; `ghm usage`
    proves it. *Start:* set `model:` in `.claude/agents/lean-reader.md`, bench with `armsGHM.py`.
13. **Prompt-cache-friendly ordering.** Put stable text (CONTRACT, rules) first and volatile text (brief, time) last
    in start output so the cache prefix survives. *Start:* order rule inside idea #1.
14. **Kill duplicate guidance.** Deck's CLAUDE.md "sure-quality" list repeats GHM preset text. One source, one copy.
    *Start:* `dupes` check across both repos' CLAUDE.md + start text.

## B. Glue between GHM, Deck, graphify and the brain (15-28)

15. **`ghm` ⇄ `deck` bridge.** `ghm doctor`/`clinic` findings become Deck tasks (`deck task add --flow bugfix`);
    a done Deck task re-runs the clinic. *Win:* findings stop dying in terminal output.
16. **Deck triggers fire GHM buttons, and buttons call Deck.** Today `ghm compile` refuses `deck brief` (it only
    knows GHM steps). *Start:* teach `compile` a `deck <cmd>` step, then a "red run" Deck trigger → `ghm chain run`.
17. **One memory.** GHM `memory/` + `handoffs/`, Deck notes/handoff, Claude auto-memory: three stores. Make Deck the
    store and GHM's `memory/` a mirror. *Win:* `deck recall` finds everything.
18. **Handoffs that actually land.** Uptake shows 0 *Deck* handoffs reached a session; GHM's `.claude/hooks/idle_handoff.py` writes its own, so join the two. Stop hook: no `deck handoff` this
    session → write one from the transcript tail automatically.
19. **graphify ↔ PIECES.md.** Generate PIECES.md from the graph (+ piece manifests) instead of by hand, and ask
    "which pieces touch X?" through `graphify affected`.
20. **Librarian → ghm forge.** When `find.py` returns a brain skill that scores high but isn't installed, offer
    `ghm` to install it into this workspace's `.claude/skills` for the session only.
21. **Bench results → stack choice.** `workshop/bench/STACKS.md` results feed `ghm plan` so it recommends the stack
    that won for this kind of repo, with the measured delta in the line.
22. **Pulse → Deck momentum.** `ghm pulse` leak score becomes a line in the Deck board ("this week: 18% re-reads").
23. **Rejected ledger shared.** `.claude/hooks/rejected.py` and Deck's `dead:` convention are the same idea: one file,
    read by both briefs.
24. **Single `ghm deck` subcommand.** `ghm` shells to `deck` for status, so a user learns one command.
25. **Event bus.** A tiny append-only `events.jsonl` (`tool_failed`, `test_red`, `handoff`, `clinic_finding`) that
    GHM checks, Deck triggers and graphify rebuilds all read. *Win:* the pieces react to each other instead of each
    polling. *Start:* 40-line `bus.py` with `emit`/`tail`.
26. **graphify rebuild on commit only** (`.claude/hooks/graph_fresh.py` rebuilds at SessionStart and installs git hooks; drop the start-time half). It rebuilt in the background at this session's start; hook it to post-commit
    and skip at start. *Win:* start time and CPU.
27. **Cloud parity check** (and put `ghm` on PATH in `install/cloud-setup.sh`: cloud sessions get `command not found`). Deck's CLAUDE.md admits cloud sessions don't run its hooks. A `ghm doctor --cloud` that
    lists which pieces silently don't run in cloud and what replaces them.
28. **Plugin bundle.** `loadout/plugins/ghm-lean` exists; bundle it with Deck as one Claude Code plugin so cloud sessions
    get hooks via `/plugin install` instead of committed settings.

## C. Skills (29-40)

29. **`/ghm-start`**: one skill that runs brief → goal fence → stack check → deck brief, ends with a 5-line plan.
30. **`/leak-hunt`**: reads `ghm pulse` + `usage`, names the top 3 leaks of the last session and the piece that fixes each.
31. **`/piece-pick`**: "I want X" → searches 546 pieces via graphify + PIECES.md, returns 3 with bench evidence.
32. **`/stack-tune`**: drops pieces with zero rent from the workspace's stack, re-applies, runs `doctor`.
33. **`/handoff-write`**: Done/Left/Watch from the transcript, with file:line proof, to Deck.
34. **`/bench-it`**: wraps `benchGHM.py` so any new piece gets a paired verdict before it joins a stack.
35. **`/brace-audit`**: for Deck's 40 unused braces: show what each would have caught in the last 14 days, keep or turn off.
36. **`/clinic-fix`**: takes `ghm clinic` findings one at a time, fixes, re-runs that clinician only (`--only`).
37. **`/away-pack`**: prepares a `ghm away` run: task, cap, branch, done-command, and checks results after.
38. **`/surface-guard`**: before any edit to `ghm`, runs `surfaceGHM.py` and shows the diff to approve.
39. **`/skill-merge`**: finds near-duplicate skills (there are many variants per idea) and merges to one with flags.
40. **`/explain-ghm`**: 1-page tour for a new session generated from CONTRACT + top stacks; replaces reading READMEs.

## D. Claude implements: plugins, hooks, MCP, agents, settings (41-54)

41. **GHM MCP server with a door tool**, like Deck's: `ghm_doctor`, `ghm_plan`, `ghm_usage`, `ghm_find_piece`, plus
    `ghm_tool` for the rest. `ghm api` already emits JSON; the server is a thin wrapper.
42. **Statusline** (part built: `loadout/kits/watch/meter/meter.glance/glance.py`; extend it): tokens this session, leak %, active Deck task, guard trips. Always visible, zero context cost.
43. **Output style "ghm-lean"**: RESULT / FILES / OPEN baked in as an output style instead of CLAUDE.md text.
44. **PreModelSwitch guard** already exists (1 hook); extend to block effort switches mid-task, per Deck rule 5.
45. **UserPromptSubmit goal fence**: if no `goal:` line, infer one from the prompt and write it, don't just nag.
46. **Permission allowlist from transcripts**: run `/fewer-permission-prompts` across workspaces, commit to presets.
47. **Hook health** (settings.json already has 52 timeouts; `nap.timings` measures ms): what's missing is demotion. Every hook gets a timeout and logs slow runs; `nap.timings` reads it and demotes slow hooks.
48. **Agent output caps**: `tools:` is already narrowed (lean-reader.md:3); declare and enforce output caps.
49. **GitHub connector loop**: CI red on a GHM PR → subscribe → `rerun.pair` decides REAL vs FLAKY before any fix.
50. **Claude Docs/artifact dashboard**: `ghm serve` dashboard published as a private artifact with live data via
    `ghm api status`, viewable from phone.
51. **Scheduled triggers**: nightly `ghm clinic --all` + `verifyGHM` via a scheduled cloud task; results to Deck.
52. **Worktree isolation for experiments**: `ghm run lab` in `EnterWorktree`, auto-cleaned.
53. **Hook to record rejected ideas automatically** when a reply contains "rejected because"/"won't work because".
54. **SessionEnd sweep**: one hook does gitgc, stale cards, stray files, handoff check (merge `nap.*` + `sweep.*`).

## E. Programs (55-64)

55. **`ghm fit <ws>`** (extends `ghm plan`, loadout/ghmGHM.py:284): reads the repo (languages, size, tests, CI) and picks a stack with reasons. Replaces guessing.
56. **`ghm prune`**: finds pieces never triggered across all tracked workspaces in 30 days; proposes retirement
    (`retireGHM.py` exists; give it usage input).
57. **`ghm ab <stackA> <stackB>`**: real-session A/B: alternate stacks across sessions, compare `usage` per done task.
58. **`ghm replay <transcript>`**: replays a real transcript's tool calls against a new stack offline to estimate
    bytes saved before shipping it.
59. **`ghm map`** in HTML (`workshop/maps/ATLAS.html` exists): pieces as nodes, edges = "stacks together", color = bench verdict.
60. **`ghm diet`**: one command that applies #1, #4, #7 at once and reports bytes saved per turn.
61. **Cost-per-right dashboard**: research `2026-11-28_cost-per-right` → a live metric: dollars per accepted change.
62. **`deck`+`ghm` desktop tray** (apps/desktop exists): one icon, red when clinic finds something.
63. **`ghm sync`**: one command keeps phone, PC, cloud on the same GHM + Deck versions and stacks.
64. **Incident miner**: scans transcripts for "sorry, I was wrong", reverted edits, rerun tests; files each as a
    replay case in `workshop/bench/incidents.txt`.

## F. Code strings (65-71): drop-in one-liners

65. Bytes each start hook adds (paste in any workspace):
    ```bash
    for h in .claude/hooks/*.py; do printf '%6d %s\n' "$(echo '{}' | python "$h" 2>/dev/null | wc -c)" "$h"; done | sort -rn | head
    ```
66. Pieces with no case in the bench (candidates to bench or retire):
    ```bash
    grep -c 'not benched yet' workshop/maps/PIECES.md
    ```
67. Which hooks run per event, sorted:
    ```bash
    jq -r '.hooks|to_entries[]|"\(.value|length) \(.key)"' .claude/settings.json | sort -rn
    ```
68. Deck features never used, as a to-do list:
    ```bash
    deck lace uptake --days 30 | grep '^never used'
    ```
69. One-shot health for every tracked workspace:
    ```bash
    ghm doctor $(ghm list | awk '/^ok/{print $2}')
    ```
70. Compile a button for the daily loop:
    ```bash
    ghm compile "morning: check health, then what did I spend, then show the last sessions" --save
    ```
71. Record a dead end in one line:
    ```bash
    python .claude/hooks/rejected.py add "<idea>" "<why not>"
    ```

## G. Habits and actionable ideas: getting the use out of what exists (72-77)

72. **Daily 2-minute loop**: `morning` button (#70; add `deck brief` once #16 lands) → work → `deck handoff` → evening `ghm pulse`. Use what's built.
73. **Monthly "rent day"**: run #3, #35, #56; retire anything that didn't earn its bytes. Fewer, sharper pieces.
74. **Freeze building, start measuring for 2 weeks**: no new pieces; only instrument (#2, #25) and route (#8, #15).
    The bottleneck is not missing pieces, it's that 546 pieces don't know about each other.
75. **One "golden" stack**: pick the bench winner, make it the default for every workspace, everything else opt-in.
76. **Every finding becomes a test**: any guard miss → incident → replay case (#64). Reliability compounds.
77. **Score sessions, not pieces**: the unit is "done task per 100K tokens". Put it on the Deck board and let every
    change above prove itself against that one number.

---

## Suggested first five (three S1, then two S2 glue pieces) (biggest win for least work)

1. #2 start-text ledger + #65: see the real start cost (an hour).
2. #1 one start packet with #13 ordering: likely the largest per-turn saving.
3. #18 automatic handoff: fixes the measured 0/0 handoff gap.
4. #25 event bus + #15/#16: the glue that lets pieces react to each other.
5. #41 GHM MCP door server: makes all of GHM callable from any session, cloud included, at ~2 KB.

---

## Crucible pass (Max's Crucible protocol, adapted from theory-testing to a brainstorm)

**Grades** (Phase 2b): S0 = part built already, extend it · S1 = driven by a number measured this session ·
S2 = plausible, not measured · S3 = speculative.

| Grade | Ideas |
|---|---|
| S0 | 3 (skill-rent exists), 5 (hookd), 28 (ghm-lean plugin), 42 (meter.glance), 46 (built-in `/fewer-permission-prompts`), 56 (`retireGHM.py`), 64 (`incidents.txt`), 65-71 (each run) |
| S1 | 1, 2, 4, 16, 18, 27, 35, 66, 74 |
| S3 | 50, 58, 62, 63 |
| S2 | every other number |

**Destruction** (Phase 3): the strongest case against each idea that broke or bent.

| # | Counterexample | Verdict |
|---|---|---|
| 13 | Prompt-cache ordering is a rule inside #1, not a separate system | DISCARD (merged into #1) |
| 60 | `ghm diet` only bundles #1, #4 and #7 | DISCARD (merged) |
| 24 | `ghm deck` adds a CONTRACT row and surface for a passthrough nobody asked for; #16 covers the real need | DISCARD |
| 6 | Blocking a Read gets in the way of the harness's own file-state tracking, and a stale hash cache hides edits made by other processes | RESTRICT: advise only, never block |
| 8 | The graph can be stale (it was still rebuilding at this session's start) | RESTRICT: route only when the graph is newer than HEAD |
| 17 | Claude's auto-memory is not under the repo's control | RESTRICT: merge GHM `memory/` and Deck notes only |
| 44 | The harness may not let a hook see effort changes | RESTRICT: read the existing PreModelSwitch hook first |
| 50 | A private artifact cannot reach a local `ghm api` | RESTRICT: a scheduled job publishes snapshots |
| 53 | Phrase-matching "won't work because" misfires on quoted text | RESTRICT: a Stop hook asks for it instead of scraping |
| 75 | One golden stack conflicts with #55 (repos differ) | RESTRICT: the default for repos `ghm fit` can't classify |

**Honest count** (Phase 2c): 77 numbered, **74 distinct**; 3 were discarded as merged or weak and 7 restricted.
Asking for 77 invited padding. The numbering stays so references hold.

**Attribution** (Phase 4): #4 and #41 copy Deck's `deck_tool` door pattern. #3 reuses forge `skill-rent`. #46 is a
built-in Claude Code skill. #57 may overlap `armsGHM.py`; not checked.

**Termination** (Phase 5), round 1 → round 2:
- CORRECTION: #70 (the `compile` sentence was refused; fixed and re-run); #1, #4, #6, #7 (unmeasured sizes now marked as such).
- ADDITION: 4 rows in the facts table (322 unbenched, no `ghm` on PATH, compile can't call Deck, the largest start hooks); this section.
- CLARIFICATION: #5, #28, #42 (marked as partly built).
- Round 2: re-ran #65-#71 after the edits. One CORRECTION: `subagent_start.py` (4,270 B) is the largest hook and round 1
  missed it, which supports #11 and #48. The "first five" heading also claimed all S0/S1, which was false; fixed.
- Round 3, independent verifier (Keystone §4: a helper that saw only the doc and the repo; about 35 claims, about 25 held):
  CORRECTION: kits 455→466; #12 was already done; paths for #42 and #59. CLARIFICATION: hook counts are groups vs
  commands (both now given); 123→122 drift; rejected.py was empty when run. ADDITION of prior art (now "extend X"):
  #1, #2, #10, #11, #18, #26, #47, #48, #55. Held with no prior art found: #25 (event bus), #41 (GHM MCP server).
  Each concession was re-checked with a command before it was made (no over-correction).
  Not checked by anyone: the ~90-skill count, the 30 KB cut-off, the 4 KB cap, `graphify def/callers`, `deck task add --flow`.
- Round 4: the next round would only re-run the commands above, so **FIXED POINT REACHED for this document**. The ideas
  themselves stay S2 until #2 runs on real transcripts (see "Next finite gate").

## Collisions (FORGE C1, APEX §4 operators): GHM pieces × Max's uploaded protocols

Max's protocols (Crucible, Controlled Fire v2.1, Keystone, FORGE, APEX) were written for a physics project and a
trading lab. Here they are crossed with GHM. Every collision states a null and a way to fail; all are S2 unless marked.

| C | Collision | Hypothesis (one sentence) | Null / way to fail | Cost |
|---|---|---|---|---|
| C1 | APEX §5 "prompt is a genome" × #2 start-text ledger | A ledger of which CLAUDE.md / start-text sections a session actually acted on finds sections no session uses; dropping them changes nothing measurable | Fails if a paired A/B (`armsGHM.py`) shows worse done-rate without them | small |
| C2 | APEX §3 standards mutation × `mutantsGHM.py` + guards | Planting a defect the guards were never shown (a new secret format, a new stray-file path) gives a first-exposure catch rate, GHM's headline quality number | Null: the guards catch 100% only because the planted defects copy existing fixtures; a defect written by a subagent told only the guard's purpose decides it | medium |
| C3 | Keystone A3 predict-first × `forecastGHM.py` / `forecasts.txt` | Before a bench run, the session writes its predicted delta; calibration error shrinking over runs is a learning curve | Fails if predictions show no better calibration than "no change" over 10 runs | small (the file exists) |
| C4 | APEX §2 ladder (P0-P6) × 546 pieces | Grading every piece P0-P6 from evidence (runs, pinned, property, mutation, twin) turns the 322 "not benched yet" into a ranked to-do list | Fails if the ladder can't be scripted from bench outputs (then it's checklist theater, Controlled Fire §11) | medium |
| C5 | Controlled Fire "single finite gate" × `ghm brief` goal fence | A brief that forces one gate and one done-command cuts sessions that end with an unclosed task | Null: compare open-ended vs fenced sessions on handoff "Left:" length; no difference means the fence is cosmetic | small |
| C6 | Protocols as pieces × `loadout/presets` + output styles | Ship Crucible / Controlled Fire / Keystone as GHM presets (output style + Stop check), selectable with `ghm preset apply`, so rigor is installable instead of pasted | Fails if the Stop check can't tell, from a reply, whether the protocol's required lines (labels, FIXED POINT, counter-example first) were produced | small |
| C7 | APEX §1 spirit audit × GHM stacks (S3) | Each stack states its "spirit" as one checkable behaviour; a stack whose check never fires is not inherited | Fails if most spirits can't be reduced to a script check | medium |
| C8 | Twin operator × #8 graphify router | A slow grep twin run beside graphify on 1 in 20 queries measures how often the graph misses (staleness rate) | Null: zero disagreements across 100 queries means the twin can be retired | small |

**Ablate** (APEX §4), applied to this list's own premise: turn off all 16 SessionStart hooks for one session and see
whether anything notices (verifyGHM, done-rate, handoff). If nothing does, #1-#3 are understated. If something breaks,
the ledger in #2 says which hook carried the load. This is the cheapest test of the whole token-saving section.

**Invert**: the anti-list is "build more pieces". The surest way to waste GHM is idea #78: write another 77 ideas. So
#74 (freeze building, measure two weeks) is the operative item, and the collisions above are mostly measurements.

**Keystone §1.7, the strongest reason this document is wrong:** it is 77 designs and no builds, the same failure it
diagnoses. It also measured nothing about real usage: `ghm pulse` found no transcript in this cloud container, so every
"Win" here is S2 until #2 runs on Max's PC.

**Next finite gate (Controlled Fire §0.6):** run code string #65 and `ghm usage --week` on Max's PC, where the transcripts
are. That one number (start bytes × turns per week) decides whether section A is worth building first.
