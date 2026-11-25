# GithubMaster inventory mapped against Deep Work: what is built, what is missing, what was already decided

Scope: the local repo `/home/user/GithubMaster` (branch `claude/busy-meitner-bcrjgy`, 99 commits, newest merge `184eaa9`), read only. Sources are repo paths, given relative to the repo root, with line numbers where useful. "Max" is the owner named in the repo (`GHM_OWNER` in `.claude/settings.json`). Byte and token figures are the repo's own unless marked "computed here".

Where this file is: the intended location was `workshop/research/2026-11-20_deep-work-x-ai/research_notes/Deep work for AI workflows/4_githubmaster_inventory_and_gaps.md`. On 2026-11-20 the master layout guard refused that Write: "is in GithubMaster's main folder, which no session edits ... Work in your own copy ... `git worktree add .claude/worktrees/<name> -b <name>`". This copy was saved to the session scratchpad instead. The refusal is evidence for G8 and G11 below.

## Q1. Inventory: every piece, tool, stack, preset and practice, what it does, which waste it fights

### Takeaway
GithubMaster is a library of small Claude Code hook pieces (`loadout/<kind>/<thing>/<thing>.<variant>/`), grouped into stacks and presets, plus a bench that proves they stack and measures their per-session cost. Most pieces fight three wastes: rebuilding what exists, reading too much (startup text, tool output, whole files), and actions nobody approved. Very few pieces deal with how a session is shaped in time: its scope, its ending, idle time, or switching tasks.

### Cited Findings

