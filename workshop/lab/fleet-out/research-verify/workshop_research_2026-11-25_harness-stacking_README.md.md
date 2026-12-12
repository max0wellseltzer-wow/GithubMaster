## Source check: `workshop/research/2026-11-25_harness-stacking/README.md`

**Short answer:** Every claim I could check against the files it names holds up. That covers the big-repo numbers, the opus row of the proof table and what each piece's code does. But all 7 file paths in the "What was built" table (README.md:10-16) are out of date: the kits now sit inside group folders. And most of the measured claims point only to raw runs I couldn't open, or to nothing.

Two things to know first:
- The note's sources are files in this repo, not outside pages. No source was unreachable over a network.
- Where a claim's only backing is a docstring by the same author, it is agreement, not independent proof. I mark those "SUPPORTED (same-author docstring)".

### A. "What was built" table (README.md:10-16)

| # | Claim | Source named | Verdict | What the source says |
|---|---|---|---|---|
| A1 | rtk pytest fix at `loadout/kits/rtk/rtk.base/rtk_guard.py` | that path | **Path NOT SUPPORTED** (file does not exist). **Behaviour SUPPORTED** at `loadout/kits/shrink/rtk/rtk.base/rtk_guard.py` | :88 `"""rtk's own config (the path `rtk config` names) is told to leave RAW alone; then proven by one probe.`; it is called at session start via `alive()` (:63 `raw = pytest_raw()`) |
| A2 | `tools.core` denies all built-ins except Bash, Read, Edit, Write, Glob, Grep, ToolSearch, Agent/Task and a few; honors `config/tools-kept.txt` | `loadout/kits/tools/tools.core/install.py` | **Path NOT SUPPORTED** (does not exist). **Behaviour SUPPORTED** at `loadout/kits/limit/tools/tools.core/install.py` | :35-36 `KEEP = {"Bash", "PowerShell", "Read", "Edit", "Write", "Glob", "Grep", "ToolSearch", "Task", "Agent", "TaskStop", "TodoWrite", "AskUserQuestion", "EnterPlanMode", "ExitPlanMode"}`; :23 `Kept tools are the ones in config/tools-kept.txt` |
| A3 | Fractal resume line: one line instead of the card; -6 to -9% tokens, -8 to -12% $ | `loadout/kits/fractal/fractal.base/fractal.py` (`hook`, `TOLD`) | **Path NOT SUPPORTED**. **Claim SUPPORTED (same-author docstring)** at `loadout/kits/find/fractal/fractal.base/fractal.py` | :351 `TOLD = "graphify-out/.fractal-told"`; :358-359 `haiku -6% tokens -8% $, sonnet -9% tokens -12% $`; :380-381 prints one line on resume |
| A4 | `graphify.nomcp` removes the MCP server, keeps the graph and hooks; -22% $ | `loadout/kits/graphify/graphify.nomcp/` | **Path NOT SUPPORTED**. **SUPPORTED** at `loadout/kits/find/graphify/graphify.nomcp/install.py` | :1 `Keep graphify's code graph and the hooks that keep it true, but take its MCP server out`; :11 `$0.169 (-22%)` |
| A5 | `tests.autotest` is in no preset | `loadout/kits/tests/tests.autotest/` | **Path NOT SUPPORTED**. **SUPPORTED** at `loadout/kits/test/tests/tests.autotest/install.py` | :15-16 `So it is in no preset`. That docstring also says (:13-15) a later run measured it at +31% / +14% tokens, `the first win was noise`. The note's table at :70 does not mention this. |
| A6 | `tests.prefetch` gives failing tests and the files they import; in no preset | `loadout/kits/tests/tests.prefetch/` | **Path NOT SUPPORTED**. **SUPPORTED** at `loadout/kits/test/tests/tests.prefetch/install.py` | :1-2 `hand it the failing lines and the repo files those tests import`; :12-13 `Not in lean-long for that reason` |
| A7 | `lean-long` gets `tools.core` after `tools.lean` | `loadout/presets/lean-long.json` | **Path NOT SUPPORTED** (file is now `loadout/presets/use/lean-long.json`). **SUPPORTED** | :6-7 `"tools.lean",` `"tools.core",` |

