# 30: twins and claims (audit, no fix)

Goal anchor (Max's, verbatim): "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

Worktree w-twins, branch w-twins. Paid runs: none ($0). `benchGHM.py` not edited. No piece retired: no pair met the bar of "used by nothing and the other does all of it" (see Part 1). The only file added is this ticket.

## Results

| item | result |
|---|---|
| 1. twin hunt | 17 groups of pieces or flags that do one job; 0 removed; 15 recommendations for Max (table in Part 1) |
| 2. claim audit | 711 figures screened on the 23 pages: MATCHES 33, MATCHES-RUN 35, DIFFERS 96, CANNOT BE RECOMPUTED 278, NOT A BENCH NUMBER 269. Screen only, see Part 2 caveats |
| 2b. the README preset table | 4 rows with figures: 0 match as written. lean-short's -40% is race-short's (DIFFERS); lean-skeleton, lean-bone and lean-talk have no rows (CANNOT) |
| 2c. the existing cite check | ledger.cite finds 0 tags on all 8 pages it was run on, so its "CITE OK" proves nothing; and `config/checks.txt` does not run it at all |

## Part 1. The twin hunt

Method: every piece's first docstring paragraph (128 rows of `workshop/maps/PIECES.md`) read and grouped by the job done; the suspects named in the brief checked in code and in the presets (`loadout/presets/**/*.json`, count of presets that name the piece); selftests run (`install.py --selftest`), not counted from source. The `--selftests` count is the one printed by each piece.

<<<<<<< HEAD
Two things were checked that the brief named and that do not exist: `ledger.run` (there is no such piece; the ledger pieces are `ledger.record`, ledger.cite, `ledger.warm`) and packet.brief (no such piece; `packet.handbrief` is a mode of `packet.state`).
=======
Two things were checked that the brief named and that do not exist: `ledger.run` (there is no such piece; the ledger pieces are `ledger.record`, ledger.cite, `ledger.warm`) and packet.brief (no such piece; `packet.handbrief` is a mode of `packet.state`).
>>>>>>> claude/retire-3-memory-and-trims

| # | group | pieces (presets naming it; selftest) | what each does that the other does not | recommendation |
|---|---|---|---|---|
| 1 | never-called tools denied | `tools.lean` (167; OK, 16 tools out); `tools.core` (4: lean-bone, lean-long, lean-short, lean-skeleton; OK, 15 kept); `deny.tools` (2: solo-recall, race-denytools; **no selftest**; a fixed list copied from Max's settings; also switches on tool search); `tools.unused` (1: ultra-cloud; list from transcripts; OK); `tools.connectors` (0; MCP servers, OK) | `tools.core` is a keep-list where `tools.lean` is a deny-list, same job. `deny.tools` is `tools.lean` with a fixed list and no selftest. `tools.unused` decides from transcripts, the others from a list. `tools.connectors` denies MCP servers, not built-in tools | Merge `tools.core` into `tools.lean` as an option. Retire `deny.tools` after solo-recall and race-denytools move to `tools.lean` (tool search becomes an option there). That move changes solo-recall, a preset named in the README, so it needs a bench row first. Keep `tools.unused` and `tools.connectors` |
| 2 | indra | `memory.indra` (`indra_check.py`, checker; 0; **no selftest**); `compact.indra` (writer of compaction summaries; 33; OK) | a checker and a writer; not twins | Keep both. `memory.indra` needs a selftest. Its docstring says "the gate runs this", but this repo's `config/checks.txt` does not |
| 3 | real token counts | `budget.count` (asks Anthropic's count_tokens endpoint; needs ANTHROPIC_API_KEY; keeps answers by SHA in `scratch/token-counts.jsonl`; 0; no selftest); `index.count` (`real` reads the input tokens of a one-call reply, three times; `fit` and `estimate` make no call; 0; no selftest) | Same job, two mechanisms. The difference that matters: `budget.count` reports "not counted" without a key, `index.count` pays a call per text and works where there is no key | Merge into one piece with a mechanism option; Max picks the default. Not retired: each covers a case the other refuses |
| 4 | price a session | `budget.bill` (prices one finished transcript per turn; cache breaks; 0; no selftest); `usageGHM.py` at the loadout root (what a workspace spent, per session or week; selftest) | Both read Claude Code transcripts to price them. `budget.bill` gives the turn and the cache break; `usageGHM` gives the scoreboard | Keep both until `usageGHM`'s cost path is read in full (not done here). `budget.bill` needs a selftest |
| 5 | handoff packet | `packet.state` (154); `packet.handbrief` (4; OK) | `packet.handbrief` changes the layout of `packet.state` and refuses without it | Fold into `packet.state` as a setting; keep the piece until its 4 presets change |
| 6 | big shell output | `trim.shell` (outline of a big file printed by `cat`; 4; OK); `trim.pointer` (head, tail and a path for long output; 163) | Both catch a large `cat`. Not verified whether both hooks fire on the same command (not read) | Check that. If they overlap, keep `trim.pointer` and move the outline into it |
| 7 | same answer again, one line | `reads.once` (files; 6; no selftest found); `trim.same` (shell; max, savers, toolbox); `reads.search` (Glob and Grep; 0) | One job on three tools | One piece with three matchers |
| 8 | new code redoes old | `rebuild.island` (graph, no model; in the gate); `rebuild.judge` (a small model; judged stack only) | The judge is the model version of the island check, used where the graph has nothing | Keep both. Each docstring says which one calls a model |
| 9 | no second copy | `dupes.clones` (at session end; in the gate); `dupes.graph` (at each edit) | Same job at two moments | Keep both; each docstring names its moment. `dupes.hooks` is a stub ("nothing to install; run the check"), in no stack and no bench: a removal candidate for Max |
| 10 | "/clear now" nudges | `budget.fresh` (when a fresh session is cheaper); `compact.seal` (past a context mark); `budget.meter` (each prompt: the next turn's cost); `budget.cap` (once past a spend limit) | Three of the four say "start fresh" with a different trigger | One nudge piece with one trigger per rule |
| 11 | caveman by hook | `caveman.core` (always); `caveman.gate` (on questions); `caveman.later` (once the session is long); `caveman.sub` (helpers' reports) | core, gate and later are one hook with three triggers. sub is for helpers | Merge core, gate and later into one piece with `--when`. Keep sub |
| 12 | per-prompt memory | `recall.focus`; `recall.situate` (adds each section's path and heading); `recall.sugram` (ranks by coined-term definitions; notes kept short) | Three ranking options of one hook | Merge as options of `recall.focus`. sugram's precondition needs a read |
| 13 | saving languages | `skills.forced` (43; a hook applies them always); `skills.lang` (17; repo skills, on demand) | always-on against on-demand | Keep both; say which in each docstring |
| 14 | bench reference patches | `benchGHM --keep` (`<id>.reference.patch` beside the sheet; the race-cloud and race-wide sheets name this layout); `benchGHM --refs` (`reference/<id>.patch`, `same.txt`; the headroom, long-cloud and race sheets name this layout, read-task and e7-prompts hold the folders); both have selftests (`keep_selftest`, `refs_selftest`) | Same check: the reference patch passes, the untouched repo fails. `--refs` also handles two questions sharing one answer (`same.txt`) | One function, one layout (the `--refs` one). Migrate the 4 sheets first. Not changed here: `benchGHM.py` is protected for this ticket |
| 15 | start-cost views of a repo | `benchGHM --startgate PRESET` (what a preset puts before every session); `--startload REPO` (what a session carries before anyone types); `--unused REPO` (tools loaded and never called); `--meter REPO` (each hook timed); `kits/limit/tools/tools.unused` reads `--unused` | Same question asked of a preset, a repo, the tools, and the hooks | Keep. They should share one code path; one ticket later |
| 16 | start-of-session maps | `fractal.base` (a card per scale, the root shown at start); `graphify.base+map` (a map of what exists, printed at start) | Both show what exists at start, from a folder tree (cards) or a graph (map) | Keep both until a read shows which one a session uses |
| 17 | stray and duplicate at two moments | `layout.project` guard (a new file outside the layout, at each edit) and `sweep.project` (stray files at session end) | Same job at two moments, as in group 9 | Keep both |

Bench flags (`benchGHM.py`, 24 `add_argument` flags; the other `*GHM.py` bench tools, `armsGHM.py` and `evolveGHM.py`, parse argv by hand and were not listed): `--stack PIECE...` (install and report) and `--stacks` (only the named stacks, keep the grid) are two flags for one "apply and report" job with different units. Name-alike, not a twin: rename one.

Card names that collide with what is built (`workshop/vaults/wayfinder/first-whole-preset/19-the-hundred-cards.md`): the two card sets (top, and "The second set of cards") both name `budget.bill` and `cache.lint`, which are already built, and `budget.tide` and cache.price, which are not. The second set also names `fractal.herdr` (built). Names only in the cards, not in `PIECES.md`: `budget.tide`, cache.price, `skills.scoped`, `memory.codebook`, `recall.page`, `recall.edges`, route.reader. This is the failure the brief describes: a card names a piece that exists, and a second session writes it again.

## Part 2. The claim audit

### How it was done

Script (scratch, not in the repo): `scratchpad/claimcheck2.py`; output `scratchpad/claims2.tsv` (one line per figure: file, line, figure, bin, rows used, the sentence).

- Population: every `%`, every `$`, and every decimal with two or more places on a line that says median, cost or $ (ratios like 1.17 left out). Ranges: the figure at the start or the end of `a-b` is not counted as a figure of its own. 1249 raw matches, 711 after this.
- Named entity: the arm (from `workshop/bench/usage.txt`, 225 arms), else a preset or piece name. None named: NOT A BENCH NUMBER.
- Sheet: a 12-hex label or a toml name on the line, else the nearest heading above it. Arm in more than one sheet, or no sheet named: CANNOT BE RECOMPUTED.
- Model: named on the line or in the heading; if the arm has one model in the sheet, that model. Otherwise CANNOT.
- Baseline for `%`: the second arm named on the line, else bare, in the same sheet and model.
- Metric: `$` and decimals: cost (`cost_list_usd`); `token`/`cache` lines: tokens; `right`/`wrong`: share right; `turn`: turns. Stat: median or mean.
- Rows: all rows of that arm in that sheet and model (MATCHES). If that fails, the contiguous runs of 3 to 11 rows spanning at most 4 hours, with the baseline run within 6 hours (MATCHES-RUN, with the rows taken written out). A run is a choice of rows, so it is reported apart.
- Rounding: at the precision the page wrote.

Counts: MATCHES 33 (all rows); MATCHES-RUN 35 (a run of rows); DIFFERS 96; CANNOT BE RECOMPUTED 278; NOT A BENCH NUMBER 269. Total 711.

### Caveats (the screen is not the answer)

1. The DIFFERS are a screen, not confirmed errors. Hand checks found the screen's metric wrong for some: `21-e3.md:66` ("cave about -30%") and `21-e1.md:59` are ratios or output counts, not median cost. Table rows in `17-the-contest.md` 140-161 (round 1, one run an arm, sheet a0e042b033ff) take all rows of bare in that sheet (two), while the page's bare is one run; those lines are labelled "a lead" on the page itself.
2. Pages that do not name a sheet are CANNOT by rule, even where a sheet is obvious from the ticket they cite. This is most of the CANNOT bin (278). The rule is the brief's rule, so the bin is the finding: the pages do not say which rows they used.
3. MATCHES-RUN (35) can be coincidence: a window of rows can fit a figure by chance. Each is listed in `claims2.tsv` with its rows.

### Hand checks (the figures that matter)

Clean contest, sheet `c8fc1f123a30`, sonnet, the wide task (ticket 17 heading "the clean contest"). Rows: race-short 2026-11-24 09:13 to 10:15 (5 runs, not the 6th at 2026-11-25 05:39); bare 08:32 to 09:39 (5 runs, not the WRONG runs at 21:58 to 22:17 or the runs of the next morning); lean-long 08:34 to 09:41 (5); heir-all-short 09:44 to 10:13 (5).

| figure | page says | rows give (same rows as above) | bin |
|---|---|---|---|
| race-short median $ | 0.267 (`17-the-contest.md:205`, `TESTS.md:28`) | 0.267 | MATCHES by hand; CANNOT by rule (the TESTS line names no sheet) |
| race-short range | 0.235-0.289 | 0.235 to 0.289 | MATCHES by hand |
| bare median $ | 0.447 (`TESTS.md:28`) | 0.447 | MATCHES by hand; CANNOT by rule |
| race-short vs bare | -40% | -40.3% | MATCHES by hand |
| lean-long median $ | 0.299 | 0.299 | MATCHES by hand |
| lean-long vs bare | -33% (`TESTS.md:28`, `17-the-contest.md:208`, `23-every-saver-saved.md:48`) | -33.1% | MATCHES by hand |
| heir-all-short median $ | 0.259 | 0.259 | MATCHES by hand |
| heir-all-short vs bare | -42% | -42.1% | MATCHES by hand |

Other rows of that table (`17-the-contest.md:204-215`) come out of the script as MATCHES or MATCHES-RUN (`claims2.tsv`); those are not checked by hand. Note that the page calls race-short "lean-long with a 5-minute cache" and `lean-short` is the preset named for it. Ticket 17 says lean-short itself is not measured (`17-the-contest.md` near line 302).

### The README preset table (first thing a new user reads)

| README line | page says | rows give | bin |
|---|---|---|---|
| 113 `lean-short` | -40% against bare, ticket 17, 82 runs | the -40% is race-short's (5 v 5, sheet c8fc, the block above). lean-short is not measured. "82 runs" is the whole clean contest, not this comparison | DIFFERS (arm: page says lean-short, rows give race-short) |
| 114 `lean-skeleton` | haiku -52%, sonnet edit -26% against the old lean-long | no arm lean-skeleton in the rows; no ticket states -52% or -26% | CANNOT (no rows) |
| 115 `lean-bone` | haiku recall -51%, sonnet edit -41% | no arm lean-bone; no ticket states them | CANNOT (no rows) |
| 116 `lean-talk` | caveman on: -13% on 8 questions, +28% on a one-question session | the -13% and +28% are in `22-caveman-by-hook.md:86` and `:99`, for the arm "ultra (plugin, always on)", not lean-talk. lean-talk is lean-long with the caveman plugin (`22-caveman-by-hook.md:148`). No sheet named | CANNOT (page's arm is not the arm the ticket measured) |

The README has no other percentage or dollar figure (the count is 7, all on lines 113 to 116).

### The example numbers from the brief

- "lean-long ... -33%": matches by hand (above).
- "race-short median 0.267": matches by hand (above).

### The cite check (ledger.cite)

- cite_check.py over the 23 pages of the screen (README.md, the vault's TESTS.md and MAP.md, and tickets 17, 21-*, 22-*, 23-*): "CITE OK (23 files)", with 0 tags in every file (`grep -o '{row '` counts 0). A check on 0 tags passes trivially.
- `config/checks.txt` has no `cite_check` line. The gate does not run it on this repo.
- Fix for Max: tag the bench figures on the pages (the ledger.cite docstring says how), then add the check line to `config/checks.txt`. `config/` is protected, so this is Max's edit.

### DIFFERS, every one (file:line, figure, what the rows give; screen result, see caveat 1)

| file:line | page's figure | arm, baseline, sheet, model, rows | rows give (median cost unless said) |
|---|---|---|---|
| 17-the-contest.md:140 | -42 | race-all vs bare; wide-exam.toml a0e042b033ff; sonnet; 2 rows | -45.3% (median cost) |
| 17-the-contest.md:141 | -40 | race-early vs bare; wide-exam.toml a0e042b033ff; sonnet; 2 rows | -45.8% (median cost) |
| 17-the-contest.md:142 | -40 | race-short vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -46.2% (median cost) |
| 17-the-contest.md:143 | -35 | race-sutra vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -41.7% (median cost) |
| 17-the-contest.md:144 | -31 | race-recipes vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -38.7% (median cost) |
| 17-the-contest.md:145 | -29 | lean-long vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -37.0% (median cost) |
| 17-the-contest.md:146 | -27 | race-prefix vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -34.6% (median cost) |
| 17-the-contest.md:147 | -25 | race-denytools vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -33.5% (median cost) |
| 17-the-contest.md:148 | -22 | race-tools vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -30.8% (median cost) |
| 17-the-contest.md:149 | -15 | race-wide vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -24.2% (median cost) |
| 17-the-contest.md:150 | -13 | race-trim vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -22.7% (median cost) |
| 17-the-contest.md:151 | -12 | race-caps vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -21.8% (median cost) |
| 17-the-contest.md:152 | -9 | race-reads vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -18.4% (median cost) |
| 17-the-contest.md:153 | -8 | race-cards vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -18.1% (median cost) |
| 17-the-contest.md:154 | -6 | race-map vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -16.5% (median cost) |
| 17-the-contest.md:157 | 2 | race-indra vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -9.4% (median cost) |
| 17-the-contest.md:158 | 3 | race-longrun vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -7.8% (median cost) |
| 17-the-contest.md:159 | 4 | race-resume vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -7.6% (median cost) |
| 17-the-contest.md:160 | 13 | race-helper vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | +0.3% (median cost) |
| 17-the-contest.md:161 | 21 | race-rtk vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | +7.5% (median cost) |
| 17-the-contest.md:167 | -42 | race-all vs bare; wide-exam.toml a0e042b033ff; sonnet; 2 rows | -45.3% (median cost) |
| 17-the-contest.md:167 | -40 | race-early vs race-all; wide-exam.toml a0e042b033ff; sonnet; 2 rows | -0.9% (median cost) |
| 17-the-contest.md:167 | -40 | race-short vs race-all; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -1.7% (median cost) |
| 17-the-contest.md:167 | -35 | race-sutra vs race-all; wide-exam.toml a0e042b033ff; sonnet; 1 rows | +6.5% (median cost) |
| 17-the-contest.md:168 | -29 | lean-long vs race-all; wide-exam.toml a0e042b033ff; sonnet; 1 rows | +15.1% (median cost) |
| 17-the-contest.md:169 | 21 | race-rtk vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | +7.5% (median cost) |
| 17-the-contest.md:169 | 13 | race-helper vs bare; wide-exam.toml a0e042b033ff; sonnet; 1 rows | +0.3% (median cost) |
| 17-the-contest.md:170 | 4 | race-indra vs race-resume; wide-exam.toml a0e042b033ff; sonnet; 1 rows | -1.9% (median cost) |
| 17-the-contest.md:215 | -24 | cross-resume-notes vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -27.6% (median cost) |
| 17-the-contest.md:217 | -22 | cross-cards-helper vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -25.4% (median cost) |
| 17-the-contest.md:218 | -22 | race-tools vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -25.3% (median cost) |
| 17-the-contest.md:219 | -22 | cross-tools-trim vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -25.2% (median cost) |
| 17-the-contest.md:222 | -17 | race-wide vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -20.3% (median cost) |
| 17-the-contest.md:223 | -12 | race-denytools vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -15.4% (median cost) |
| 17-the-contest.md:224 | -8 | cross-long-plain vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -11.9% (median cost) |
| 17-the-contest.md:225 | -7 | cross-long-helper vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -11.0% (median cost) |
| 17-the-contest.md:226 | -4 | heir-sutra-recipes vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -8.2% (median cost) |
| 17-the-contest.md:228 | -2 | race-longrun vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -5.8% (median cost) |
| 17-the-contest.md:229 | -0 | race-cards vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -4.4% (median cost) |
| 17-the-contest.md:231 | 1 | race-resume vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -3.5% (median cost) |
| 17-the-contest.md:232 | 3 | race-caps vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -1.7% (median cost) |
| 17-the-contest.md:233 | 5 | race-trim vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +0.3% (median cost) |
| 17-the-contest.md:234 | 7 | race-reads vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +2.0% (median cost) |
| 17-the-contest.md:235 | 9 | cross-prefix-rtk vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +3.9% (median cost) |
| 17-the-contest.md:236 | 13 | race-indra vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +8.4% (median cost) |
| 17-the-contest.md:237 | 20 | race-helper vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +14.4% (median cost) |
| 17-the-contest.md:238 | 67 | race-map vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +59.3% (median cost) |
| 17-the-contest.md:239 | 71 | race-rtk vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +63.5% (median cost) |
| 17-the-contest.md:243 | 0.452 | race-sutra; wide-exam.toml c8fc1f123a30; sonnet; 3 rows | 0.3410 (median cost) |
| 17-the-contest.md:247 | 0.267 | bare; wide-exam.toml c8fc1f123a30; sonnet; 10 rows | 0.4671 (median cost) |
| 17-the-contest.md:250 | 70 | lean-long vs race-early; wide-exam.toml c8fc1f123a30; sonnet; 9 rows | +18.7% (median cost) |
| 17-the-contest.md:258 | 0.36 | bare; wide-exam.toml c8fc1f123a30; sonnet; 10 rows | 0.4671 (median cost) |
| 17-the-contest.md:259 | 28 | heir-start-small vs bare; wide-exam.toml c8fc1f123a30; sonnet; 5 rows | -31.4% (median cost) |
| 21-e1.md:59 | 0.012 | nothing; two-session-carry (21-e1); haiku; 16 rows | 0.0212 (median cost) |
| 21-e1.md:59 | 0.198 | nothing; two-session-carry (21-e1); haiku; 16 rows | 0.0212 (median cost) |
| 21-e1.md:59 | 0.210 | nothing; two-session-carry (21-e1); haiku; 16 rows | 0.0212 (median cost) |
| 21-e1.md:61 | 0.045 | packet.state; two-session-carry (21-e1); haiku; 20 rows | 0.0159 (median cost) |
| 21-e1.md:62 | 0.011 | packet.handbrief; two-session-carry (21-e1); haiku; 10 rows | 0.0147 (median cost) |
| 21-e1.md:62 | 0.034 | packet.handbrief; two-session-carry (21-e1); haiku; 10 rows | 0.0147 (median cost) |
| 21-e1.md:62 | 0.045 | packet.handbrief; two-session-carry (21-e1); haiku; 10 rows | 0.0147 (median cost) |
| 21-e1.md:66 | 0.006 | indra+sutra; two-session-carry (21-e1); haiku; 10 rows | 0.0176 (median cost) |
| 21-e1.md:66 | 0.076 | indra+sutra; two-session-carry (21-e1); haiku; 10 rows | 0.0176 (median cost) |
| 21-e3.md:66 | -30 | cave vs ultra; reader-exam.toml 6222; haiku; 12 rows | +27.5% (median cost) |
| 21-e3.md:66 | -50 | mega vs cave; reader-exam.toml 6222; haiku; 12 rows | -8.0% (median cost) |
| 21-e3.md:85 | 0.83 | cave; reader-exam.toml 6222; haiku; 12 rows | 0.0008 (median cost) |
| 21-e3.md:86 | 0.83 | ultra; reader-exam.toml 6222; haiku; 24 rows | 0.0006 (median cost) |
| 21-e3.md:87 | 0.92 | mega; reader-exam.toml 6222; haiku; 12 rows | 0.0007 (median cost) |
| 21-e3.md:88 | 0.83 | sutra; reader-exam.toml 6222; haiku; 12 rows | 0.0009 (median cost) |
| 21-e3.md:89 | 0.67 | braid; reader-exam.toml 6222; haiku; 12 rows | 0.0011 (median cost) |
| 21-e3.md:90 | 1.17 | cave-sutra; reader-exam.toml 6222; haiku; 12 rows | 0.0009 (median cost) |
| 21-e3.md:91 | 1.00 | cave-braid; reader-exam.toml 6222; haiku; 12 rows | 0.0011 (median cost) |
| 21-e3.md:100 | 1.11 | plain; reader-exam.toml 6222; haiku; 24 rows | 0.0005 (median cost) |
| 21-e3.md:100 | 1.05 | ultra; reader-exam.toml 6222; haiku; 24 rows | 0.0006 (median cost) |
| 21-e3.md:100 | 1.21 | cave; reader-exam.toml 6222; haiku; 12 rows | 0.0008 (median cost) |
| 21-e3.md:100 | 1.53 | cave-braid; reader-exam.toml 6222; haiku; 12 rows | 0.0011 (median cost) |
| 21-e3.md:109 | -31 | cave vs ultra; reader-exam.toml 6222; haiku; 12 rows | +27.5% (median cost) |
| 21-e3.md:110 | -25 | sutra vs ultra; reader-exam.toml 6222; haiku; 12 rows | +43.6% (median cost) |
| 21-e68.md:50 | 0.0085 | e6-none; e68-e6 35f82d7984f4; haiku; 3 rows | 0.0099 (median cost) |
| 21-e68.md:50 | 0.0121 | e6-none; e68-e6 35f82d7984f4; haiku; 3 rows | 0.0099 (median cost) |
| 21-syn.md:68 | -6 | syn-focus-brief vs bare; wide-resume-exam.toml fd814c2aa64f; haiku; 6 rows | -26.5% (median cost) |
| 21-syn.md:69 | -1 | syn-indra-receipts vs bare; wide-resume-exam.toml fd814c2aa64f; haiku; 6 rows | -24.2% (median cost) |
| 21-syn.md:70 | 0.082 | syn-delta-brief; wide-resume-exam.toml fd814c2aa64f; haiku; 6 rows | 0.0458 (median cost) |
| 21-syn.md:70 | 0.090 | syn-delta-brief; wide-resume-exam.toml fd814c2aa64f; haiku; 6 rows | 0.0458 (median cost) |
| 21-syn.md:70 | 0.096 | syn-delta-brief; wide-resume-exam.toml fd814c2aa64f; haiku; 6 rows | 0.0458 (median cost) |
| 21-syn.md:70 | 0.090 | syn-delta-brief; wide-resume-exam.toml fd814c2aa64f; haiku; 6 rows | 0.0458 (median cost) |
| 22-the-x-stacks.md:43 | -18 | race-short~cache.keep vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -16.6% (median cost) |
| 22-the-x-stacks.md:47 | -61 | race-short~rtk.base~graphify.base vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | -59.8% (median cost) |
| 22-the-x-stacks.md:48 | -61 | x-cross-diet-brace-sutra vs bare; wide-exam.toml c8fc1f123a30; sonnet; 3 rows | -61.9% (median cost) |
| 22-the-x-stacks.md:51 | 23 | x-cross-small-effort vs bare; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | +25.1% (median cost) |
| 22-the-x-stacks.md:59 | -58 | x-cross-brace-sutra vs x-apex; wide-exam.toml c8fc1f123a30; sonnet; 3 rows | +37.4% (median cost) |
| 22-the-x-stacks.md:61 | 0.167 | x-apex-tools; wide-exam.toml c8fc1f123a30; sonnet; 2 rows | 0.1927 (median cost) |
| 22-the-x-stacks.md:62 | 0.188 | x-tool-diet; wide-exam.toml c8fc1f123a30; sonnet; 1 rows | 0.2862 (median cost) |
| 23-every-saver-saved.md:72 | -32 | cross-short-wide vs cross-small-proven; wide-exam.toml c8fc1f123a30; sonnet; 3 rows | -6.9% (median cost) |
| 23-every-saver-saved.md:72 | -27 | cross-short-wide vs cross-small-proven; wide-exam.toml c8fc1f123a30; sonnet; 3 rows | -6.9% (median cost) |
| 23-every-saver-saved.md:74 | -54 | ultra-cloud vs bare; wide-exam.toml c8fc1f123a30; sonnet; 3 rows | +53.7% (median cost) |
| 23-hard.md:38 | 0.04274 | nothing; two-session-carry (21-e1); haiku; 16 rows | 0.0212 (median cost) |

## Single weakest point

The pages do not say which rows they used. Most figures (278 of 711 screened, and every README line but one) name no sheet, no model or no row set, so no one can recompute them, and the one check that could (ledger.cite) tags none of them and is not in the gate.

## Next decider

Max: (a) add the `cite_check` line to `config/checks.txt` and tag the README table's figures first (there are 4 rows); (b) decide the README rows for lean-skeleton, lean-bone and lean-talk: run them, or delete the numbers; (c) for group 1, approve moving solo-recall and race-denytools to `tools.lean` with a bench row before `deny.tools` goes.

## Commands run (for the record)

- `python3 -B scratchpad/claimcheck2.py <worktree>` (screen; not in the repo).
- python3 -B loadout/kits/test/ledger/ledger.cite/cite_check.py --usage workshop/bench/usage.txt <8 pages> ("CITE OK", 0 tags).
- `install.py --selftest` for tools.lean, tools.unused, tools.core, tools.connectors, skills.harness, skills.shelf, packet.handbrief, compact.indra, trim.shell, ledger.record: all OK. reads.once: no selftest; `deny.tools`, `memory.indra`, `cache.lint`, `budget.bill`, `budget.count`, `index.count`: none.
- A mistaken `reads.once/install.py --selftest` call created a folder named `--selftest` under the kits folder in the worktree. Removed; `git status` clean before the commit.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: reads.once: 'no selftest found' (Part 1 selftest list, group 7; commands-run list at line 221)
  Later reading: Replace 'no selftest found' with: 'selftest is read_once.py --selftest (passes, 2026-11-30); install.py has none.' Low severity.
- Claim: no selftest for memory.indra, cache.lint, budget.bill, budget.count, index.count (Part 1 selftest list; commands-run list at line 221)
  Later reading: Replace 'no selftest' for those five pieces with their selftest name and result as of 2026-11-30 (all OK). Low severity.
- Claim: benchGHM.py has 24 add_argument flags (Part 1 group 17 bench flags note)
  Later reading: Change '24' to '25 (count on 2026-11-30)'. Low severity.
- Claim: workshop/maps/PIECES.md has 128 rows (Part 1 method, line 18)
  Later reading: Change '128 rows' to '206 rows (2026-11-30)', or add 'at the 2026-11-28 tree: 128'. Low severity.
- Claim: workshop/bench/usage.txt holds 225 arms (Part 2 method, line 53)
  Later reading: Change '225 arms' to '249 distinct arms in 5192 rows (2026-11-30); 225 when the screen was run'. Low severity.
- Claim: README preset table: lean-short -40% vs bare (line 113); lean-skeleton, lean-bone, lean-talk have no figures; README has 7 figures on lines 113-116 (table rows 2b and 113-116)
  Later reading: Add a dated note: 'README as of the 2026-11-28 screen: lean-short -40% at line 113 (race-short's figure). On 2026-11-30 README was rewritten: lean-short line 166 -52% vs bare; lean-skeleton and lean-bone now carry figures (lines 167-168); lean-talk archived (177); figure lines 166, 167, 168, 172, 178.' Medium severity.
- Claim: Preset counts naming each piece (Part 1 table: tools.lean 167, packet.state 154, trim.pointer 163, compact.indra 33, tools.unused 1, tools.core 4)
  Later reading: Add a dated note 'preset counts on the 2026-11-28 tree; 2026-11-30 exact-match counts: tools.lean 168, packet.state 166, trim.pointer 175, compact.indra 42, tools.unused 5, tools.core 13'. Low severity.

