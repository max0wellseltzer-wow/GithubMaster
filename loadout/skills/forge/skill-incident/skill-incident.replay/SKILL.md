---
name: skill-incident-replay
description: Replays logged misfires against a skill's current version, HELD or OPEN each. Use after changing a skill or its description, before shipping it, or asked 'are the old skill problems fixed'.
---

# Skill incident (replay)

A fix is only real when the mistake that caused it cannot happen again. This replays every logged incident
(`skill-incident-log`) and says which still happen.

## Steps

1. Read `incidents.txt` in the skill's folder. Each line:
   `date | skill | want | typed | happened | right | OPEN or HELD`.
2. For each line (OPEN first, then HELD, to catch a fix that broke again), run the typed message in a fresh
   subagent that has the current skill available, and nothing from this conversation. Give it only:
   "Do this task: <typed>". Save what it did.
3. Judge each run by `want`:
   - `trigger`: did the subagent start the skill (a Skill tool call or reading its SKILL.md)? yes = HELD
   - `quiet`: did it not start the skill? yes = HELD
   - `output`: does the result match `right`? yes = HELD
4. Update only the last field of each line (OPEN -> HELD, or HELD -> OPEN with today's date). Ask first.
5. Report:
   ```
   REPLAY <skill>: <held> held, <open> open of <n>
   OPEN  <date> <want>: "<typed>" -> <what happened now>
   BROKE <date> <want>: was HELD, now fails: <what happened now>
   next: <the fix to try for the first OPEN line>
   ```

## Turn incidents into permanent tests (when asked)

For each line make a skill-creator case folder `evals/incident-<date>-<n>/`:
- `prompt.md`: the settings block (see skill-creator's schemas) then the typed text exactly.
- `case.yaml`: `schema_version: "1.1"`, the name, and `expected_outcome:` from `right`.
- `graders/01-<want>.md`: one assertion, e.g. "The skill <name> was started" for `trigger`.

## Rules

- A trigger test needs a fresh context: never replay inside this conversation, it already knows the skill.
- One replay per line is a hint, not proof. For a description change, run each `trigger` and `quiet` line
  3 times and count it HELD only at 3 of 3.

## When

Replay every logged misfire of a skill against its current version and mark each HELD or still OPEN - did it trigger when it should, stay quiet when it should, give the right output. Use after changing a skill or its description, before shipping a new version, or when someone asks whether past skill problems are fixed. Turns incidents.txt lines into skill-creator test cases if asked.
