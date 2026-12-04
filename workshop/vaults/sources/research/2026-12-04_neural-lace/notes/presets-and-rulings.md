# Ground note: presets and rulings (lace designer input)

Read-only pass over loadout/practices, loadout/presets, .claude/agents, .claude/preset.md, workshop/build (forgeGHM,
makeGHM, listings only), workshop/vaults/rules and proposals, and config/. Nothing was run that spends tokens.
Counts below were taken by command. Quotes marked Q are checked against their file.

Counts found: `loadout/presets/use/` holds 10 presets, not 12. The 11th known preset is `ultra-cloud`, which sits in
`loadout/presets/archive/use/` (archived 2026-11-29). The other archived use-preset is `lean-talk`. The "12" in the
brief is NOT IN CONTEXT; this note lists what exists.

## What exists

| Name | Replaces or avoids | Event or command | Mechanism (one line) | Measured effect (source) | Evidence |
|---|---|---|---|---|---|
| preset `sure-quality` (default since 2026-11-29) | model deciding its own working style | preset env + settings + `workflow` text shown at start | lean-long plus five quality lines, 41 pieces | series 2026-11-30: right per dollar 7-17% worse than lean-long, no gain in rightness; 1-run cells are not proof | <repo>/loadout/presets/use/sure-quality.json:3, :108 |
| preset `lean-long` | long-run token waste | start steps + env + pieces | 18 pieces; /clear resumes from a code-written packet | judged/measured lines, see rows below | <repo>/loadout/presets/use/lean-long.json:4-23, :43-77 |
| preset `lean-short` | prompt-cache rebuilds when nobody pauses | cache TTL 5m, otherwise lean-long | copy of lean-long with only the cache changed (lint enforces this) | on long task 27% cheaper than lean-long ($0.563-0.580 vs $0.715-0.872) | lean-long.json:49; presetGHM.py:371-381 |
| preset `x-apex` (experiments/x) | subagent reading and editing by the main model | env + deny list + 4-line workflow | helpers apex-reader and apex-worker, terse output, one grep turn, one read turn | 4/4 RIGHT, mean $0.167 on the wide task, -65% vs bare (sonnet) | <repo>/loadout/presets/experiments/x/x-apex.json:3 |
| preset `lean-bone`, `lean-skeleton` | built-in coding instructions | output style swapped | Skeleton output style on lean-long | "not measured" in these files beyond the stated arms | use/lean-bone.json:3; use/lean-skeleton.json:3 |
| preset `lean-deep` | big whole reads, memory, generated folders | pieces under test | outline for big reads, fenced folders | "Kept only if its arms beat lean-long" (not yet kept) | use/lean-deep.json:3 |
| preset `lean-lang` | Max's saving languages as skills | pieces (sutra, braid, longrun, ...) | languages as pieces and stacks | not read in full here | use/lean-lang.json:3 |
| preset `deep-read` | breadth-first corpus answers | pieces | cards breadth first, depth by helper | not measured in this file | use/deep-read.json:3 |
| preset `solo-recall`, `ship-guarded` | a session's cost | pieces | cheapest whole setup; every guard plus the gate | not measured here | use/solo-recall.json:3; use/ship-guarded.json:3 |
| helper `apex-reader` (.claude/agents) | main model doing reads | Agent subagent, model haiku | one Grep turn, one Read turn (offset/limit <=80), returns RESULT line | in lean-long.json:52: lean-reader 5/5 right, median 3,515 units vs general-purpose 22,708 (-85%, haiku) | <repo>/.claude/agents/apex-reader.md:5, :7-12 |
| helper `apex-worker` | main model doing edits | Agent subagent, model sonnet | all edits in one turn, check once, change only named files | not measured in this file | <repo>/.claude/agents/apex-worker.md:5, :7-12 |
| helper `lean-reader`, `lean-worker` | the big start of a general helper | Agent subagent, no MCP/web tools | small tool list at start | same -85% row above | <repo>/.claude/agents/lean-reader.md:4 |
| piece `subagents.base` | a subagent starting blind | SubagentStart hook | tells a subagent what the parent session was told, up to 4,000 bytes | "every subagent pays up to 4,000 bytes" (judged, not measured) | <repo>/loadout/presets/use/lean-long.json:46; <repo>/loadout/kits/limit/subagents/subagents.base (docstring line 1-2) |
| piece `packet.state` | re-reading after /clear | Stop and SessionStart hooks | writes the work-state packet at each reply end; prints it back after /clear | not measured in this pass | <repo>/loadout/kits/remember/packet/packet.state (docstring lines 1-4) |
| piece `cache.keep` | a model switch that wastes a warm cache | PreModelSwitch hook | asks Max before a switch that drops the cache | not measured in this pass | <repo>/loadout/kits/limit/cache/cache.keep (docstring lines 1-4) |
| piece `trim.pointer` | long shell output in context | PostToolUse for Bash and PowerShell | head and tail kept, full output to a file, path given | not measured in this pass | <repo>/loadout/kits/shrink/trim/trim.pointer (docstring lines 1-4) |
| piece `compact.indra` | lost detail after compaction | PreCompact hook | the summary is written as an indra memory | +19% median cost without it (REPAY task, 4 vs 3 runs) | lean-long.json:76 |
| piece `compact.base` | a summary that forgets rulings | PreCompact hook | summary told what to keep | judged, not measured | lean-long.json:45 |
| piece `fractal.rules` | reading a folder to learn it | first touch of a folder (rule file written to .claude/rules) | a folder's card arrives by itself | not measured in this pass | <repo>/loadout/kits/find/fractal/fractal.rules (docstring lines 1-4) |
| piece `deny.base` | secrets read, history rewritten, work thrown away | permission deny and ask rules | DENY list of 26 patterns, plus three ask rules | not a cost piece | loadout/kits/limit/deny/deny.base/install.py:18-29 |
| piece `run.lean` | a sub-task costing a full session | leanp.py, headless run | `python .claude/bin/leanp.py "task"` (Bash, haiku) or `--read` | not measured in this pass | lean-long.json:22; <repo>/loadout/kits/limit/run/run.lean (docstring line 4-5) |
| piece `subagents.lean` | a helper with a big tool start | config | helper with a small tool list | -85% (see apex-reader row) | lean-long.json:52 |
| Stop hook `check_gate` (gate.base) | finishing with a failing check | Stop hook | runs the checks, sends the session back; LIMIT = 8 | "keep 8" (Max, 2026-11-16) | <repo>/loadout/checks/gate/gate.base/check_gate.py:35 |
| forge `forgeGHM.py` | Max's wishes lost between sessions | command, no tokens | `well` ranks wishes, `heat` marks conviction per clause, `args`, `record`, `life`, `lessons`, `deck` | "no tokens until the forge itself runs" (forge README) | <repo>/workshop/build/forge/README.md:17; forgeGHM.py --help |
| `makeGHM.py steps <kind>` | a model guessing the build steps | command printing a checklist | prints the steps for piece, stack, preset, map, ticket, workflow, flow | not measured | <repo>/workshop/build/makeGHM.py:82-90, :109-111 |
| `<repo>/config/checks.txt` | sessions editing the check list | read by the gate and the commit gate | 4 check commands, each must exit 0 | "Only Max changes this file. Sessions cannot edit it." | <repo>/config/checks.txt:2 |
| `<repo>/config/allowed-new.txt` | sessions adding unlisted paths | list of allowed new paths | 12 lines: installer names and globs (.github, apps, install) | n/a | <repo>/config/allowed-new.txt:1-12 |
| `<repo>/config/stack.txt`, `<repo>/config/tools-kept.txt` | re-applying stacks; tool diet | record lines | stack.txt has one stack ("handoff"); tools-kept.txt has one tool ("Workflow") | n/a | <repo>/config/stack.txt:2; <repo>/config/tools-kept.txt:1 |
| `<repo>/workshop/vaults/rules/*.md` (2-line rules) | a session's turns, re-reads, test runs | forced into a session at start by `skills.forced --rule` (per VAULT.md) | one rule per file: batch, noreread, tests-once, subagent, plan-first, grep-first, terse, drill | rules written as ticket 22 "each aimed at a cost" (not separately measured here) | <repo>/workshop/vaults/rules/VAULT.md:3-9 |
| `workshop/vaults/proposals/second-reader` | a fault-finder for new pieces | none; NOT installed | reproduces faults by script, plants at least 8 bugs | "Three second readings... found 20, 18 and 31 faults" (proposal text) | workshop/vaults/proposals/second-reader/SKILL.md:6-9 |

