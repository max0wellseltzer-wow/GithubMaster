# .claude/skills: the skills every session of this repo gets

Claude Code lists each folder here at session start (name + description only). The full SKILL.md loads only
when the skill is used. Keep this set small: every listed skill costs context on every request.
Everything else stays in the brain repo (`skill-library/`, ~2,580 skills) and is found with `/librarian`.

| Skill | Use it when | From |
|---|---|---|
| librarian | you need one of the other ~2,580 skills; finds it by task words | brain |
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
| leave-ready | Max is leaving a long run: get every approval now, plan the waits. Typed: /leave-ready | this repo |
| merge-queue | merging many sessions' PRs into master one at a time; `queue_status.py` says which PR is READY | this repo |
| triangulate | what to build beside a thing: its opposite, adjacent, perpendicular, parallel, triangulated pieces. Typed only: /triangulate | this repo |
| steward | a PR of yours is red, conflicted or waiting: `ci_triage.py` sorts every check (never ran, red on base, external, macOS-only, Windows-only) with the next step | this repo |
| profile-first | a command is slow or "hangs": `hot.py` names where the time goes before anything is parallelized | this repo |
| already-done | before a fix: `already.py FILE...` lists base commits and open PRs already touching those files | this repo |
| is-it-working | proving GithubMaster or ANY thing works: the owner's definition of working first (locked), then claims run, `WORKING` / `NOT WORKING`; `working.py`, saved definitions in `workshop/bench/working/` | this repo |

When they come up: `.claude/hooks/skill_cue.py` (UserPromptSubmit, PostToolUse Bash, PreToolUse Edit) adds one line
pointing at steward, profile-first or already-done the moment each is needed, once per session; it does the same
for each installed plugin skill (braid, receipt-cage, sutra, sutra-glyph, longrun, indra, indra-corpus, ops-lean,
deck-hold-andon, gentle-self: words in its `PLUGINS`), when that plugin is on disk under `~/.claude/plugins`;
a plugin installed later is cued on its own `/name`, `plugin:name` and quoted phrases. `skill_cue.py --plugins`
lists how each installed plugin skill is cued; `--audit` counts, over past transcripts, cues given and cues used;
`merge_queue_nudge.py` does the same for merge-queue. The bench's `--selftests` (the gate and CI) runs every
`.claude/hooks/*.py` and `.claude/skills/*/*.py` selftest.

Changed from the source copies: `librarian` and `skill-shelf` paths point here (not `C:/...`), and
`librarian/find.py` also looks for the library in a brain clone beside this repo (cloud sessions).
`LICENSE-mattpocock-skills` is the MIT license of the mattpocock skills.
