# .claude/skills: the skills every session of this repo gets

Claude Code lists each folder here at session start (name + description only). The full SKILL.md loads only
when the skill is used. Keep this set small: every listed skill costs context on every request.
Everything else stays in the brain repo (`skill-library/`, thousands of skills) and is found with `/librarian`.

| Skill | Use it when | From |
|---|---|---|
| librarian | you need a skill from brain's library; runs brain's own finder by task words (`loadout/brainpath.py find`) | brain (GHM keeps a pointer; owner: Max to decide) |
| skill-maestro | picking and running the best skills for a real task | max0wellseltzer-wow/skill-maestro |
| skill-shelf | hiding or showing skills to save tokens | brain |
| grill-me, grilling | stress-testing a plan or design by hard questions | mattpocock/skills (MIT) |
| handoff | writing a handoff for the next session | mattpocock/skills (MIT) |
| wait-what | the last answer did not land; re-pitch it | mattpocock/skills (MIT) |
| retro | a look back at a finished piece of work | mattpocock/skills (MIT) |
| diagnosing-bugs | finding the cause of a bug | mattpocock/skills (MIT) |
| tdd | test-first changes | mattpocock/skills (MIT) |
| code-review | reviewing a diff | mattpocock/skills (MIT) |
| deslop | stripping AI slop (stray comments, needless try/catch, `any` casts, inline imports) from a branch's diff | davila7/claude-code-templates (MIT) |
| code-simplifier | simplifying recently changed code for clarity without changing behaviour | davila7/claude-code-templates (MIT), based on Anthropic's code-simplifier agent |
| silent-failure-hunter | finding swallowed errors, broad catches and hidden fallbacks | anthropics/claude-plugins-official (Apache-2.0) |
| comment-analyzer | finding wrong, stale or restating comments and docstrings | anthropics/claude-plugins-official (Apache-2.0) |
| improve-codebase-architecture | finding shallow modules to deepen; HTML report, then grill one. Typed only: /improve-codebase-architecture | mattpocock/skills (MIT) |
| source-labels | tagging claims as REAL / IMAGINED / FABRICATED | brain |
| beginner-steps | click-by-click "how do I" steps | brain |
| decision-menu | laying out decisions only Max can make | brain |
| finish-everything | checking every ask is done before the last reply | brain |
| open-steps-sweep | listing what is left, from the transcript | brain |
| bet-first | a fix: the bet written before the edit, settled after (evolveGHM's loop anywhere). Typed only: /bet-first | this repo |
| works | a job worth a proof (a bug fixed for good, every ask shown done, a branch made ready, a handoff that holds, ...): picks one of the 21 workflows from plain words and starts it. Also `works: <words>` | this repo |
| works-rare | the six rarer ones: an answer past the obvious, a file rebuilt from words, a check from history, rules held by code, a borrowed skill, a flow for fab0 | this repo |
| leave-ready | Max is leaving a long run: get every approval now, plan the waits. Typed: /leave-ready | this repo |
| merge-queue | merging many sessions' PRs into master one at a time; `queue_status.py` says which PR is READY | this repo |
| triangulate | what to build beside a thing: its opposite, adjacent, perpendicular, parallel, triangulated pieces. Typed only: /triangulate | this repo |
| twenty-two | somebody wants a card trick, a whodunit, a word maze, a new game, a tune from a name, a dinner timetable, a fair split, a sundial and 14 more: one entry, 22 finished Node programs that check themselves; `twenty_two.py --selftest` runs them all. Any repo: `/plugin install twenty-two@githubmaster` | this repo |
| steward | a PR of yours is red, conflicted or waiting: `ci_triage.py` sorts every check (never ran, red on base, external, macOS-only, Windows-only) with the next step | this repo |
| profile-first | a command is slow or "hangs": `hot.py` names where the time goes before anything is parallelized | this repo |
| already-done | before a fix: `already.py FILE...` lists base commits and open PRs already touching those files | this repo |
| rebuild-detector-quick | before writing a new function, class or script: names in the repo that already do the job (no graph needed); Max's "update the tool we have" rule. evals won 2 of 2 cases (TOO FEW for a verdict; the themes pooled: WIN, p<0.001) | loadout/skills (skillsGHM.py install) |
| skill-dupe-check-quick | before a new SKILL.md: EXISTS, EXTEND or NEW against the catalogue and the library. evals won 3 of 3 cases (TOO FEW for a verdict; the themes pooled: WIN, p<0.001) | loadout/skills (skillsGHM.py install) |
| do-not-reopen-lookup | an idea that may be sealed: the matching sections of `workshop/vaults/rules/harness-do-not-reopen-list.md`. evals won 2 of 2 cases (TOO FEW for a verdict; the themes pooled: WIN, p<0.001) | loadout/skills (skillsGHM.py install) |
| lessons-sweep | the three learning loops (allergist `--propose`, recipe.bash `propose`, `collect.py --lessons`) as one list for Max; applies nothing. Typed only: /lessons-sweep | loadout/skills (skillsGHM.py install) |
| is-it-working | proving GithubMaster or ANY thing works: the owner's definition of working first (locked), then claims run, `WORKING` / `NOT WORKING`; `working.py`, saved definitions in `workshop/bench/working/` | this repo |
| staged-secret-scan | before a push: scans the staged blobs or `origin/master..HEAD` for keys and emails, masked; `staged_scan.py` | brain |
| hook-preflight | before a hook goes live: interpreter on PATH, matcher, script paths, then runs it (exit 0 / exit 2); `hook_preflight.py`; checkup runs it statically | brain |
| brittle-test-audit | tests that break when nothing that matters changed (reordered defs, renamed locals, hash seed, TZ); `brittle_audit.py` | brain |
| flaky-test-verdict | a test that passes on retry: decide flaky or broken by a counted run rate | brain |
| semgrep | a Semgrep security scan, rulesets approved first, results merged to SARIF | trailofbits/skills (CC BY-SA 4.0) |
| agentic-actions-auditor | GitHub Actions that run AI agents: prompt-injection paths from attacker-controlled input | trailofbits/skills (CC BY-SA 4.0) |
| block-no-verify-hook | a PreToolUse hook that stops `--no-verify` and other git-hook bypasses | wshobson/agents (MIT) |
| python-testing-patterns | pytest fixtures, mocking, parametrize for the bench | wshobson/agents (MIT) |
| python-performance-optimization | profiling Python (cProfile, memory) once profile-first has named the slow part | wshobson/agents (MIT) |
| changelog-automation | changelogs and release notes from commits (Keep a Changelog) | wshobson/agents (MIT) |
| commit-work | splitting changes into clean commits with clear messages | davila7/claude-code-templates (MIT) |
| agent-md-refactor | shrinking a bloated CLAUDE.md / AGENTS.md by progressive disclosure | davila7/claude-code-templates (MIT) |
| crafting-effective-readmes | writing a README matched to its reader | davila7/claude-code-templates (MIT) |
| powershell-windows | PowerShell pitfalls on Max's PC (`C:\brain`, `C:\deck`) | davila7/claude-code-templates (MIT) |
| token-usage-guide | pricing a model switch, /clear, /compact or a cheaper subagent against staying put | brain |

When they come up: `.claude/hooks/skill_cue.py` (UserPromptSubmit, PostToolUse Bash, PreToolUse Edit) adds one line
pointing at steward, profile-first, already-done, hook-preflight (editing a hook), staged-secret-scan (after a commit) or
flaky-test-verdict the moment each is needed, once per session; it does the same
for each installed plugin skill (braid, receipt-cage, sutra, sutra-glyph, longrun, indra, indra-corpus, ops-lean,
deck-hold-andon, gentle-self: words in its `PLUGINS`), when that plugin is on disk under `~/.claude/plugins`;
a plugin installed later is cued on its own `/name`, `plugin:name` and quoted phrases. `skill_cue.py --plugins`
lists how each installed plugin skill is cued; `--audit` counts, over past transcripts, cues given and cues used;
`merge_queue_nudge.py` does the same for merge-queue. The bench's `--selftests` (the gate and CI) runs every
`.claude/hooks/*.py` and `.claude/skills/*/*.py` selftest.

Changed from the source copies: staged-secret-scan and hook-preflight examples run from here; `hook_preflight.py` runs a
shell-compound hook (`F=...; [ -f "$F" ] && ...`) through sh; each shipped script's `selftest()` runs in the bench.
`staged_scan.py`'s selftest sets GIT_CONFIG_GLOBAL and GIT_CONFIG_NOSYSTEM, so its fixture repo ignores the machine's git
config (brain's copy lacks the two lines: with core.autocrlf and core.safecrlf on, its `git add` fails).
Changed from the source copies: `skill-shelf` paths point here (not `C:/...`). `librarian` here is a pointer (which repo
owns it is Max's call): it runs brain's `skill-library/librarian/find.py`, found by `loadout/brainpath.py` (SKILL_LIBRARY or BRAIN,
then a brain folder beside, then /home/user/brain); `librarian/find.py` here is an old fork, unused, kept until Max
says it goes. A row marked `brain` is re-synced from brain by hand: checkup warns (never fails) when one differs from
brain's committed copy (`brain_drift`).
`LICENSE-mattpocock-skills` is the MIT license of the mattpocock skills.
Changed from the source copies (2026-12-31): commit e05d45791 rewrote every description to name its trigger ("Use when ...")
inside the 250-byte listing cap, mattpocock's, davila7's and trailofbits' copies included. Each one cut from past 500 bytes
keeps its original text in a closing `## Original description` section, except semgrep and agentic-actions-auditor, whose
"When to Use" sections already say it (the old text: `git show e05d45791^:<path>`). `checkupGHM.py` warns on a description
with no trigger or past 500 bytes.