### B. Proof table (README.md:20-33)

| # | Claim | Source | Verdict | Evidence |
|---|---|---|---|---|
| B1 | Each run had an empty rtk config folder | `kit/run_real.py` (from the folder map) | **SUPPORTED** | :8-9 `x = os.path.join(d, "xdg"); os.makedirs(x)` … `{"XDG_CONFIG_HOME": x}` |
| B2 | opus (2): 568k / 0.416 → 253k / 0.219; -55% tokens, -47% $ | `runs/w5-real-*.jsonl` → `runs/w5-real-opus.jsonl` | **SUPPORTED** (my arithmetic) | `real-before` ctx 617438 (:1) and 519036 (:3), median 568,237. Cost 0.4437 and 0.3876, median 0.4157. `real-after` ctx 263620 (:2) and 242293 (:4), median 252,956. Cost 0.2276 and 0.2098, median 0.2187. That is -55.5% tokens and -47.4% $. |
| B3 | Every run passed 6/6 (opus) | same | **SUPPORTED** | All 4 rows show `"steps": [1, 1, 1, 1, 1, 1]` |
| B4 | One old-build opus run passed every step but left the suite failing | same | **SUPPORTED** | :1 `"arm": "real-before", ... "steps": [1, 1, 1, 1, 1, 1], "pass_": false`. That `pass_` means "suite passed" is my reading; I did not confirm it in `run_long.py`. |
| B5 | haiku (3) and sonnet (2) rows | `runs/w5-real-*.jsonl` | **NOT CHECKED** | I can't list folders. I tried `w5-real-{old,new,haiku,sonnet,h,hs,hsn}.jsonl` and `w5-real.jsonl`; none exist. |
| B6 | Old = repo at 3c365e7; about 520 sessions | none | **NOT CHECKED** | No git access; no source is named for the count. |

### C. Findings (README.md:37-54)

| # | Claim | Source | Verdict | Evidence |
|---|---|---|---|---|
| C1 | 35 commands were checked raw against their rtk rewrite | `kit/rtkcheck.py` | **SUPPORTED** | `kit/rtkcases.txt` has 35 lines (:1-35). `rtkcheck.py:8` loops over that file. |
| C2 | Only the `python -m pytest` forms break; rtk 0.49 drops the repo from the import path; fix alone saves -46% | none in the note | **NOT CHECKED** (needs rtk to be run). Same claim in the repo at `rtk_guard.py:74-77`: `leaving these raw cut a GithubMaster session's tokens by 46%. Only these forms break (35 commands probed...)` |
| C3 | rtk ignores its whole config if one section is incomplete | none | **NOT CHECKED** |
| C4 | "say hi" costs 39,537 tokens with all tools vs 6,485 with core tools; the per-tool costs (Workflow 8.4k … ~0); Agent adds about +20% | none | **SUPPORTED (same-author docstring) only**: `tools.core/install.py:10-13`, :18 `it costs about 20% on a 6-step session`. Raw runs not named, so NOT CHECKED. |
| C5 | Skills still run with the Skill tool denied | none | **NOT CHECKED** |
| C6 | `skillListingBudgetFraction`: 0.03 cut nothing, 0.003 saved 4.4k, 0 loads every skill (34.6k) | `kit/sk0003.json` (folder map) | 0.003 setting exists (`sk0003.json:1 "skillListingBudgetFraction": 0.003`); savings **NOT CHECKED**. **Possible conflict:** `loadout/presets/use/lean-long.json:49` says `Claude Code 2.1.332 refuses a settings file holding 0 and drops all of it`. That may explain "0 loads every skill" but gives a different reason. |
| C7 | Token anatomy figures (14.4k, 14.1k, 11.0k, 10.4k, 30k) | `kit/anat.py` | **NOT CHECKED** (would need running on transcripts) |
| C8 | The first card stays in the conversation after `--resume`, 3/3 | none | **SUPPORTED (same-author docstring)**: `fractal.py:360` `a code only a startup hook printed was quoted after --resume, 3/3` |

