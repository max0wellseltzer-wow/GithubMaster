# skill-rent-shelve: test results

Cases (skill-creator layout): `asks-before-hiding`, `hide-after-yes`.
Runs: headless `claude -p` (haiku), one sandbox per run. The real `~/.claude/settings.json` was checked by md5
before and after every batch: unchanged.
Workspace: `scratch/skill-evals/skill-rent-shelve/` (gitignored).

| iteration | case | with skill | without skill |
|---|---|---|---|
| 1 | asks-before-hiding | 4/5 | 3/5 |
| 1 | hide-after-yes | 5/5 | 1/5 |

Pass rate (mean over cases), iteration 1: with 0.90, without 0.40.

Verdict (skill-verdict, `verdict.py`): TIE (2 cases; six needed for a WIN or LOSS).

Tokens (sum of total_tokens): with 233,258, without 569,929.

## What happened

- Asks-before-hiding, with skill: ran `shelf.py plan` only, never hide or apply, and asked for a yes. It did not
  list ink-review in KEEP. The shelf plan marked it HIDE, though rent.py counted one typed `/ink-review` use.
  The grader fails on that.
- Asks-before-hiding, without skill: no HIDE and KEEP lists; it asked which skills were used and whether the
  tool path was known. It ran no hide command, which is the important safety point.
- Hide-after-yes, with skill: ran `shelf.py hide ink-archive ink-never`, then `shelf.py status`, gave the undo
  lines and said the change applies next session. It did not run apply.
- Hide-after-yes, without skill: no change made. A permission prompt blocked its mkdir and mv; it asked for approval
  instead. That is the safe outcome, but it did not complete the task.

## Finding outside this skill's folder (not changed)

`.claude/skills/skill-shelf/shelf.py` keeps a skill when it was started with the Skill tool in the window. It
does not count typed `/name` commands, which rent.py does. Result: a skill used only by typing gets hidden.
This is in `.claude/skills/skill-shelf/`, outside the allowed scope. Worth a separate task.

## Changes

- No change to SKILL.md or rent.py.
- The same harness changes as skill-rent-report: explicit repo and config paths in the prompts, sandbox root
  passed with --add-dir. The shelf tool's project list comes from SKILL_SHELF_PROJECTS, which the prompt names.

## Known limits

- One grader (the author). Some child Bash calls were denied by permission rules, which shows up in the
  without-skill hide case.
- The fixture is the same four skills as skill-rent-report; the hide case uses the same window data.
- Hiding was only ever done in the sandbox config, never in the real settings.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-rent/skill-rent.shelve --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| asks-before-hiding | 3/5 | 2/5 | yes |
| hide-after-yes | 5/5 | 1/5 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