**Repo conventions any new proposal must fit**
- A piece is `loadout/<kind>/<thing>/<thing>.<variant>/`, installed with `python <piece>/install.py <repo>`. `base` is the plain variant and `base+map` is base plus an option. A start has no `install.py`. — [README.md:61-62,117-118](README.md)
- The kinds are `starts/` (makes a workspace), `guards/` (refuses an action before it happens), `checks/` (gives a verdict before a session ends), `kits/` (adds a tool), `stacks/` (a list of pieces) and `practices/` (Max's words that no hook can enforce). — [README.md:66-73](README.md)
- Each file's docstring is its documentation. There is no second page per piece. — [README.md:63](README.md)
- A tool of GithubMaster itself ends in `GHM`, so that it is never confused with another tool of the same name (for example Claude Code's own `doctor`). — [README.md:45-57](README.md)
- "A tool that somebody has to remember to run is a tool that is off. Each kit keeps itself on at session start." Every hook gets a timeout of 1800 s (`settings_merge.LIMIT`). — [README.md:159-170](README.md)
- Installers only add, so they are idempotent. All writes to shared files go through `loadout/settings_merge.py` (`merge`, `check`, `allow_new`, `ignore`, `mcp_server`, `plugins`, `env`, `owner`). A variant holds only what differs from the base. — [loadout/settings_merge.py docstring](loadout/settings_merge.py); [README.md:226-228](README.md)
- Checks live in one protected list, `config/checks.txt`. Only an installer adds a line. A failing check sends the session back up to 8 times ("Keep 8"), then shuts the response down. — [README.md:75-78](README.md); [loadout/checks/gate/gate.base/check_gate.py:35](loadout/checks/gate/gate.base/check_gate.py)
- The bench installs every pair of pieces and every stack in throwaway folders. It writes `STACKS.md` and `PIECES.md`, which are never edited by hand. A new real mistake becomes one line in `workshop/bench/incidents.txt`. — [README.md:209-219](README.md)
- Hooks are written to cost nothing when nothing is wrong. They use only the standard library, carry a `--selftest`, and print nothing when clean. Examples: [rule_guard.py docstring](loadout/guards/rules/rules.base/rule_guard.py), [doctor.base install docstring](loadout/checks/doctor/doctor.base/install.py), [readyGHM.py docstring](loadout/readyGHM.py).
- Practices are Max's words quoted exactly, with a date. "A practice is words, so it costs tokens wherever it is shown: one goes in a workspace only when Max puts it there." — [loadout/practices/README.md:3-5](loadout/practices/README.md)
- A preset is not a stack. It fixes three things together: the pieces, the env limits written to `.claude/settings.local.json`, and the workflow steps written to `.claude/preset.md`. `fractal.base` shows those steps at session start, at most 900 bytes. A workspace has one preset at a time. — [loadout/presets/presetGHM.py docstring](loadout/presets/presetGHM.py)
- The owner's name reaches every hook as `GHM_OWNER`. — [README.md:99-103](README.md)
- Sessions do not edit GithubMaster's main checkout. The master layout guard refuses, and answers with `git worktree add .claude/worktrees/<name> -b <name>`, commit there, merge. — [README.md:206-207](README.md); confirmed by this session's refused Write
- Layout rule in GithubMaster itself: a new page (`.md`) may go only under templates, a start's skeleton, or `workshop/vaults/**`. `workshop/research/**` is not in the master profile's allowed list. — [loadout/guards/layout/guard.py:79-85](loadout/guards/layout/guard.py)

**Starts** (each makes a dedicated workspace from an empty folder)
- `starts/prototype/prototype.base`: a folder and one `.py` file, with no git, guard or hook. "rules cost more than a throwaway is worth." It refuses a folder that is a version of the one beside it. Waste fought: setup overhead, and rebuilds that start as `thing.2`. — [prototype.py docstring](loadout/starts/prototype/prototype.base/prototype.py)
- `starts/seed/seed.base`: 17 stdlib files in a single script. It brings the one-plan rule, the handoff note, the proof-of-done rule, the protected-path list, the startup-cost budget and the stray-file sweep. Waste fought: drift, and sessions without orientation. — [seed.py:17-22 docstring, 221-225](loadout/starts/seed/seed.base/seed.py)
- `starts/project/project.base`: the numbered `docs/` layout (`60-plans/ACTIVE.md` is the single plan; `80-sessions/handoffs/`), then applies the `project` stack. — [new_project.py docstring](loadout/starts/project/project.base/new_project.py); [skeleton/docs/README.md](loadout/starts/project/project.base/skeleton/docs/README.md); [60-plans/README.md](loadout/starts/project/project.base/skeleton/docs/60-plans/README.md)

**Guards** (refuse before the action)
- `guards/layout/*` (`guard.py`, one file with seed, project and master profiles):
  - SessionStart prints the house rules, `README.md` and the newest handoff.
  - It refuses a Read over 40 KB (`BIG`), a new file outside the layout, and any edit that grows what the next session reads at startup (`STARTUP_BUDGET = 9_000`, `CLAUDE_MD_BUDGET = 2_400`, `CAP = 3_000` per printed file).
  - Stop sweeps for stray files.
  - In GithubMaster it refuses edits to tracked files in the main checkout, and answers with the commands for a worktree.
  - Wastes fought: startup bloat, whole-file reads, sprawl, and two sessions writing one folder.
  — [guard.py:1-31,52-58,92-101](loadout/guards/layout/guard.py); [README.md:206-207](README.md)
- `guards/dupes/dupes.graph`: refuses a versioned or renamed twin of a file, folder, function or class, and hints which existing files share the new file's words. Waste fought: rebuilds. — [dupes_guard.py docstring](loadout/guards/dupes/dupes.graph/dupes_guard.py)
- `guards/rules/rules.base`: sessions cannot write CLAUDE.md-type files, and protected files are hash-checked at Stop. Wastes fought: rule creep, and silent changes to protected files. — [rule_guard.py docstring](loadout/guards/rules/rules.base/rule_guard.py)
- `guards/rebuild/rebuild.notice`:
  - UserPromptSubmit holds Max's next message once and shows him every refusal he has not seen.
  - The first file of a new package under `src/` stops the session and asks Max.
  - Wastes fought: the owner being blind to refusals, and scope creep into a new package.
  — [rebuild_notice.py docstring](loadout/guards/rebuild/rebuild.notice/rebuild_notice.py)
- `guards/herdr/herdr.verbs`: through `hc` (herdr-core) a session may only look, start guarded `claude` helpers, and drive the helpers it started. Everything else is refused. Waste fought: bypassing the rules. — [herdr_guard.py docstring](loadout/guards/herdr/herdr.verbs/herdr_guard.py)

**Checks** (a verdict at Stop or at commit)
- `checks/gate/gate.base` runs `config/checks.txt` at Stop when there is work to check. `--commits` runs the same list as a pre-commit hook. — [check_gate.py docstring](loadout/checks/gate/gate.base/check_gate.py)
- `checks/dupes/dupes.clones` finds twins and copied function bodies. — [dupes_check.py](loadout/checks/dupes/dupes.clones/dupes_check.py)
- `checks/rebuild/rebuild.island` finds new code that uses nothing the repo had and that nothing uses. — [island_check.py](loadout/checks/rebuild/rebuild.island/island_check.py)
- `checks/rebuild/rebuild.judge` is the only piece that spends tokens: one haiku call of about 2,000 tokens, only when new code exists. It is in no start. — [judge_check.py](loadout/checks/rebuild/rebuild.judge/judge_check.py)
- `checks/sweep/sweep.project` finds stray files. — [stray_check.py](loadout/checks/sweep/sweep.project/stray_check.py)
- `checks/doctor/doctor.base` runs a SessionStart doctor that is silent unless there is a fault, tells a fault once, and warns a new session when the folder already holds uncommitted work ("Start this one in its own worktree"). — [doctorGHM.py:212-219](loadout/doctorGHM.py); [doctor.base install docstring](loadout/checks/doctor/doctor.base/install.py)

**Kits** (add a tool)
- `kits/deny/deny.base`: deny rules for what cannot be undone, plus ask rules on `git commit`, `git push` and `claude plugin`. — [install.py](loadout/kits/deny/deny.base/install.py)
- `kits/rtk/rtk.base`: shell output is shortened through rtk. `rtk_guard.py` closes the bypass of deny rules through an `rtk` prefix. SessionStart says what RTK saved. — [install.py](loadout/kits/rtk/rtk.base/install.py); [rtk_guard.py](loadout/kits/rtk/rtk.base/rtk_guard.py)
- `kits/trim/trim.pointer`: PostToolUse on Bash. Output over 6,000 bytes is saved to `scratch/out/`, and the session gets 40 head lines, 40 tail lines and the path. Waste fought: tool-output flooding. — [trim_pointer.py:20](loadout/kits/trim/trim.pointer/trim_pointer.py)
- `kits/cache/cache.keep`: a PreModelSwitch hook. A warm cache over `FLOOR = 20000` tokens makes `/model` ask with the cost. In unattended runs that "ask" counts as a refusal. Waste fought: cache re-writes. — [cache_keep.py:1-18](loadout/kits/cache/cache.keep/cache_keep.py)
- `kits/compact/compact.base`: PreCompact prints what the summary must KEEP (Max's rulings word for word, open questions, failures, proven work, the exact next step) and what to drop. It adds facts read from disk (uncommitted files, working memory, questions waiting on Max). — [compact_keep.py:32-40](loadout/kits/compact/compact.base/compact_keep.py)
- `kits/memory/memory.base`: dated typed notes that are never edited, only replaced. SessionStart prints short-term notes (cap 2,000 bytes). `--ask` writes a `waiting_on: <owner>` question; Max answers it in the note and the next session sees the answer. — [memory.py docstring, :37,105](loadout/kits/memory/memory.base/memory.py)
- `kits/subagents/subagents.base`: a SubagentStart hook that re-runs the workspace's SessionStart hooks for each subagent (1,600 bytes per hook, 4,000 in all). Waste fought: an uninformed subagent rebuilding things. — [subagent_start.py:25-26](loadout/kits/subagents/subagents.base/subagent_start.py)
- `kits/graphify/graphify.base`: keeps the code graph fresh at SessionStart, with no model call, and serves it over MCP. — [graph_fresh.py](loadout/kits/graphify/graphify.base/graph_fresh.py)
- `kits/graphify/graphify.base+map`:
  - Prints "what already exists" at start (`CAP = 8_000`), again after `/clear` or compaction, but not on resume or fork.
  - Queries use `--budget 600`.
  - Measured: the map costs about 0.23% of cost, while the graphify skill the model loaded by itself cost about 7.9M tokens.
  — [graph_map.py:1-33,42](loadout/kits/graphify/graphify.base+map/graph_map.py)
- `kits/graphify/graphify.base+repos`: one merged graph across several repos, with a hint when a name already exists in another repo. — [graph_repos.py](loadout/kits/graphify/graphify.base+repos/graph_repos.py)
- `kits/fractal/fractal.base`: one card per scale (each about 1,200 bytes); the root card is printed at start, and so is `preset.md`. Help line: "BEFORE any grep, ls, find or Glob, run" `fractal.py find`. Waste fought: exploratory reading. — [fractal.py docstring, :340-343](loadout/kits/fractal/fractal.base/fractal.py)
- `kits/fractal/fractal.rules`: a path-scoped `.claude/rules/fractal/<folder>.md`, so a folder's card loads only when that folder is first touched. — [fractal_rules.py](loadout/kits/fractal/fractal.rules/fractal_rules.py)
- `kits/fractal/fractal.herdr`: `brief` sends one subtree to a helper; `fold` returns RESULT / FILES / OPEN as one card, about 300 tokens per helper for the lead. — [fractal_helper.py](loadout/kits/fractal/fractal.herdr/fractal_helper.py)
- `kits/fractal/fractal.obsidian`: the cards exported as Obsidian notes. Max's `say:` line feeds back into the card gists. — [fractal_vault.py](loadout/kits/fractal/fractal.obsidian/fractal_vault.py)
- `kits/obsidian/obsidian.base` (VAULT.md printed at start, cap 1,200), `obsidian.base+dash` (Bases dashboards: Waiting on owner, Memory, Recent), `obsidian.base+canvas` (architecture canvas, prints nothing). — [install docstrings](loadout/kits/obsidian/)
- `kits/plugins/plugins.lean` switches off the web and mobile plugins for one repo. It is the single exception to Max's rule that "a plugin stays on unless it gets in the way of a GithubMaster piece, and what it costs in tokens is never by itself a reason to switch it off". — [plugins.lean/install.py docstring](loadout/kits/plugins/plugins.lean/install.py)
- `kits/skills/skills.base` names the skills a repo needs from an unloaded library (`config/skills.txt`), so a skill costs nothing until it is read. — [skills_start.py](loadout/kits/skills/skills.base/skills_start.py)
- `kits/templates/templates.base` provides decision, finding, handoff, how-to, idea and prereg templates. — [install.py](loadout/kits/templates/templates.base/install.py)

**Stacks** — [loadout/stacks/*.txt](loadout/stacks/)

| Stack | Pieces |
|---|---|
| `lean` | deny, rtk, plugins.lean, herdr.verbs |
| `savers` | trim.pointer, cache.keep |
| `recall` | lean + graphify.base, fractal.base, fractal.rules, trim, cache.keep |
| `swarm` | recall + fractal.herdr |
| `guarded` | layout, gate, sweep, rules, graphify, dupes, island, notice, herdr |
| `judged` | guarded + judge |
| `full` | graph+map, dupes, island, notice, memory, obsidian+dash, rtk, plugins.lean, subagents, compact, herdr |
| `knowing` | full + deny + templates |
| `project` | guarded + deny, templates, obsidian |

**Presets** — [loadout/presets/*.json](loadout/presets/)

| Preset | Pieces and limits | Workflow steps |
|---|---|---|
| `solo-recall` | caps of 8–12 K | 1. cards before files. 2. read by symbol. 3. "One task, one session: when the task changes, say so and ask Max to /clear. No model or effort switch mid-session." 4. rtk. 5. end with RESULT / FILES / OPEN. |
| `lead-helpers` | subagent model haiku | the lead reads cards and folds only; 2 to 5 helpers; `hc wait`, no polling; end RESULT / FILES / OPEN |
| `deep-read` | subagents forced to haiku (`CLAUDE_CODE_SUBAGENT_MODEL_FORCE`); caps of 6–8 K | breadth over about 13 cards, then depth by helpers; ask Max before saving a note |
| `ship-guarded` | every guard, plus the gate | "One change, then the gate. A refusal is information"; no commit without Max's yes |

**GHM tools**
- `applyGHM.py`: installs stacks, with `--plan`, `--with` and `--without`.
- `doctorGHM.py`: are the pieces present, current and running.
- `readyGHM.py`: a banner when a program a piece runs is missing.
- `renameGHM.py`, `mergeGHM.py`: report what would change, and change nothing unless asked.
- `workshop/bench/benchGHM.py`:
  - pairs, stacks, incidents and worktree runs;
  - `--exam`: fresh sessions answer questions about a repo's memory, and the repo's code grades them.
- `workshop/bench/checkupGHM.py`: 29 self-checks.
- `workshop/vaults/sources/distillGHM.py`: one haiku call turns a source into at most 12 quoted bullets, so the source never rides in a prompt.
— [README.md:48-57](README.md); [benchGHM.py docstring](workshop/bench/benchGHM.py); [checkupGHM.py docstring](workshop/bench/checkupGHM.py); [distillGHM.py docstring](workshop/vaults/sources/distillGHM.py)

**Practices** (Max's words): continue out of order only with judgment; rebuild prevention must live in GithubMaster; only installers add checks; "Keep 8"; "Do not over engineer or slop up our githubmaster folder"; keep it "concise and clean"; report results, not bad reasoning; "no weak nonapplicable tests"; do not invent numbers or rules for him; do not implement drafts until he approves "after extensive discussion". — [loadout/practices/README.md:7-18](loadout/practices/README.md)

**GithubMaster's own session setup** — [.claude/settings.json](.claude/settings.json)
- PreToolUse: the dupes guard and the master layout guard on edits; `rtk_guard` and `rtk hook claude` on Bash.
- Stop: the gate.
- SessionStart: `graph_fresh`, `graph_map`, `rtk --start`, and the doctor at the fixed path `C:/GithubMaster/loadout/doctorGHM.py`.
- env: `CAVEMAN_DEFAULT_MODE=ultracave`, `TOKEN_OPTIMIZER_READ_CACHE_MODE=block`.
- `enabledPlugins`: caveman, tokeneconomizer, token-optimizer.
- The deny list protects `config/checks.txt`, `twins-allowed.txt`, the pre-commit hook, `settings.json` and `.mcp.json`, and blocks `--no-verify`, `rtk run` and `rtk bypass`.

### Inferences
- The library's center of gravity is space: where files go, what exists, and what is read. Time and session shape (when to stop, when to clear, what this session is for) is barely covered, and covered almost only by text in presets.
- GithubMaster already has one strong primitive for rituals, the SessionStart hook pattern (silent when clean, capped bytes), and one for summaries, RESULT / FILES / OPEN plus the handoff template. New Deep Work pieces could reuse both rather than invent new forms.

### Gaps
- I did not run the bench or the hooks. Behavior is taken from docstrings and generated reports, not observed. The one exception is the master layout guard, which refused this note's Write.
- I did not read the full bodies of `seed.py` (969 lines) and `herdr_guard.py` (901 lines). Their claims come from their docstrings.

## Q2. Mapping: Deep Work principle -> GithubMaster pieces that embody it (or GAP)

### Takeaway
Six of the eleven principles are partly embodied: environment, rituals, saying no, the any-benefit trap, productive-meditation summaries, and measurement. Shutdown and attention residue are present as text and templates but are not enforced by hooks. Cast-iron blocks (session scope), planning and buffers, and deliberate rest (cache time-to-live, idle time, schedules) are mostly gaps.

### Cited Findings

| # | Principle [machine analogue] | Embodied by (evidence) | Status |
|---|---|---|---|
| 1 | Environment / grand gesture [dedicated workspace, worktrees, clean start] | Three starts on empty folders only ([PIECES.md:9-11](workshop/maps/PIECES.md)). Worktree per session, `claude -w <name>` ([README.md:187-207](README.md)). Doctor warns that uncommitted work may be another session's ([doctorGHM.py:212-219](loadout/doctorGHM.py)). The GithubMaster layout guard forces edits into worktrees ([README.md:206-207](README.md); it refused this note). Presets fix the whole environment at once ([presetGHM.py](loadout/presets/presetGHM.py)). Worktree behavior is proven equal to a checkout ([STACKS.md:30](workshop/bench/STACKS.md)). | PARTIAL. Worktrees are forced (in GithubMaster) or advised and warned about (elsewhere), never created per task. "lanes" (one session, one worktree, one claimed set of folders) was "bred but not built" ([perm handoffs/2026-11-16_1358...md:34](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)). |
| 2 | Cast-iron time blocks [session scope, refusing off-task work, guards] | Space walls: layout guard, dupes guard, rules.base, deny.base, herdr.verbs. rebuild.notice asks before a new package. The gate holds a session back up to 8 times ([check_gate.py:35](loadout/checks/gate/gate.base/check_gate.py)). | GAP for scope. No piece records the session's objective or refuses work outside it. No turn or time budget: `maxTurns` is only listed in research ([1_claude-code-knobs.md:13](workshop/research/2026-11-18_token-savers/1_claude-code-knobs.md)). |
| 3 | Planning: batch, deep work early, buffers [plan-first, batching, usage windows] | One plan file, `ACTIVE.md`; a plan item is done only `[x]` with its test ([seed.py:221-224](loadout/starts/seed/seed.base/seed.py); [skeleton 60-plans](loadout/starts/project/project.base/skeleton/docs/60-plans/ACTIVE.md)). Preset workflows are plans ([lead-helpers.json](loadout/presets/lead-helpers.json): "name the 2 to 5 cards" first). Helpers are run together with `hc wait`, no polling. Max: "You have to run agents in batches or it will just be a mess." ([perm handoffs/2026-11-17...md:69](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)) | PARTIAL. Nothing is plan-first at session start; `ACTIVE.md` is printed only in seed. Nothing handles usage windows, buffers, or scheduling deep work early. Max's batches line is not in [practices](loadout/practices/README.md). |
| 4 | Rituals [SessionStart hooks, fixed startup context, stable cache prefix] | SessionStart hooks: house rules + README + newest handoff ([guard.py:13-16,92-101](loadout/guards/layout/guard.py)); map; root card + `preset.md`; VAULT.md; memory; skills; rtk; doctor; ready. Startup budgets: `STARTUP_BUDGET 9_000`, `CLAUDE_MD_BUDGET 2_400`, and refusing edits that grow startup reading ([guard.py:53-55](loadout/guards/layout/guard.py)). The map is not reprinted on resume or fork ([graph_map.py:18-20](loadout/kits/graphify/graphify.base+map/graph_map.py)). subagents.base gives the same ritual to subagents. | STRONG on content. Weak on a stable prefix: several start texts change every session (rtk's "what it saved", doctor faults, newest memory titles) ([rtk.base install](loadout/kits/rtk/rtk.base/install.py); [doctorGHM.py](loadout/doctorGHM.py)). "briefs" (one budgeted piece that owns all start text) was bred but not built ([2026-11-16 handoff:34](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)). |
| 5 | Embrace boredom [not loading every tool, MCP or skill; quiet hooks] | plugins.lean; skills.base (library not loaded); fractal.rules (path-scoped); trim.pointer; rtk; silent-when-clean hooks (doctor, ready, rule_guard, canvas). The bench counts skill-list tokens per stack: 20 plugins at about 6,442 tokens vs 23 at about 13,773 ([STACKS.md:11-23](workshop/bench/STACKS.md)). | PARTIAL, limited by Max's own rule: token cost is never by itself a reason to switch a plugin off ([plugins.lean](loadout/kits/plugins/plugins.lean/install.py)). GithubMaster itself enables 3 token plugins, and Max re-enabled vercel, expo and frontend-design (commit `4be2354`). |
| 6 | Productive meditation: one problem start to finish, summarize at end [single objective, findings notes] | Every preset ends RESULT / FILES / OPEN ([solo-recall.json](loadout/presets/solo-recall.json) step 5). `fold` keeps a helper to one card. Finding template; distillGHM (at most 12 bullets). | PARTIAL. The end summary is a request in text. No hook checks that it was produced, or saves it. |
| 7 | Become "irresponsible" / say no [deny rules, fewer plugins] | deny.base; GithubMaster's own deny list; rules.base (only Max writes CLAUDE.md); herdr.verbs; prototype (no rules on throwaways); the judge kept out of starts; practices ("Do not over engineer") | STRONG for actions. Weak for accumulation: "no piece has an uninstaller", so a second preset leaves the first one's pieces ([presetGHM.py docstring](loadout/presets/presetGHM.py); [2026-11-16 handoff:35](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)). |
| 8 | Avoid the any-benefit trap; only highest-ROI tools [lean stacks, bench cost] | The bench measures bytes read at start, skill lists, and hook milliseconds per stack ([STACKS.md:7-23](workshop/bench/STACKS.md)). The map kept whole on measured evidence (0.23% of cost) ([graph_map.py:22-31](loadout/kits/graphify/graphify.base+map/graph_map.py)). Mission 2 produced "no third plugin" ([perm handoffs/2026-11-17...md:31-34](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)). "Left, and why" list ([4_what-was-built-from-it.md:19-24](workshop/research/2026-11-18_token-savers/4_what-was-built-from-it.md)). | STRONG as a culture. GAP as a mechanism: "GithubMaster has no piece that measures whether a piece is used" ([SHORTLIST.md:51](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/SHORTLIST.md)). |
| 9 | Shutdown ritual: open items + plan for tomorrow [handoffs, Stop hooks, keeping state through compaction] | Handoff template: Done (verified) / Proof / Not done / Waiting on owner / Next ([templates/handoff.md](loadout/kits/templates/templates.base/templates/handoff.md)). The newest handoff is printed at the next start ([guard.py:13-16](loadout/guards/layout/guard.py)). Gate and rule_guard at Stop. compact.base KEEP. `memory --ask` and the Waiting-on-owner dashboard. The perm handoffs vault. | PARTIAL. No hook makes a session write the handoff. GithubMaster itself "holds no handoffs" (`HANDOFF_DIRS["master"] = ()`) ([guard.py:56](loadout/guards/layout/guard.py)), and "Nothing here is read at session start" ([perm handoffs/VAULT.md:7-8](workshop/vaults/perm%20handoffs/VAULT.md)). |
| 10 | Relax right / deliberate rest [cache time-to-live, not idling, scheduled runs] | cache.keep; "No model or effort switch mid-session" ([solo-recall.json](loadout/presets/solo-recall.json)) | GAP. `promptCacheTtl` and `CLAUDE_CODE_PROMPT_CACHE_TTL` are known ([1_claude-code-knobs.md:41](workshop/research/2026-11-18_token-savers/1_claude-code-knobs.md)) but set by no piece or preset. No idle awareness. No scheduled piece: fractal.obsidian cites "the nightly", which does not exist in the repo ([fractal.obsidian/install.py](loadout/kits/fractal/fractal.obsidian/install.py)). |
| 11 | Attention residue / switching cost [one task per session, /clear, worktree per task, subagents] | solo-recall step 3, "One task, one session ... ask Max to /clear". The map comes back after `/clear` ([graph_map.py:18-20](loadout/kits/graphify/graphify.base+map/graph_map.py)). Helper briefs and folds; deep-read forces haiku; subagents.base. | PARTIAL, as text only. No piece detects a task switch inside a session. The one-task rule exists in one preset only. |
| + | Measurement and scoreboard (4DX lead measures) | benchGHM: pairs, stacks, incidents, worktree, exam. [STACKS.md](workshop/bench/STACKS.md), [INCIDENTS.md](workshop/bench/INCIDENTS.md) (16 of 16 held), [exams.txt](workshop/bench/exams.txt) (one run: 10/10, 3,037,201 tokens, $0.09), checkup (29), [haiku-runs](workshop/research/2026-11-18_token-savers/haiku-runs/) | STRONG for each piece's cost and proof. GAP for a per-session scoreboard: nothing tracks focused output per session, or a trend over time. |

- Haiku runs, computed here from the JSON files: on broad questions, fractal vs plain cost $0.0453 vs $0.0579 (-22%) and 1,236,551 vs 1,693,365 input tokens (-27%), 6 runs each, all correct. On lookups the result was even: $0.0287 vs $0.0283, 5 of 6 correct each. — [haiku_broad_first-wording.json](workshop/research/2026-11-18_token-savers/haiku-runs/haiku_broad_first-wording.json); [haiku_lookup.json](workshop/research/2026-11-18_token-savers/haiku-runs/haiku_lookup.json)

### Inferences
- Newport's strongest levers for deep work (a fixed objective per block, a shutdown ritual that is actually performed, and rest/scheduling) correspond to the three weakest areas here. The repo's guards are mainly "crossing the wall in space" guards, not "in time".
- Principle 9 has its form ready: the handoff template is a near-literal shutdown checklist. What is missing is a Stop or PreCompact trigger that makes the session fill it in.

### Gaps
- No evidence was found of how often sessions really `/clear`, switch tasks, or idle past the cache time-to-live. The transcripts are outside the repo.

## Q3. Concrete gaps and weaknesses, with file evidence

### Takeaway
The biggest gaps:
- no session objective or scope piece;
- no hook that makes a session write its shutdown or handoff;
- no cache time-to-live, idle or schedule handling;
- no meter of which pieces are actually used.

There are also several portability and consistency faults: hard-coded `C:/` paths, a missing vendor library, a "nightly" that does not exist, and research pages outside the layout and only writable via a worktree. Some heavy plugin hooks stay on by Max's choice.

### Cited Findings

**G1. No session objective or scope piece (principles 2, 6, 11)**
- The one-task rule is one line of preset text: "One task, one session: when the task changes, say so and ask Max to /clear." — [loadout/presets/solo-recall.json](loadout/presets/solo-recall.json)
- No piece uses UserPromptSubmit for scope. The only UserPromptSubmit hook is rebuild.notice, which shows refusals. — [rebuild_notice.py docstring](loadout/guards/rebuild/rebuild.notice/rebuild_notice.py)
- The prior lab "L3 triangle: Max's ruling + goal + promise, printed only on change: 314 B a session vs 2,672 every prompt" was never wired. It lives outside the repo, in `C:/SLOPprotocols/FromGithubMaster/hooklab/`. — [MISSION_STATE.md L3 line, around file line 68](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/MISSION_STATE.md)

**G2. No enforced shutdown ritual (principle 9)**
- `check_gate.py` at Stop only runs checks. `compact_keep.py` acts only at PreCompact.
- No SessionEnd, PostCompact or SubagentStop hook exists anywhere in `loadout/`. A grep found these names only in research and handoff notes.
- Handoffs are a template plus a print at the next start. Writing one depends on the session's memory, which conflicts with the README's own principle "A tool that somebody has to remember to run is a tool that is off". — [README.md:161](README.md)
- In GithubMaster itself, handoffs must go to `C:/brain/brain/handoffs` or Temp, or into the perm-handoffs vault, which is never read at start. "a file left in Windows Temp can be deleted by disk cleanup." — [README.md:41-42](README.md); [guard.py:56](loadout/guards/layout/guard.py); [perm handoffs/VAULT.md:7-8](workshop/vaults/perm%20handoffs/VAULT.md)

**G3. Rest and timing are unmanaged (principles 3, 10)**
- Cache reads are 97.41% of all tokens on this PC. In GithubMaster: cache read 987.8M, write 32.8M, output 5.0M. Output is 15.2% of cost. — [FACTS.md:13](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/FACTS.md); [CROSS_BENCH_MISSION_2_DRAFT.md §9.2](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)
- Despite that, no piece sets the cache time-to-live (5m or 1h). — [1_claude-code-knobs.md:41](workshop/research/2026-11-18_token-savers/1_claude-code-knobs.md)
- Nothing warns about idle gaps. `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` is unused. — [1_claude-code-knobs.md:38](workshop/research/2026-11-18_token-savers/1_claude-code-knobs.md)
- "`/loop` and scheduled tasks re-send the whole context on every firing." This is noted but there is no guidance piece for it. — [1_claude-code-knobs.md:49](workshop/research/2026-11-18_token-savers/1_claude-code-knobs.md)
- `fractal.obsidian` says "re-export by hand or from the nightly", and no nightly exists. — [fractal.obsidian/install.py docstring](loadout/kits/fractal/fractal.obsidian/install.py)

**G4. No usage meter, or "rent ledger" (principle 8)**
- "GithubMaster has no piece that measures whether a piece is used." — [SHORTLIST.md:51](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/SHORTLIST.md)
- Child E was restricted to "a report run on command". It was never built: no `rentGHM.py` exists. — [CROSS_BENCH_MISSION_2_DRAFT.md §4 row E](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md); D1 proposed `loadout/stacks/rentGHM.py` ([MISSION_STATE.md, D1 line](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/MISSION_STATE.md))
- Hook cost in seconds is unreliable: transcript `durationMs` "is not the hook's own run time". — [perm handoffs/2026-11-17...md:57-58](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)
- The bench's hook milliseconds are measured in throwaway folders. — [STACKS.md:7](workshop/bench/STACKS.md)

**G5. Distraction load in GithubMaster's own sessions (principle 5)**
- `enabledPlugins`: caveman, tokeneconomizer, token-optimizer; vercel, expo and frontend-design re-enabled. — [.claude/settings.json](.claude/settings.json); commit `4be2354`
- Measured:
  - The skill listing is 7.0–7.6% of context bytes. 15 plugins show 71 entries (15,884 B). Of caveman's 23 entries, 4 were ever invoked. — [SHORTLIST.md:20-21](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/SHORTLIST.md); [FACTS.md:26-27](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/FACTS.md)
  - token-optimizer adds about 1.2 KB per prompt (94 KB in all). — [FACTS.md:20-22](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/FACTS.md)
  - tokeneconomizer's per-tool-call hook takes 1.6–2.3 s median per event. — [mission draft §9.2](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)
- Commit `f5ba510` dropped only tokeneconomizer's start hook ("costs 2.6 s per session start"). The plugin itself stays enabled.
- The listing budget is 0.03, three times the default, by Max's choice. — [mission draft §4 row B](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)

**G6. Startup text near the budget, and variable (principle 4)**
- GithubMaster's own start hooks print 8,106 B, of which the map is 8,022. — [MISSION_STATE.md "Measured so far"](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/MISSION_STATE.md)
- The `knowing` stack reads 9,149 B at start and `full` reads 8,946 B. — [STACKS.md:13,15](workshop/bench/STACKS.md)
- The guard's budget is 9,000. — [guard.py:55](loadout/guards/layout/guard.py)
- Hooklab L7 "startup-diet" (12,339 B down to 4,834 B) was not adopted. Instead the map was kept whole on cost evidence. — [MISSION_STATE.md L7 line](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/MISSION_STATE.md); [graph_map.py:22-25](loadout/kits/graphify/graphify.base+map/graph_map.py)
- No single piece owns the combined start budget across hooks ("briefs" was not built). — [2026-11-16 handoff:34](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)

**G7. Accumulation, with no way to remove (principle 7)**
- "no piece has an uninstaller". — [presetGHM.py docstring](loadout/presets/presetGHM.py)
- "installers only add (no way to remove a piece)". — [2026-11-16 handoff:35](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)

**G8. Worktree friction (principles 1, 11)**
- Any write into GithubMaster's main checkout is refused, research notes included. This session's Write of the research note was refused and told to go through `git worktree add` plus a merge. A read-only research subagent therefore cannot deliver a note to its intended path.
- A worktree session "cannot create a file anywhere in GithubMaster" (2026-11-17), because the base checkout's guard was the one running. — [perm handoffs/2026-11-17...md:86-90](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)
- The later bench says every hook answers the same in a checkout and in a worktree, which suggests this was fixed. — [STACKS.md:30](workshop/bench/STACKS.md); commit `12d0a11`
- tokeneconomizer's tool prune was copied into worktrees with no record of it. — [mission draft §1](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)

**G9. Portability faults**
- The GithubMaster SessionStart doctor runs `C:/GithubMaster/loadout/doctorGHM.py`. — [.claude/settings.json](.claude/settings.json)
- `.mcp.json` points graphify at `C:/Users/Max/AppData/...`. — [.mcp.json](.mcp.json) (in this Linux session the graphify MCP server failed to connect with ENOENT)
- `skills.base` needs `workshop/vendor/skill-libraryGHM`, which is absent in this clone. — [skills.base/install.py docstring](loadout/kits/skills/skills.base/install.py)

**G10. Pieces in no stack, or not benched**
- `herdr.verbs` is marked "not benched yet: run the full bench". — [PIECES.md:19](workshop/maps/PIECES.md)
- In no stack: doctor.base, skills.base, graphify.base+repos, obsidian.base+canvas, fractal.obsidian. — [PIECES.md:12,28,32,35,39](workshop/maps/PIECES.md)

**G11. Research pages land outside the layout**
- The master layout allows a new `.md` only under `workshop/vaults/**`, templates or a skeleton. — [guard.py:79-85](loadout/guards/layout/guard.py)
- Yet `workshop/research/2026-11-18_token-savers/` exists, and this note's target folder too. Even from a worktree, a new page under `workshop/research/` would presumably still be refused as outside the layout (inference, not tested).

**G12. Unverified knowledge base**
- Every insight note has `verified:` empty. The notes are haiku-distilled. One quote is marked "NOT FOUND IN THE" source. — [sources/VAULT.md:11](workshop/vaults/sources/VAULT.md); [second-brain-18-tips.md:14](workshop/vaults/sources/insights/2026-11-16_second-brain-18-tips.md)

**G13. Batching and plan-first not encoded**
- Max's "run agents in batches" exists only in a handoff. — [perm handoffs/2026-11-17...md:69](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)
- `ACTIVE.md` is listed for reading in the seed README only. The project start does not print the plan at session start. — [seed.py:221-225](loadout/starts/seed/seed.base/seed.py)

**Insight notes already in the vault that bear on Deep Work (unverified)**
- "Start a new session for each task, and cut the session once it passes about half its context." — [osmani:15](workshop/vaults/sources/insights/2026-11-16_osmani-five-coding-practices.md)
- "each phase being one logical change that leaves the codebase in a working state." — [osmani:13](workshop/vaults/sources/insights/2026-11-16_osmani-five-coding-practices.md)
- "Don't overload the model with context". — [software-factory:32](workshop/vaults/sources/insights/2026-11-16_software-factory.md)
- Daily cron sweeps. — [software-factory:24](workshop/vaults/sources/insights/2026-11-16_software-factory.md)
- Mine sessions for unfinished items. — [ai-operating-system-tour:14](workshop/vaults/sources/insights/2026-11-16_ai-operating-system-tour.md)
- Weekly compaction of notes. — [ai-operating-system-tour:12](workshop/vaults/sources/insights/2026-11-16_ai-operating-system-tour.md)
- Separate the roadmap from the idea file. — [ai-operating-system-tour:17](workshop/vaults/sources/insights/2026-11-16_ai-operating-system-tour.md)
- "ask the agent what is blocking it". — [theo:24](workshop/vaults/sources/insights/2026-11-16_theo-hill-climbing-long-runs.md)
- A queue for heavy parallel jobs. — [theo:28](workshop/vaults/sources/insights/2026-11-16_theo-hill-climbing-long-runs.md)
- Exit code 2 on hook failure. — [claude-code-workflow-talk:17](workshop/vaults/sources/insights/2026-11-16_claude-code-workflow-talk.md)
- A fresh session reviews each PR. — [claude-code-workflow-talk:21](workshop/vaults/sources/insights/2026-11-16_claude-code-workflow-talk.md)
- Turn a repeated correction into a deterministic check. — [potato:10](workshop/vaults/sources/insights/2026-11-16_potato-slop-into-gold.md)

### Inferences
- G1 + G2 + G13 together are the "deep work block" shape GithubMaster lacks. In the repo's terms they could be: an objective line set at start, kept through compaction by compact.base, checked at Stop against a filled handoff, printed at the next start; with a worktree per lane.
- G3 is the cheapest high-value area: cache reads dominate tokens, and the time-to-live and idle behavior are untouched.
- Any new piece must survive Max's rules. It needs to be silent when clean, with measured cost in the bench, and practice text only if Max puts it there. No new top-level folder, and no plugin switched off for token cost alone.

### Gaps
- Whether a Stop hook can reliably require a filled handoff without trapping sessions in a loop was not checked. The gate's 8-retry limit and rule_guard's "blocks the Stop once" pattern are the precedents ([rule_guard.py docstring](loadout/guards/rules/rules.base/rule_guard.py)).
- I could not see how Max actually uses `/clear` or time-to-live settings at user level. The user settings are outside the repo.

## Q4. What earlier research and handoffs already concluded: built, rejected (and why), still open

### Takeaway
Do not re-propose:
- terse-style or output-style changes (capped at 0.7% of cost);
- hiding plugin skills, or switching plugins off for token cost;
- a loop-guard piece;
- model-written summaries;
- `updatedInput` rewrites;
- vector-database or torch tools.

Already built from research: the fractal cards, `trim.pointer`, `cache.keep`, forced-haiku subagents in `deep-read`, `--budget` on graph queries, and the incidents replay. Open, and never built: "lanes", "briefs", the on-command rent report, the measurement against the Concise style, and hooklab L3/L5/L7.

### Cited Findings

**Built from the 2026-11-18 research** — [4_what-was-built-from-it.md:3-17](workshop/research/2026-11-18_token-savers/4_what-was-built-from-it.md)

| Source finding | Built as |
|---|---|
| aider repo-map | 1,200-byte cards |
| RAPTOR | `fractal.py find` |
| LazyGraphRAG | cards with no model call |
| Letta | root card at start |
| Context-Folding | `fold` |
| context-mode / caveman / observation masking | `trim.pointer` |
| `.claude/rules` with `paths:` | `fractal.rules` |
| PreModelSwitch | `cache.keep` |
| `SUBAGENT_MODEL_FORCE` | deep-read only |
| graphify budget | `--budget 800` (deep-read) and 600 (map) |
| `hc wait` | helper flow |

**Rejected in that research, with reasons** — [4_what-was-built-from-it.md:19-24](workshop/research/2026-11-18_token-savers/4_what-was-built-from-it.md)
- `updatedInput` rewrite: "in auto mode a changed call can be denied, and answering 'allow' would skip Max's ask rules".
- `hc run --label`, and herdr templates "until roles are designed".
- Model-written card summaries: they cost tokens at every rebuild, and Max's `say:` line covers the need.
- ruflo, claude-context and LLMLingua: no token claim, a vector database, and torch plus lossy on code, respectively.

**Mission 2 (tokeneconomizer x caveman), closed 2026-11-18** — [CROSS_BENCH_MISSION_2_DRAFT.md §1, §4, §9.3](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)

| Child | Proposal | Verdict and reason |
|---|---|---|
| — | a third plugin | none produced |
| A | tool-prune floor | RESTRICTED to the existing `toolprune_protect`; given back by Max's word |
| B | hide unused listing entries | DECLINED: no per-skill switch survives an update; listing budget 0.03 is Max's choice |
| C | idle parts start no process | the structure stands, the cost is unmeasured |
| D | custom output style | KILLED: Concise already does it; only a measurement against Concise is owed |
| E | rent ledger | RESTRICTED to an on-command report; not built |
| F | loop guard | KILLED as a new piece: token-optimizer already catches loops without a model |
| G | megacave | stays a hand-called mode |

- Also not taken: microskills and repomap; cavecrew; caveman-compress (it sends file text to a model provider); a learned per-repo shorthand or glossary ("costs context every session and loses to existing word meaning").
- Q6 was closed on its ceiling: "a terse mode could save 0.7% of cost at most". — [perm handoffs/2026-11-17...md:115](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)
- Later, Max nonetheless set `CAVEMAN_DEFAULT_MODE=ultracave` for GithubMaster (commit `c2b2ee9`, 2026-11-19). That is his decision and should not be re-litigated.

**Standing rulings that block certain proposals**
- Token cost alone never switches a plugin off. — [plugins.lean/install.py docstring](loadout/kits/plugins/plugins.lean/install.py)
- GithubMaster holds no handoffs, prompts or session notes ("above all essential to stay concise and clean"). — [2026-11-16 handoff:40](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md); [practices:14](loadout/practices/README.md)
- A new folder is Max's decision. Do not pick numbers or word rules for him. — [2026-11-16 handoff:44-46](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)
- A CLAUDE.md is written only by Max. — [rule_guard.py docstring](loadout/guards/rules/rules.base/rule_guard.py)
- Drafts are not implemented "until I say so after extensive discussion". — [practices:18](loadout/practices/README.md)
- No weak or invented tests: prove things on his real repos. — [practices:16](loadout/practices/README.md)
- A self-imposed rule from the 2026-11-16 session: "every new file uses existing GithubMaster code, stays at 60 lines or fewer, and is proven on his real repos". — [2026-11-16 handoff:57](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)
- Reuse `ask()` in `judge_check.py` for any small-model call: "do not write another". — [2026-11-16 handoff:56](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)
- `general-purpose` subagents are denied in Max's user settings; `lean-worker` is the substitute. — [2026-11-16 handoff:55](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)

**Recommended on 2026-11-16 and since built**
- The incidents kind became `bench --incidents`. — [INCIDENTS.md](workshop/bench/INCIDENTS.md)
- deny.base now asks before every commit. — [deny.base docstring](loadout/kits/deny/deny.base/install.py)
- Source: [2026-11-16 handoff:26-27](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md)

**Still open, never built**
- "briefs": "one budgeted piece owns what a session reads at start".
- "lanes": "one session, one worktree, one claimed set of folders".
- Both from [2026-11-16 handoff:34](workshop/vaults/perm%20handoffs/2026-11-16_1358_4be5ac58_githubmaster-stacks-and-rebuild-checks.md).
- Hooklab L1–L8, kept outside the repo and not wired — [MISSION_STATE.md, "PRIOR WORK FOUND"](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/MISSION_STATE.md):
  - L3, a goal/ruling "triangle" printed only on change;
  - L4, subagent pointer: -79% if no subagent reads the file;
  - L5, a per-hook cost meter;
  - L6, a worktree-root bug;
  - L7, startup diet;
  - L8, context tax: tool results 33.4%, skill listing 7.6%.
- "the seven design goals for 'storing meaning'" are still Max's to answer. — [perm handoffs/2026-11-17...md:128](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md)
- The owed measurement of terse modes against Concise. — [SHORTLIST.md D](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/SHORTLIST.md); [mission draft §4 row D](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)

**Where context actually goes (baseline for any Deep Work claim)**
- GithubMaster sessions: tool results 50.7% (Read 26%, Bash 19%), hook and system-reminder text 22.4%, assistant tool calls 18.7%, user text 4.0%, assistant prose 1.4%. — [FACTS.md:15-17](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/FACTS.md)
- One request: system text 33,479 B; tools 56,744–66,191 B. — [mission draft §9.2](workshop/vaults/perm%20handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/CROSS_BENCH_MISSION_2_DRAFT.md)

### Inferences
- Deep Work proposals that fit the open items without repeating rejected ones:
  - "lanes" (principles 1, 2, 11);
  - "briefs" with L3's print-only-on-change goal line (principle 4);
  - a Stop or PreCompact shutdown that fills the existing handoff template (principle 9);
  - a cache time-to-live / idle preset env (principle 10);
  - the on-command usage report (principle 8, child E).
- Each would be a `loadout/<kind>/<thing>/<thing>.<variant>/` piece, benched for start bytes and hook milliseconds.
- Proposals about reply style, plugin pruning or loop detection would collide with closed verdicts and should be avoided.

### Gaps
- Hooklab (`C:/SLOPprotocols/FromGithubMaster/hooklab/`) and `C:/brain/brain/handoffs/` are outside this repo and were not readable. Their L-numbered results come second-hand from MISSION_STATE.md.
- I read in full only the newest handoff's main note, `SHORTLIST.md`, `FACTS.md` (head), the outline and key lines of `MISSION_STATE.md`, and sections 1, 4 and 9 of the mission draft. The 40-odd agent reports (`H*`, `S*`, `X*`, `K*`, `D*`) were not read individually.
