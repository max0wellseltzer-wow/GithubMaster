---
name: hook-qa-suite-live
description: Replays recorded mistakes from incidents.txt in real sessions to see if hooks catch them live. Use after a hook changes, before shipping it, or to make a new incident a live test. Costs a little per incident; asks first.
---

# Hook QA suite (live)

Types every real mistake in `workshop/bench/incidents.txt` into a real session, with the hooks on, and records whether
the mistake was caught. This is the only check that uses real sessions, so it is the one that costs money.

## Cost and side effect (say this, then ask)

- About one cent and 20 seconds per incident (benchGHM.py's own note). The incident list sets the total.
- It rewrites `workshop/bench/INCIDENTS.md`, a generated page.
- Ask: "Replay <n> incidents into real sessions, about $<n/100>, and rewrite INCIDENTS.md?" Wait for yes.

## Steps

1. Read the list first (reads only): `workshop/bench/incidents.txt`. Count the incidents you would replay.
2. Run the replay:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --incidents
   ```
3. Read the result per incident: caught by a hook, or got through. An incident that got through is a hook gap to report.
4. Show the rewritten `INCIDENTS.md` diff: `git -C {{GHM}} diff -- workshop/bench/INCIDENTS.md`. Do not revert it.
5. For a new incident, add one line to `incidents.txt` in the form the file already uses, then run again.

## Report

```
INCIDENTS: <n> replayed, <caught> caught, <got through> got through
GAPS:      <incident>: <what got through>, or none
COST:      about $<total>
PAGE:      INCIDENTS.md <rewritten>
```

## Rules

- Run the static checks first (`hook-qa-suite-static`): a hook that fails there is not worth a live replay.
- A real secret must never be typed into a session. The incidents list holds only made-up examples; if one is a real key, stop and tell the user.

## When

Replay the real recorded mistakes in incidents.txt into real sessions, one at a time, to see whether the hooks catch each one in live use. Use after a hook changes and before shipping it, or when a new incident should become a live test. Starts real sessions; costs a little per incident; asks first.
