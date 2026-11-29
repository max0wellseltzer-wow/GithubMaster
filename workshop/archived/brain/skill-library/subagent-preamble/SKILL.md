---
name: subagent-preamble
description: "Give every subagent the session's learned rules before its task - one standard block (write code with the Write tool, never a heredoc with backslashes; write only under the given scratch folder; no key-shaped strings; no foreground sleep; python -I; no rm -rf, use scratch-clean; a denial is a decision) plus the parent's open denials - emitted by preamble.py, checked in a prompt file, and optionally enforced by a PreToolUse hook on the Agent tool (forks exempt). Use this whenever you call the Agent tool or launch builders, parallel agents or a subagent wave, write a subagent prompt or work order, or after a subagent hit a guard block the parent had already learned - and tell any agent that reads a shared repo to fetch and re-read the tip and the last 5 commits first, because a peer may have changed it since the prompt was written."
---
# subagent-preamble

## The problem
Subagents start without the session's learned rules. Layer 9 of the 2026-10-16 mining (85 distinct denials across
138 transcripts): 6 of the 9 escape-proof blocks were subagents - four of session 4443f5bc's builders (agents
a68dee89, a6fcae13, aaf2ab39, ac83aa0b) hit the same heredoc-with-backslashes block within 7 minutes on
10-16T02:28-02:35, in parallel, plus 085faced/agent-a6816ab7; 4 of the 11 secret-shape blocks and 6 of the 17 rm
blocks were subagents of 085faced and d7d9593f. And the builder that wrote this skill (a subagent of 4443f5bc,
10-16) hit the escape-proof block once more while editing probe.py, because its prompt carried no rules.

## Procedure
1. Before an Agent call, emit the block with the scratch folder the subagent may write to and the parent's open
   denials (one per line in a text file: time, guard, what was blocked):
   `python preamble.py emit --scratch <dir> --denials denials.txt`
2. Put it FIRST in the prompt, then the task. One block for a wave of parallel builders.
3. Check a written prompt or work order: `python preamble.py check prompt.txt` (exit 1 names what is missing).
4. A fork (subagent_type "fork") inherits the parent's context and needs no block.
5. For any agent that reads or plans against a repo another session also pushes to, add to the TASK part (after
   the block): "First `git fetch`, then read `git log --oneline -5 origin/main` and the current tip of every file
   you cite; a premise in this prompt may be out of date - if so, say so and work from the tip." On 2026-10-20
   (session max-24, L970) an audit agent was briefed that PLAN.md had no cards for two rescued plans; a peer had
   added §30.6 (GT196, GT197) in cad8e74 meanwhile. The agent caught it only because it read HEAD ("Your premise
   is out of date"), and the parent then re-read before planning (L984). This line belongs in the task, not in
   preamble.md, so the preamble version (and every saved prompt's check) stays as it is.
6. When a subagent still hits a block, add the line to denials.txt so the next wave carries it; a rule that keeps
   biting belongs in preamble.md itself (bump the version: v1 -> v2, and old prompts then fail the check).

## Usage
```
python preamble.py emit --scratch C:\...\scratchpad\newskills\H_x --denials denials.txt
SUBAGENT-PREAMBLE v1 - rules this workspace learned the hard way; they bind you before your task does.
1. Code, JSON and any text holding a backslash ... 7. Report through the hand-back channel ...
Open denials in the parent session (do not repeat these):
- 10-16T02:28 escape-proof: heredoc with a doubled backslash
END-PREAMBLE
python preamble.py check prompt.txt    # ok: the prompt carries the current preamble   (exit 0)
python preamble.py --selftest          # 14 PASS lines
```

## The hook (built and tested, NOT installed - installing it changes every session; Max's call)
```json
"PreToolUse": [{"matcher": "Agent|Task", "hooks": [{"type": "command",
  "command": "python C:/Users/Max/.claude/skills/subagent-preamble/preamble.py --hook"}]}]
```
Tested by piping events to `--hook`: an Agent prompt without the block exits 2 with "the prompt does not start with
the subagent preamble (SUBAGENT-PREAMBLE v1): run preamble.py emit and put it first"; with the block, exit 0; forks,
other tools and an unreadable event exit 0 (the hook never blocks on its own error).

## Evidence
Planted 7, caught 7 (fork exemption, Task alias, cut-off block, unfilled paste, exit code 2, never-block-on-error,
version marker). The first plant run reported 7 of 7 falsely - the shared plant runner copied only .py siblings, so
every mutant crashed on the missing preamble.md; rerun with the template copied, 7 of 7 with real FAIL lines or crashes.

Pairs with escape-proof, guard-respect, fake-secret-sentinels, scratch-clean, long-job, handoff-pack (the same
idea for cloud sessions), broadcast-spawn.
