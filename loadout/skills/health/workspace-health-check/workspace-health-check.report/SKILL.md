---
name: workspace-health-check-report
description: Checks a workspace's pieces are present, current and running and programs installed. Use when a session starts oddly, after applying a stack, or asked 'is my workspace healthy' or 'what is broken'. Reads only.
---

# Workspace health check (report)

Installed is not the same as working. This check runs the doctor (are the pieces there, current and running) and
the readiness check (are the programs there). It reports each fault once, in plain words.

## Steps

1. Run the doctor on the repo folder. Do not add `--start`: that version changes files.
   ```bash
   python -B {{GHM}}/loadout/doctorGHM.py <repo>
   ```
2. Run the readiness check on the same folder:
   ```bash
   python -B {{GHM}}/loadout/readyGHM.py <repo>
   ```
3. Read each fault line. Its word tells its kind:
   - `differs`: a hook copy is not the copy GithubMaster holds now.
   - `not run`: a hook file is there, and nothing runs it.
   - `broken`: a hook in the settings runs a file that is not there.
   - `missing`: a piece of a recorded stack has a hook file that is not there.
   - `no limit`: a hook has no time limit.
   - `twice`: one script runs twice on one event.
   - `tool`: a program is missing, or the graph is behind.
   Put each fault in one plain sentence.
4. Report in this shape:
   ```
   HEALTH <repo>: OK | <n> faults
   pieces: <each fault in plain words, or none>
   programs: ALL READY | <each missing program, and which pieces stop without it>
   next: <the fix for each: apply the stack again, twice: hook-twin-finder-report, graph: graph-freshness-rebuild>
   ```

## Rules

- Read only. Neither command here changes a file.
- The exit code 1 means a fault. Say that, but report the words, not the code.
- A piece with no hook file cannot be judged from outside. Say so if the owner asks about one.

## When

Check whether a workspace's pieces are present, current and running, and whether the programs they need are installed, then say each fault in plain words. Use when a session starts oddly, after a stack or preset is applied, or when someone asks "is my workspace healthy" or "what is broken here". Reads only and changes nothing; to install missing programs, use workspace-health-check-install-tools.