## Mechanisms worth copying

1. Preset file shape (JSON): `name`, `for` (situation in Max's words), `pieces` (list of names, each may carry
   arguments such as `--off ...`), `env` (Claude Code env vars), `settings` (merged into settings.json), `judged`
   (levers kept by judgment, each with a reason), `workflow` (list of step strings, at most 900 bytes, shown at every
   start), `leaves_out` (text), `outside` (list of {needs: "plugin:..." or "hand:...", how}), `measured` (bench rows).
   Evidence: makeGHM.py:109-111 (the step text), lean-long.json:1-77 (a full example).
2. The "judged vs measured" split in lean-long.json: each lever is either a bench row (`measured`) or a judgment
   (`judged`). The file itself says which is which. This is the house way to avoid counting an opinion as evidence.
3. Lean-short is checked by code: `presetGHM.py:371-381` refuses lean-short if it differs from lean-long in more than
   its cache. A new copy-variant needs the same kind of check (the code already has one).
4. Helper frontmatter for subagents: `name`, `description` (says when to use and when not), `tools` (smallest set),
   `model`. Evidence: apex-reader.md:1-5, lean-reader.md:1-5. The lean-reader start (no MCP/web) is the measured
   -85% row.
5. Rules are one file per rule with a `#` title and two or three lines (VAULT.md:3-9). Eight of them were written for
   a measured cost (turns, re-reads, test runs, wide reads). Evidence: rules/batch.md, rules/noreread.md, rules/tests-once.md.
