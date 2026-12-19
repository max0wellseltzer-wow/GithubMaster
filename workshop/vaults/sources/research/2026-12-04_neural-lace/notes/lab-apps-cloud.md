# Ground note: lab, apps, cloud-environment, install, loadout tools (outside loadout/kits)

Reader: lab-apps-cloud. Read-only on GithubMaster. Nothing run except read-only listings. No bench exam, no tokens spent.
Docs mirror: no separate docs mirror was found under /home/user (ls showed GithubMaster, assay, autotrade.2, brain,
maestro-companions, science-personas, skill-maestro). The Q| quotes below are taken from GithubMaster's own README and
script files at their absolute paths. Not read: loadout/renameGHM.py, loadout/mergeGHM.py, loadout/presets/presetGHM.py
internals, install/install.sh, install/install.ps1, the lab's hidden/ test (kept out on purpose), apps/ui/js, apps/vscode/src,
apps/desktop/src-tauri. Anything about them below is NOT IN CONTEXT.

## What exists

| name | what model work it replaces or avoids | Claude Code event or command it runs on | mechanism in one line | measured effect (source) | evidence |
|---|---|---|---|---|---|
| `ghm` (ghmGHM.py) | the model choosing and typing the right tool and flags | `ghm <cmd>` on the shell; `ghm api <name>` as JSON for apps | one dispatch table; each command is a subprocess call to a tool under home() | not measured | <repo>/loadout/ghmGHM.py:4, <repo>/loadout/ghmGHM.py:138-150 |
| `ghm run bench/lab/flow` | the model building a test rig by hand | `ghm run lab <trials.txt>`; refused in an installed package | runs workshop/ programs only when a clone is present | not measured | <repo>/loadout/ghmGHM.py:24-25, <repo>/loadout/ghmGHM.py:837-842 |
| `labGHM.py` (workshop/lab) | the model judging by eye whether a change holds on another repo | `ghm run lab <file>`, or `python workshop/lab/labGHM.py <trials.txt>` in a clone | each trial line: subject, probe, want; copies a throwaway subject; exit 0 all held, 1 any open, 2 file missing | githubmaster.md: 14 of 15 held, the open one a real fault (trials/githubmaster.md:5, :23); stacks.md: 22 of 22 held (trials/stacks.md:5); contest.md: 6 of 6 held (trials/contest.md:5); tools-on-any-repo.md: 4 of 4 held (trials/tools-on-any-repo.md:5) | <repo>/workshop/lab/labGHM.py:204, <repo>/workshop/lab/labGHM.py:212, <repo>/workshop/lab/labGHM.py:217, <repo>/workshop/lab/labGHM.py:230 |
| lab probe `run` | a model running a command and reading its output | a trial line `run: <shell>` | shell in a copy, sees exit, out, ms, bytes, files changed; 600 s limit (LAB_TIMEOUT) | not measured | <repo>/workshop/lab/probes/run.py:14-15, <repo>/workshop/lab/probes/run.py:31 |
| lab probe `docs` | a model rereading every .md to check commands exist | a trial line `docs: <glob>` | runs docs.commands problems() on each committed .md (checks that named scripts exist) | tools-on-any-repo.md: "0 problems in 4 .md files" on markupsafe; githubmaster.md found one open docs fault (.claude/preset.md) | <repo>/workshop/lab/probes/docs.py:17, <repo>/workshop/lab/trials/githubmaster.md:23 |
| lab probe `claude` | the model guessing what a real session does with a tool call | a trial line `claude: <Tool> <args>` | one tool call by a real session through benchGHM.replay; SPENDS TOKENS | not measured here (never run) | <repo>/workshop/lab/probes/claude.py:14 |
| lab probe `task` | (measurement of a whole session) | a trial line `task: <work>` | a real session via benchGHM.exam_ask on a subject; sees cost, tokens, turns, tool_calls, seconds; LAB_MODEL default haiku; SPENDS TOKENS | contest.md: markupsafe strip_and_escape, cost per stack plain 0.0208, lean 0.0144, quality 0.0257 USD, one run each, all pass the hidden test (trials/contest.md:9, :11, :13) | <repo>/workshop/lab/probes/task.py:9, <repo>/workshop/lab/probes/task.py:17, <repo>/workshop/lab/probes/task.py:24 |
| `usageGHM.py` | the model estimating its own spend (METR is cited in the docstring as why this exists) | `ghm usage <repo> [--week]`; `/githubmaster:usage` (apps/claude-plugin) | reads ~/.claude/projects/<encoded repo path>/<session>.jsonl plus subagents; one row per session or week; no hook, no model | not measured (it is the measurement); no dollar figure anywhere in the file | <repo>/loadout/usageGHM.py:1-18, <repo>/loadout/usageGHM.py:57-59 |
| `scoreGHM.py` | the model judging whether a habit is taking hold | `python scoreGHM.py <repo> [--weeks N]` | per week: sessions, one-goal %, stub %, said-what-is-left %, cold resumes; all numbers come from usageGHM.py | not measured | <repo>/loadout/scoreGHM.py:1-25 |
| `doctorGHM.py` | the model checking whether hooks are present, current, running | `python doctorGHM.py <repo>`; SessionStart `--start` (silent when fine, never exit 1) | diffs hook files against GithubMaster's copies, checks settings for missing or twin-run hooks; --start also rewrites stale copies and removes settings.local twins | lab stacks.md: each stack's doctor "ALIVE: 0 faults" (trials/stacks.md:5) | <repo>/loadout/doctorGHM.py:1-5 |
| `readyGHM.py` | the model finding that rtk, graphify, uv are missing and typing install commands | `ghm ready [--install-tools]`; SessionStart `--start` | checks PROGRAMS table; --start prints a systemMessage banner plus additionalContext telling the model to say so; empty output when ready | not measured | <repo>/loadout/readyGHM.py:5, <repo>/loadout/readyGHM.py:236-239 |
| `applyGHM.py` | hand-wiring a stack of hooks, settings, files | `python applyGHM.py <repo> <stack> [--plan] [--with] [--without]`; `ghm apply` | installs pieces in order via each piece's install.py; records choices in config/stack.txt; --plan installs nothing | not measured | <repo>/loadout/applyGHM.py:1-14 |
| `mirrorGHM.py` | the model explaining what hooks run and when | `python loadout/mirrorGHM.py explain <repo>`; also unapply, adopt, diff, badge, card, catalog | reflects an applied workspace back into plain words and JSON; only `unapply --yes` writes | not measured | <repo>/loadout/mirrorGHM.py:1-16 |
| `blessGHM.py` | the model re-deciding its own defaults | `python blessGHM.py [repo] [--apply]` | each blessing HELD or MISSING with a receipt; --apply repairs what it can; kinds ON, KEPT-OFF, KEPT-ON, HEALTH | not measured | <repo>/loadout/blessGHM.py:1-17 |
| `pushcheckGHM.py` | the model remembering to check pushed commits for a retired address | `.githooks/pre-push` runs it with git's pre-push lines | hashes every email-shaped string in pushed commits (not the whole history) against SHA-256 RETIRED set | not measured | <repo>/loadout/pushcheckGHM.py:1-13, <repo>/loadout/pushcheckGHM.py:22 |
| `cloudGHM.py` | the model doing a cloud container's setup by hand each session | the environment's setup script (one line, live in v003) | steps: tools (graphify via uv, rtk via cargo if missing), caveman plugins off at user level, git hooksPath, preset, graphify MCP, untwin, receipt .git/cloudGHM.json | not measured | <repo>/loadout/cloudGHM.py:1-36, <repo>/loadout/cloudGHM.py:95-107, <repo>/loadout/cloudGHM.py:130-144 |
| `install/cloud-setup.sh` | same job as cloudGHM.py, different path (the documented one) | paste-into-setup-script one-liner per install/README.md | installs ghm via install.sh, then per repo `ghm track`, `ghm preset apply --local`, `ghm ready --install-tools`; always exit 0 | not measured; NOT the script the live environment runs (see Limits) | <repo>/install/cloud-setup.sh:29-31, <repo>/install/cloud-setup.sh:34-47 |
| `cloud-environment/record.py` | the model keeping its own version history of cloud env and scheduled tasks | `python cloud-environment/record.py env` (or `tasks`) `<folder> <saved.json> --who --why` | renders files, diffs to newest version folder, writes vNNN only on change; MOVING fields excluded | not measured | <repo>/cloud-environment/record.py:1-15, <repo>/cloud-environment/record.py:32, <repo>/cloud-environment/record.py:60 |
| `starts/seed` (seed.py) | the model writing a fresh repo skeleton and its guard | `python seed.py C:/<folder> --purpose "..."` | one file copies rule_guard.py in; refuses non-empty folder; runs repo's tools/check.py; never commits | README claim "18 behaviours" in --selftest (not run here) | <repo>/loadout/starts/seed/seed.base/README.md:24 |
| `starts/project` (new_project.py) | the model laying out a project with docs folders, tests, plants | `python new_project.py C:/<folder> --purpose "..."` | copies skeleton/ with placeholder substitution, applies `project` stack, git init, no commit | not measured | <repo>/loadout/starts/project/project.base/README.md |
| `starts/prototype` | scaffolding a prototype | `python prototype.py ...` | not read in detail | NOT IN CONTEXT | <repo>/loadout/starts/prototype/prototype.base/prototype.py |
| `loadout/plugins` (pluginGHM.py build; run.sh; ghm-lean, ghm-guard, ghm-find, ghm-guide) | many hand-wired hooks in each repo | `/plugin install <name>@githubmaster`; hooks run GithubMaster's own files in place | a plugin = pieces.txt of pieces whose installers add only hooks; build drops the rest and prints why | not measured; claim: a hook adds text only when it has something to say | <repo>/loadout/plugins/README.md, <repo>/apps/README.md:10 |
| `ghm-find` plugin | a reread, a search asked twice, a file read whole | hooks: reads.once, reads.search, reads.outline, recall.again, memory.errors, coupling.git, recent.files | finds answers already seen (kits/find/*) | not measured | <repo>/loadout/plugins/ghm-find/pieces.txt |
| `ghm-lean` plugin | shorter output, rereads, cold cache, a test turn | hooks incl. trim.pointer, trim.predict, packet.state, compact.window, cache.keep, tests.autotest, claims.files, sweep.pycache | savers and orbit checks, each piece's own file | not measured | <repo>/loadout/plugins/ghm-lean/pieces.txt |
| `caveman` plugin (apps/caveman-plugin) | the model's reply style (short, full steps when Max must act) | SessionStart `--start`, UserPromptSubmit `--prompt`, subagent `--sub` in hooks/cave.py | injects one ruleset; /caveman: switches | MEASURED LOSS: median $0.200 per session vs lean-long $0.164 (+22%), must-say 53/66 vs 61/66 (apps/caveman-plugin/README.md:13-15) | <repo>/apps/caveman-plugin/README.md:13-15 |
| `apps/claude-plugin` | the model needing to know ghm's commands | slash commands /githubmaster:* and a SessionStart start check | commands are thin wrappers over ghm | not measured | <repo>/apps/claude-plugin/README.md:15-27 |
| `apps/ui` and `ghm serve` | the human reading the health table | browser / PWA over `ghm api <name>` JSON | plain JS, no build; token in localStorage | not measured | <repo>/apps/ui/README.md:1-10 |
| `apps/desktop` (Tauri) | the human noticing a workspace broke or a session spent too much | tray, background poll | every poll_minutes (default 10) runs `ghm api status` and `ghm api usage`; notifies on healthy-to-faulty and on session over token_alert (2,000,000) | not measured | <repo>/apps/desktop/README.md:46 |
| `apps/vscode` | the human checking health in the editor | status bar, doctor on save, usage view | shells out to ghm (githubmaster.command setting) | not measured | <repo>/apps/vscode/README.md |
| `loadout/README.md` programs table | the model looking up which install command fits which OS | `ghm ready`, `--install-tools` | one table of programs, needed-by pieces, install command per OS | not measured | <repo>/loadout/README.md:4-6 |

## Mechanisms worth copying

1. SessionStart hook written by code, path-stable across clones. The command is
   `python -B "$CLAUDE_PROJECT_DIR/<path>" --start "$CLAUDE_PROJECT_DIR"`, inside the repo; outside it the absolute path is used.
   A stale copy of the same tool at another path is rewritten in place, never moved, so hook order is kept.
   Evidence: <repo>/loadout/settings_merge.py:206-215 (start_hook); the docstring of doctorGHM.py:4-5
   says the --start form is "silent when nothing is wrong, never exit 1".

2. Silent-when-fine hook output. readyGHM --start prints nothing while all is ready, and when a gap exists it emits JSON with
   `systemMessage` (the owner sees the banner) and `hookSpecificOutput.additionalContext` (the model is told to say so).
   Output is zero bytes in the common case, so the hook costs no context then.
   Evidence: <repo>/loadout/readyGHM.py:5, <repo>/loadout/readyGHM.py:15, <repo>/loadout/readyGHM.py:236-239.

3. Receipt for setup that ran outside the session. cloudGHM writes .git/cloudGHM.json (RECEIPT name, line 51) with the preset
   and every FAILED step. doctorGHM --start reads it at each cloud session start and reports: no receipt (setup never ran),
   a preset other than preset.txt's, or a failed step. A setup script that fails must still exit 0.
   Evidence: <repo>/loadout/cloudGHM.py:51, <repo>/loadout/cloudGHM.py:130-137, <repo>/loadout/cloudGHM.py:167,
   <repo>/loadout/cloudGHM.py:31-32 (receipt read by doctor).

4. Preset never guessed. cloudGHM: a preset name with no preset file is told loudly and the fallback lean-long is applied,
   never a folder guessed. Evidence: <repo>/loadout/cloudGHM.py:24, <repo>/loadout/cloudGHM.py:50 (FALLBACK = "lean-long").

5. Lab trial grammar (a plain text file is the whole test suite). Evidence for the copy rule:
Q| <repo>/workshop/lab/README.md | trial file is done to a throwaway copy, and the lab writes a generated report next to the trial file
   Grammar:
   `subject | probe | want | note`; subject `repo:<spec>` or `stack:<name> on <repo>` or `claude:<stack>` or `bench:project alone`;
   probe `run:`, `docs:`, `claude:`, `task:`; want judges joined by `;`: `exit N`, `exit not N`, `has <regex>`, `lacks <regex>`,
   `under ms N` (also `under cost X`), `changed none` or `changed <glob>`, `is <word>`, `times N`. Escapes: `\|`, `\;`.
   Lines sharing a subject share one copy in file order (later lines build on earlier ones).
   Grammar and judge set: <repo>/workshop/lab/README.md:17-41, <repo>/workshop/lab/judges/changed.py:1-10.

6. Hidden test for contests. contest.txt runs a task by a real session, then a hidden test that lives outside every copy
   (workshop/lab/hidden/) runs on what was left. Evidence:
Q| <repo>/workshop/lab/README.md | The test is in `hidden/`, outside every copy, so no session could
   Mechanism: <repo>/workshop/lab/README.md:85-87, <repo>/workshop/lab/probes/task.py:1-9.

7. Cost from the transcript, not from the model. usageGHM counts one call per message.id (the last line wins). Per call:
   weight_write = 1.25 * (5-minute cache writes) + 2.0 * (1-hour cache writes); weight_read = 0.1 * cache reads, or 0.05 if the
   model id contains "5-5". Cold call = a call after a gap longer than the cache's life (3600 s if the previous call wrote
   1-hour cache, else 300 s) that wrote at least FLOOR = 20,000 tokens. Evidence: <repo>/loadout/usageGHM.py:51-53,
   <repo>/loadout/usageGHM.py:100-107, <repo>/loadout/usageGHM.py:133-134, <repo>/loadout/usageGHM.py:135-140.

8. Where transcripts are: ~/.claude/projects/<repo path with every non-alnum char as '-'>/<session>.jsonl, plus git worktrees,
   plus <session>/subagents/*.jsonl; CLAUDE_CONFIG_DIR moves the root. Evidence: <repo>/loadout/usageGHM.py:15-17, <repo>/loadout/usageGHM.py:57-65.

9. Shutdown stub detection by file name: `ghm-shutdown/*_*.md` in the git common dir and worktrees; the session id is the first
   8 chars after the underscore. Evidence: <repo>/loadout/usageGHM.py:67-73.

10. record.py: write a new version only when the rendered files differ from the newest version folder; never edit old
    versions; MOVING fields (next_run_at, updated_at, last_run, last_fired_at, api_token_hint) are excluded so they do not
    create a version. Evidence: <repo>/cloud-environment/record.py:1-15, <repo>/cloud-environment/record.py:59-60.

11. pushcheck: only the commits the remote does not have yet are checked; retired addresses are stored as SHA-256 only.
    Evidence: <repo>/loadout/pushcheckGHM.py:1-13, <repo>/loadout/pushcheckGHM.py:22.

12. Bench-proof pattern: blessGHM's rule "a blessing without a receipt is not added here" (receipt = a bench row).
    Evidence: <repo>/loadout/blessGHM.py:13-17.

13. Plugin build drops pieces whose installers add more than hooks (no deny rules, env, settings files). Evidence:
Q| <repo>/loadout/plugins/README.md | Each folder here is one plugin. Its hooks run the pieces
   Also <repo>/loadout/plugins/ghm-lean/pieces.txt:1-4 (rule: only hooks-only pieces).

14. Skill cost is stated per file: each skill in a plugin costs about 50 tokens in every session, so ghm-lean ships zero
    skills. Evidence:
Q| <repo>/loadout/plugins/ghm-lean/skills.txt | None: each skill in a plugin costs ~50 tokens in every session
   (the ~50 figure is the file's own claim, not measured here).

## Limits and traps

1. The usage numbers are token weights, not dollars. usageGHM has no price constant (grep for price/cost finds only docstring
   text: "cost" appears only in the w% description at <repo>/loadout/usageGHM.py:26 and in the scoreboard wording at :228). The only dollar figure in the probes is the lab's task probe
   (list price in bench.exam_ask; <repo>/workshop/lab/probes/task.py:24-26).
2. "hooks" and "results" columns are character counts (len of a str), not bytes or tokens. The printed "k" suffix plus "B"
   (e.g. "12kB") means 12,000 characters. Evidence: <repo>/loadout/usageGHM.py:152, <repo>/loadout/usageGHM.py:160, <repo>/loadout/usageGHM.py:176-177.
   Trap: the docstring (usageGHM.py:32) says "kilobytes".
3. The read multiplier test is a substring test on the model id: `"5-5" in model` (usageGHM.py:134). Any model id without that
   substring gets 0.1 silently. The write multipliers come from the transcript's cache_creation split (ephemeral_1h); if the
   split is missing, all writes are priced at 1.25.
4. Lines of a transcript that cannot be parsed are skipped and counted, never guessed (usageGHM.py:15-18 says the format is
   Claude Code's own and can change); the count is printed at the end of a run.
5. usageGHM reads only transcripts on this machine under ~/.claude. NOT IN CONTEXT: whether a cloud session's transcripts ever
   reach a PC; the lab's own usage numbers come from bench rows, not from usageGHM.
6. The caveman plugin is measured as a loss (+22% median cost, lower must-say score). It is still shipped. Do not rebuild it
   without new evidence (apps/caveman-plugin/README.md:13-15). Evidence:
Q| <repo>/apps/caveman-plugin/README.md | median $0.200 per session against lean-long
Q| <repo>/apps/caveman-plugin/README.md | must-say 53/66 against 61/66; the three steps questions 14/18 against 18/18.
7. Lab contest numbers are n=1 per stack (one session each, contest.md:9-13). Differences of 0.0144 vs 0.0257 USD on one run
   are not evidence of a difference. The lab's `times N` want exists but contest.txt does not use it.
8. Lab probes `claude` and `task` spend real tokens. Do not run them to check a design; `run`, `docs` and `judges` are free.
9. A hung lab command is a failed line, not a hung lab: `run` kills it after LAB_TIMEOUT seconds, default 600
   (<repo>/workshop/lab/probes/run.py:15, :31).
10. The live cloud environment does NOT run install/cloud-setup.sh. Evidence: the GithubMaster-research setup script v003
    is one line that runs `loadout/cloudGHM.py` (cloud-environment/GithubMaster-research/versions/v003_2026-12-03/setup-script.sh:5).
    The changelog says so:
Q| <repo>/cloud-environment/GithubMaster-research/CHANGELOG.md | setup script now one line running loadout/cloudGHM.py; new variable CONSOLE_API_KEY
    install/README.md still documents the older paste of cloud-setup.sh:
Q| <repo>/install/README.md | For each repository in the session it: installs `ghm`, tracks the repository, applies its preset
    Two cloud paths, one drifted.
11. The setup line is guarded by `if [ -f GithubMaster/loadout/cloudGHM.py ]` (setup-script.sh:5). If the repo is not cloned
    as GithubMaster/ the step is skipped silently and the script exits 0. Only the receipt (absent) reveals it, and only
    doctorGHM --start reads it.
12. cloudGHM.py says it must not move or rename: the environment's one line is the only path that lives outside git
    (cloudGHM.py:33-36). Changing the file path needs a matching edit in the environment within the hour.
13. cloud-setup.sh's own header says "Paste the three lines below", but install/README.md gives one line. Doc drift, both
    pointers to the same script path (install/cloud-setup.sh:4-9).
14. Environment variables are recorded by name only; values are never written (cloud-environment/README.md rule 3). A
    secret must go through request_credential, not an env var (not in this folder; NOT IN CONTEXT beyond the README).
15. `ghm run lab|bench|flow` works only in a clone. The installed package refuses with "REFUSED" (ghmGHM.py:841).
16. Lab docs probe: the open fault found by the lab (docs: .claude/preset.md "has ^0 problems in 1") is still open in the
    committed report, so the githubmaster trial exits 1 on it. Evidence:
Q| <repo>/workshop/lab/trials/githubmaster.md | 2026-11-30, found by this lab: sure-quality step 6 names brain/skill-library/librarian/find.p
17. Plugin skills cost a fixed amount per session each (~50 tokens claimed in ghm-lean/skills.txt); the lab does not measure it.
18. A lab trial line with fewer than three fields, no want, `times` with nothing to judge, or an unknown plug-in name is
    reported as an OPEN line, and later lines still run. Evidence:
Q| <repo>/workshop/lab/README.md | each one is reported as an open line, and the lines after it still run.
19. `apps` and `ghm` never do GithubMaster's work themselves (apps/README.md:3-4). Evidence:
Q| <repo>/apps/README.md | Every app here runs the same `ghm` command (`loadout/ghmGHM.py`); none does
20. Cloud environment visibility: only the environment a session runs in shows its setup script and variable names.
    Evidence:
Q| <repo>/cloud-environment/README.md | Only the environment a session runs in shows its setup script and variable names; the others record network only.

## Gaps for the lace

Each gap is model work that no code does yet, with an idea of how code could take it.

1. Pre-session cost estimate. usageGHM only reports after the fact. Idea: a SessionStart hook that reads the last N rows of
   the same repo's usage (calls, write, read, cold) and prints one line "last 10 sessions here: median 1.2M read tokens" so the
   model does not estimate it. Input: the usageGHM row fields; no model.
2. Cold-resume warning before the gap. cache.keep exists in ghm-lean (kits/limit/cache/cache.keep) but this reader did not read
   what it prints: NOT IN CONTEXT. Idea: a Stop hook that writes the time of the last call so the next SessionStart can say
   "last call 6 min ago: cache cold, the next call rewrites N tokens" using the same FLOOR 20,000 rule.
3. Per-turn context bytes. usageGHM measures hook output and tool results in characters only. Idea: convert to tokens with a
   fixed ratio per file type and show the top 3 tool results by size for the session so the model does not reread them.
4. Lab result to model: when a lab line opens, the report says only "open". Idea: the lab writes the exact judge that
   failed and the saw value into a one-line fix hint (e.g. `docs.commands` already names the missing script).
5. Preset choice. cloudGHM falls back to lean-long when a preset name is unknown, which the model never picks. No code chooses
   a preset from the task text. Idea: a small table from task keywords to preset name, checked by the receipt.
6. Contest n=1 problem. Each contest line runs one session. Idea: run `times 3` on the task probe only when a difference is
   under 2x, and report the mean and spread, so a stack choice is not made on one run.
7. Caveman reply style: measured as a loss, but no code switches it on or off per task. Idea: a UserPromptSubmit hook that
   turns the ruleset off for a plan or a code-only turn, measured with the lab's `task` probe.
8. Drift check between install/cloud-setup.sh and the live setup script. Nothing compares them. Idea: a lab trial line that
   reads the environment's setup-script copy in cloud-environment/ and the install doc and reports the difference.
9. Unpriced usage. No dollar figure in usageGHM. Idea: a price table keyed by model id (the "5-5" test is already the model
   split), in one file, and the scoreboard prints dollars per week.
10. Hook text cost. ghm-lean hooks add text only when they have something to say (apps/README.md:10), but no measurement
    shows the per-session bytes of silent hooks. Idea: the usage row already has the `hooks` column; compare sessions with
    and without ghm-lean on the same repo.
11. Open lab faults are not turned into work. The one open line (.claude/preset.md) sits in the report only. Idea: docs.commands
    prints a one-line fix (the script name it cannot find and the nearest existing one) into the lab report.
12. The cloud receipt is read at session start, but nothing checks that the environment's setup line still points at cloudGHM.py.
    Idea: doctorGHM --start compares the receipt's file path with the cloud-environment/GithubMaster-research newest setup-script.sh.

## Notes on what I did

- Read: workshop/lab (README, probes x4, judges x6 names and changed.py, subjects claude.py, trials/*.md reports), apps READMEs
  (apps/README, caveman, claude-plugin, desktop, ui, vscode), cloud-environment (README, record.py head, file list,
  GithubMaster-research v003 setup script and changelog), install (README, cloud-setup.sh), loadout (README, ghmGHM docstring,
  usageGHM docstring and session_row, scoreGHM docstring, doctorGHM and readyGHM and cloudGHM docstrings, applyGHM,
  mirrorGHM, blessGHM, pushcheckGHM docstrings, plugins/README and pieces.txt files, starts READMEs).
- Commands run: read-only ls, cat, sed, grep, awk. No install, no bench exam, no test run, no git write.
- This note is the only file written.