### D. Tried and not adopted (README.md:58-71)

| Claim | Verdict |
|---|---|
| Prefetch: -40% on one-shot fixes, ~0 on long sessions | **SUPPORTED (same-author docstring)**: `tests.prefetch/install.py:11-12` `about -40% tokens ... A 6-step session gained about 0` |
| Autotest: sonnet 17 vs 22.5 turns, same tokens, $ -17%; haiku +4% | **SUPPORTED (same-author docstring)**: `tests.autotest/install.py:11-13`. `kit/hooks/autotest.py` exists (:1). |
| promptCacheTtl kept at 1h | **SUPPORTED**: `lean-long.json:36` `"promptCacheTtl": "1h"` |
| sutra +18%, exclude-dynamic +14%, 2-Bash 1/3, tiny prompt -2k, strict-mcp ~0, effort low, terse, `--autocompact` refused | **NOT CHECKED** (no source named) |

### E. Open / big repo (README.md:75-86)

| # | Claim | Source | Verdict | Evidence (medians I computed) |
|---|---|---|---|---|
| E1 | Full lean-long: 29/30, 606k, $0.214, 101 s | `runs/b-bigrepo.jsonl` | **SUPPORTED** | sonnet `big-ll` rows :1,:4,:13,:16,:19: ctx median 606,619; cost 0.2135; secs 101; one failed step at :1 `"steps": [0, 1, 1, 1, 1, 1]` |
| E2 | Without MCP server and graph hook: 30/30, 572k (-6%), $0.185 (-14%), 72 s (-29%) | same | **SUPPORTED** (the $ drop works out to -13.4%, -13.6% from the rounded figures) | `big-nograph` :2,:5,:14,:17,:20: ctx 572,859; cost 0.1848; secs 72; all steps 1 |
| E3 | Without the card index too: 28/30, 559k, $0.190 | same | **SUPPORTED** | `big-nographfr` :3,:6,:15,:18,:21: ctx 559,627; cost 0.1895; failed steps at :6 and :18 |
| E4 | MCP off only, sonnet: 30/30 vs 29/30, 589k vs 597k, $0.169 vs $0.217 (-22%) | `runs/b3-nomcp.jsonl` | **SUPPORTED** | `big-nomcp` ctx 589,603, cost 0.1694; `big-ll` ctx 596,884, cost 0.2170; failed step at :5 |
| E5 | Haiku: 18/18 both, -5% tokens | same | **SUPPORTED** | :11-16 all steps 1; ctx medians 890,973 → 847,287 (-4.9%) |
| E6 | `graphify.nomcp` in lean-long after graphify.base | lean-long preset | **SUPPORTED** | `lean-long.json:10-11` `"graphify.base",` `"graphify.nomcp",` |
| E7 | …and applied to GithubMaster itself | none | **SUPPORTED (indirect)** | `.mcp.json:2` `"mcpServers": {}` (no graphify server) |
| E8 | 3 of 15 sessions edited only the installed copy; ~640 files | none | **NOT CHECKED** |

### F. Fixtures (README.md:90-93)

| Claim | Verdict | Evidence |
|---|---|---|
| Max allowed the fixtures folder in `config/twins-allowed.txt` | **SUPPORTED** | :2 `workshop/research/2026-11-25_harness-stacking/fixtures` |
| The dupes check honors a folder line; 1 and 2 planted bugs | **NOT CHECKED** |

### What to fix in the note
1. All 7 paths at README.md:10-16 are wrong. The kits moved into group folders (`kits/shrink/rtk`, `kits/limit/tools`, `kits/find/fractal`, `kits/find/graphify`, `kits/test/tests`), and the preset moved to `presets/use/`.
2. Most of the checked numbers back the note up. But the haiku and sonnet proof rows (B5) and most claims in C and D name no raw source. For those, the only backing is a docstring by the same author.
3. The note leaves out that autotest's first win was later found to be noise (A5). Its reason for "0 loads every skill" is not the one in lean-long.json (C6).