6. Forge stranger "max-taste" reads practices/README.md, holds the work to Max's rulings and quotes the broken row
   (forge README:81). A lace reviewer can use the same pattern: a fixed list of quoted rulings it checks against.
7. Forge wish ranking: a wish said in several files counts as one wish with several echoes (forge README:40-43). A
   wish a piece seems to answer sinks down the list (forge README:42). Evidence: `forgeGHM.py well` output (run here).
8. Forge clause heat: each clause marked pain / hot / plain / tentative; tentative clauses become questions (forge
   README:45-48). Pure code (`forgeGHM.py heat`).
9. `x-apex` stack (x-apex.json:21-27): helper model, helper effort, effort low, no Explore/Plan agents, and
   `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`. The 1-turn grep-then-read rule is in apex-reader.md:9.

## Limits and traps

- Rebuilds are blocked by a check, not a rule: `island_check --strict` refuses a block of new code using nothing
  GithubMaster already had (<repo>/config/checks.txt:5-6). Max's wish is in practices/README.md:10.
- Only installers add to the check list (practices/README.md:11, <repo>/config/checks.txt:2). A session may not edit it.
- Gate LIMIT is 8 (check_gate.py:35). Claude Code also caps a Stop hook at 8 sends (check_gate.py:35 comment).
- `skillListingBudgetFraction` 0 is refused by Claude Code 2.1.332, which then drops all settings (lean-long.json:51).
  Use 0.001.
- 1h cache: a pause over an hour rebuilds the cache (116 rebuilds in real sessions, lean-long.json:49). 5m is cheaper
  only when nobody pauses (lean-long.json:49, ticket 25). The choice depends on whether a person is in the loop.
- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=70` was left out: more compactions, each rebuilds the cache, the biggest cost line
  (51-62% in task 3; lean-long.json:50).
- Caveman was measured and dropped: every caveman mode lost to caveman off in 36 runs, and on replies a person reads it
  cost more once its load was counted (lean-long.json:53). Its preset went to archive (archive/README.md:15).
- `tools.lean --more` gave no saving: $0.79-0.87 against $0.75-0.82 (lean-long.json:75).
- Plugins off `caveman` and `context7`: about 8% cheaper, neither was ever called (lean-long.json:74).
- An experiment stays in experiments/ until a bench row shows it pays (makeGHM.py preset steps 6, line 111 region).
  `promote` needs a `measured` block (makeGHM.py help, `promote` line).
- Skills: never install one; +136 tokens a request (lean-long.json:63). The librarian finds them.
- Tests: "no tests unless I ask for them or they improve the software" (rules/harness-stop-wasting-tokens.md:21).
- A preset whose `measured` shows it loses to bare is archived, not deleted (archive/README.md:1-3).
- `x-apex.json` denies the `Agent` tool (line 36) while its helpers apex-reader and apex-worker are Agent subagents
  (.claude/agents). HOW the helpers start under that deny is NOT IN CONTEXT. Ask Max or test with one run before a lace
  copies both.
- `x-apex.json:21, :27` forces every subagent to haiku (`CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`), but apex-worker.md:5 says
  `model: sonnet`. Which one wins is NOT IN CONTEXT. Do not rely on the worker being sonnet until checked.
- `deny.base` denies `Read(./.env)` and `Read(**/*.pem)` etc. (install.py:19-20). A lace that reads files must not
  bypass this.
- Hooks: standard library only, run as `python -S -B` (packet.state docstring, checks.txt:4). A program a hook needs
  (rtk, graphify) is not shipped; the piece refuses without it (makeGHM.py:90).
- A piece's settings are written only through `loadout/settings_merge.py`, never by hand (makeGHM.py:89).
- The workflow text of a preset is shown at every start: at most 900 bytes (makeGHM.py:111). Every extra byte is paid
  on every session.
- A new workflow `.js` must pass `flowGHM.py check` and `--selftest` before commit (makeGHM.py flow steps 4 and 6).

## Ruling map: which of Max's rulings bear on a lace

Max's rows are in `loadout/practices/README.md`. Quoted exactly below; the row is the evidence.

- Blocked while away:

Q| <repo>/loadout/practices/README.md | obviously sometimes its a bad idea to continue the work out of order use judjment
- Rebuilds:

Q| <repo>/loadout/practices/README.md | If their is a way to stop claudes from rebuilds it needs to be part of a githubmaster preset, a stackable, some other kind of modul, or just githubmaster itself
- Who adds a check:

Q| <repo>/loadout/practices/README.md | Should only installers add to the check list, with sessions unable to edit or remove a line?
- Failing check:

Q| <repo>/loadout/practices/README.md | "Keep 8": times a session is sent back before the response is shut down
- Folder:

Q| <repo>/loadout/practices/README.md | Do not over engineer or slop up our githubmaster folder whatever you do.
- Folder, after handoff:

Q| <repo>/loadout/practices/README.md | my github master which is above all essential to stay concise and clean
- Reports to him:

Q| <repo>/loadout/practices/README.md | I wish you wouldn't bother me with the bad reasoning I have specifically asked you not to force upon me.
- Tests:

Q| <repo>/loadout/practices/README.md | Tests | "no weak nonapplicable tests" | 2026-11-16 †
- Numbers:

Q| <repo>/loadout/practices/README.md | "who told you gates only get one attempt?"
- Drafts:

Q| <repo>/loadout/practices/README.md | do not make a mess of what you make, we will discuss what you make and it will not get in the way or  be implemented into anything until I say so after extensive discussion

What each bears on a lace:

- Subagent models: NO Max ruling. The haiku/sonnet split is in preset env (x-apex.json:21, lean-long.json:28) and was
  chosen by bench, not by a row in practices. The lean-long reason: "subagents do reading (step 3), not judgment"
  (lean-long.json:47).
- Terse output: NO practices row. Terse is in the rule files (rules/terse.md:2) and the preset outputStyle "Concise"
  (lean-long.json:37). "Reports to him" (above) is the only Max row on reasoning shown to him.
- Plain words: the deck's `plain` stranger (forgeGHM deck, STRANGERS) asks for it; max-taste quotes the broken row.
- No rebuilds: checked by island_check (see Limits).
- Max's test ruling: the stop-wasting rule (rules/harness-stop-wasting-tokens.md:21) is the source; the practices row
  "no weak nonapplicable tests" is the other.
- Proposals need a yes:

Q| <repo>/workshop/vaults/proposals/second-reader/SKILL.md | PROPOSAL. Not installed. This file is in `workshop/vaults/proposals/` on purpose: Max asks to be asked before a new
- Keystone, "refuse to be agreed with":

Q| <repo>/workshop/vaults/rules/harness-keystone.md | Before declaring anything done, state the strongest reason it might be wrong and run the check that would show it

## What Max already wished for that a lace would grant (forgeGHM well, run here)

Each `well:<n>` is a wish Max said; the number of echoes is from forgeGHM. The status is forgeGHM's own label.

- well:2 (said 4x; "maybe answered by preset lean-long"):

Q| <repo>/workshop/vaults/perm handoffs/2026-11-23_2132_b0fd42c5_one-place-lean-long.md | longer and cheaper is for sure the first build I want to make with you. Its the one I will use the most.
- well:14 (said 1x; unanswered; the rebuilds row above). A lace that blocks rebuilds by code answers this.
- well:18 (said 1x; "maybe answered by preset sure-quality"):

Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_0328_66faf068_handoff.md | I want the quality of responses to be tripled well keeping usage where it is at or lower.
  Measured status: sure-quality is not measured better on rightness (sure-quality.json:108). Still open.
- well:13 (said 1x; unanswered):

Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | I don't have a turn that round you should have just cut the text.
- well:12 (said 1x; unanswered):

Q| <repo>/workshop/vaults/perm handoffs/2026-11-25_0221_012R3Cnc_skills-and-plugins-on-long-sessions.md | should be like my PC or better then my PC
- well:11 (said 1x; unanswered): skills in a stackable workflow ("should we add any of these skills to one of our constant workflows made and operated by a stackable?").
- well:17 (said 1x; "maybe answered by preset lean-lang"): Max's saving languages made into presets and stacks.
- well:15 (said 3x; forged as all-work-pushed): "make sure literally all our work is saved".
- well:7 (said 1x; unanswered): "If it works live is literally the only thing I need to know."
- well:8 (said 1x; unanswered): "yes measure why not. I want all the waves (all 40+) created".

Max's own preference rows that a lace could enforce in code: "Keep 8" (already code), "who told you gates only get one
attempt?" (a number not given by Max must be flagged), "no weak nonapplicable tests".

## Gaps for the lace

Model work in this area that no code does yet. Each with an idea of how code could do it.

1. Choosing the preset or stack for a task. Today Max picks (presets are "for" lines in Max's words). Idea: code
   matches the task's words to each preset's `for` line and prints the top match with its `measured` row. The forge
   args already do a version of this ("lists pieces, presets and recipes that already sound close", forge README:33).
2. "Claim only what you read." sure-quality step 7 is prompt text (sure-quality.json workflow). Idea: a Stop-hook
   that greps the reply's file:line claims and checks each path and line exists. claims.files already checks named
   files exist (claims_files.py:1). Extend to line numbers.
3. "Check every asked item by file:line" (sure-quality step 8). Idea: code lists the asked items from the prompt
   (question marks and imperative lines) and fails the stop until each has a line or command after the last edit.
   claims_answers.py already matches question subject words (claims_answers.py:10); the item check is not there.
4. When to use a helper instead of reading. Rules say "more than two files" (rules/subagent.md:2). Idea: a hook
   counts files and bytes a Read would print and suggests the helper above a threshold, before the read happens.
5. Terse output. outputStyle "Concise" is a prompt setting. Idea: code measures reply length against the question
   length and asks for a shorter reply once, like the stop hooks already do for claims.
6. Test once. tests-once rule is text (rules/tests-once.md:2). Idea: a PostToolUse hook that counts runs of the full
   suite in a session and refuses a second run with no edit between.
7. Quality of answers. The only measured quality line is "0 invented answers in 36" (sure-quality.json:3), and the
   quality series showed no gain (sure-quality.json:108). Nothing code-checks rightness in a session; the bench does
   so offline and costs tokens. Idea: none cheap; say so in the lace.
8. Subagent model choice when the env force conflicts with the agent file (see Limits). Idea: a startup check that
   reads both and prints the one that will win, once measured.
9. Deciding what the user must do (a list of Max's approvals). decision-menu and max-inbox skills do this in prose;
   no code gathers the open approvals from the session. Idea: scan the transcript for "approve", "yes" asks and
   open tickets, list them with their one-line default.

NOT IN CONTEXT (not read, not run): the `skills.forced` command that forces the rule files; `checkupGHM.py` (29
checks) and its output; the `presetGHM.py` apply code path; the full sure-quality piece list; the content of the
`lean-lang`, `deep-read` and `lean-deep` pieces beyond their `for` line; the handoffs named in forge `well` beyond the
quoted lines.
