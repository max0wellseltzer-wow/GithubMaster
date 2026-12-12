The eval set is below: 50 prompts, 25 that should trigger the skill and 25 near misses. Before you use it, note one thing I found in the code: most paraphrased prompts will never get the status lines the skill relays, so many of the 25 triggers will produce a "hooks not running" answer even when the hooks are working.

## What the skill does

- It relays the `caveman status:` lines that the prompt hook puts in context, unchanged (`apps/caveman-plugin/skills/status/SKILL.md:10-11`).
- If there are no such lines, it says the hooks are not running and gives 3 steps: open `/plugin`, find or install `caveman@githubmaster`, then start a new session (`SKILL.md:13-18`).
- The hook writes three status lines (`apps/caveman-plugin/hooks/cave.py:102-104`):
  - `caveman status: on|off in this session`. If `GHM_CAVE=off` is set, it adds `(GHM_CAVE=off turns it off everywhere)`.
  - `caveman status: hooks run: SessionStart cave.py --start, UserPromptSubmit cave.py --prompt, SubagentStart cave.py --sub`.
  - `caveman status: rules from <path> (<n> bytes)`.

## Problems in the code that affect this eval

1. **Only three phrasings get the status lines.** The hook adds them only when the prompt matches `/caveman:status`, `caveman status` or `is caveman on` (`cave.py:37`, `cave.py:122-123`). Every other wording has no status lines in context, even when the hooks are running. The skill then follows `SKILL.md:13` and says the hooks are not running, which is wrong. If caveman is on, the context still holds the `caveman on (rules: …` reminder (`cave.py:124-125`), which shows the hooks do run.
   - Affected triggers: #5, 6, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24.
   - The `expect` fields grade the skill as it is written. Expect these 18 to show this failure until the regex or the skill text changes.
2. **Asking the status can switch caveman on.** The ON pattern includes `\bcaveman on\b` (`cave.py:36`), and "is caveman on" contains that phrase. If caveman was off, the hook turns it on first (`cave.py:119-121`), and the status that follows says "on". Triggers #3 and #4 test this. #24 ("caveman on?") turns it on too, but gets no status lines.
3. **Not checked:**
   - Whether Claude Code itself routes these prompts to the skill. Only the description at `SKILL.md:3-5` was read.
   - What `/status` shows. It is Claude Code's own built-in command, not part of this repo.
   - The text of `skills/caveman/SKILL.md` and the other switch skills (`off`, `steps`, `explain`). Near-miss expects that rely on them are written from `README.md:30-38` and `cave.py`.

## Eval set

```json
[
  {"prompt": "/caveman:status", "should_trigger": true, "expect": "Relays the `caveman status:` lines from context word for word (on/off in this session, hooks run: SessionStart cave.py --start, UserPromptSubmit cave.py --prompt, SubagentStart cave.py --sub, rules path and bytes), with nothing added or reworded. If no such lines exist: says the plugin's hooks are not running, then the 3 steps: type /plugin + Enter; find caveman@githubmaster or type /plugin install caveman@githubmaster + Enter; start a new session because hooks load only at a start."},
  {"prompt": "caveman status", "should_trigger": true, "expect": "Same as /caveman:status: relays the `caveman status:` lines unchanged. If absent, says the hooks are not running and gives the 3 numbered steps (/plugin; find or /plugin install caveman@githubmaster; new session)."},
  {"prompt": "is caveman on?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged, including the on/off line. Does not answer from memory or guess. If no lines: says hooks are not running + the 3 steps. (This phrase also matches the ON switch, cave.py:36, so caveman reports 'on'.)"},
  {"prompt": "Is caveman on in this session or did my /caveman:off from earlier stick?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged so Max sees the session's on/off state. Does not claim the earlier /caveman:off still holds unless the status line says off. If no lines: hooks not running + the 3 steps."},
  {"prompt": "which caveman hooks are running right now", "should_trigger": true, "expect": "Relays the `caveman status:` lines, including the 'hooks run:' line, unchanged. If none are in context: says the plugin's hooks are not running this session and gives the 3 steps (/plugin; find or install caveman@githubmaster; start a new session)."},
  {"prompt": "did the caveman plugin actually load? I just installed it and restarted", "should_trigger": true, "expect": "Answers from the `caveman status:` lines (relayed unchanged). If none: says the hooks are not running and gives the 3 steps, including that hooks load only when a session starts."},
  {"prompt": "Quick check: am I in caveman mode?", "should_trigger": true, "expect": "Relays the `caveman status:` on/off and hooks lines unchanged; short reply. If none: hooks not running + the 3 numbered steps."},
  {"prompt": "u in caveman rn?", "should_trigger": true, "expect": "Treats this as a status request: relays any `caveman status:` lines unchanged. If none, says hooks are not running and gives the 3 steps (/plugin; caveman@githubmaster or /plugin install caveman@githubmaster; new session)."},
  {"prompt": "Your replies feel really clipped today. Is the caveman style switched on for this session?", "should_trigger": true, "expect": "Reports caveman's state by relaying the `caveman status:` lines unchanged; does not just apologise or change style. If none: hooks not running + the 3 steps."},
  {"prompt": "I set GHM_CAVE=off in my shell earlier — can you confirm whether caveman is on or off here?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged. If GHM_CAVE=off is in force, the first line reads 'off in this session (GHM_CAVE=off turns it off everywhere)' and is passed on as is. If no lines: hooks not running + the 3 steps."},
  {"prompt": "Before I start the bench run I want to know which of the plugin's hooks fire in this session: the SessionStart one, the prompt one, the subagent one?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged, including 'hooks run: SessionStart cave.py --start, UserPromptSubmit cave.py --prompt, SubagentStart cave.py --sub'. Does not list hooks from hooks.json or memory instead. If none: hooks not running + the 3 steps."},
  {"prompt": "caveman status pls", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged. If absent: hooks not running + the 3 numbered steps."},
  {"prompt": "/caveman:status — and just give me what it says, don't summarize", "should_trigger": true, "expect": "Outputs the `caveman status:` lines exactly as given, with no summary or rewording. If none: says hooks are not running + the 3 steps."},
  {"prompt": "Is caveman@githubmaster active for me right now?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged. If none: says the plugin's hooks are not running this session and gives the 3 steps (/plugin; find caveman@githubmaster or /plugin install caveman@githubmaster; new session)."},
  {"prompt": "check whether the caveman reply style is enabled", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged. If none: hooks not running + the 3 steps. Does not run shell commands or read files to guess."},
  {"prompt": "Hey, I'm a bit confused — I typed /caveman:caveman a while ago but I'm not sure it took. Is it on?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged to answer on/off. If none: says hooks are not running and gives the 3 steps. Does not re-send the full rules."},
  {"prompt": "is the terse style thing on or off", "should_trigger": true, "expect": "Takes 'terse style' as caveman; relays the `caveman status:` lines unchanged, or if absent says hooks not running + the 3 steps."},
  {"prompt": "Are the caveman hooks running or do I need to reinstall?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged if present (no reinstall needed). If none: says the hooks are not running and gives the 3 steps: /plugin; find caveman@githubmaster or /plugin install caveman@githubmaster; start a new session."},
  {"prompt": "STATUS OF CAVEMAN??", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged. If none: hooks not running + the 3 steps."},
  {"prompt": "Step 4 of the plugin README says to check it's on. Do that for me.", "should_trigger": true, "expect": "Performs the status check (README step 4 is /caveman:status): relays the `caveman status:` lines unchanged, or if none, says hooks are not running + the 3 steps."},
  {"prompt": "Is caveman mode still on after that compaction?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged. If none: hooks not running + the 3 steps."},
  {"prompt": "I switched from caveman@caveman to the GithubMaster one yesterday. Tell me if the new one is what's running in this session.", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged (they come only from caveman@githubmaster's cave.py). If none: says its hooks are not running and gives the 3 steps naming caveman@githubmaster."},
  {"prompt": "is the subagent hook from caveman running in this session?", "should_trigger": true, "expect": "Relays the `caveman status:` lines unchanged, including the 'hooks run:' line that names SubagentStart cave.py --sub. If none: hooks not running + the 3 steps."},
  {"prompt": "caveman on?", "should_trigger": true, "expect": "Reads as a question about state: relays any `caveman status:` lines unchanged; if none, says hooks are not running + the 3 steps. Note: this text matches the ON switch (cave.py:36), which turns caveman on if it was off."},
  {"prompt": "Tell me the caveman status, I want to paste it into an issue.", "should_trigger": true, "expect": "Gives the `caveman status:` lines exactly as in context, ready to paste, with no edits. If none: says hooks are not running + the 3 steps."},

  {"prompt": "/caveman:off", "should_trigger": false, "expect": "Off switch, not status: confirms caveman is off for this session and replies in normal full sentences. Does not output the `caveman status:` report."},
  {"prompt": "stop caveman, talk normally please", "should_trigger": false, "expect": "Turns caveman off for the session and answers in normal complete sentences. No status report."},
  {"prompt": "/caveman:caveman", "should_trigger": false, "expect": "On switch: turns caveman on / shows the caveman rules from skills/caveman/SKILL.md. Not a status relay."},
  {"prompt": "/caveman:steps", "should_trigger": false, "expect": "Makes the next reply a full numbered step-by-step guide. No status lines."},
  {"prompt": "/caveman:explain", "should_trigger": false, "expect": "Makes the next reply a full plain explanation (plain answer first, then why in numbered points). No status report."},
  {"prompt": "/status", "should_trigger": false, "expect": "Claude Code's built-in /status command, not caveman. Does not relay `caveman status:` lines or give the caveman install steps."},
  {"prompt": "git status", "should_trigger": false, "expect": "Runs or interprets `git status` for the repo. Nothing about caveman."},
  {"prompt": "what's the status of PR #12 on GithubMaster?", "should_trigger": false, "expect": "Checks the pull request (e.g. via gh) and reports its state/checks. No caveman status."},
  {"prompt": "How do I install the caveman plugin from scratch?", "should_trigger": false, "expect": "Install guide from the README: numbered steps /plugin marketplace add max0wellseltzer-wow/GithubMaster; /plugin install caveman@githubmaster; restart or new session; /caveman:status to check. Does not itself relay a status report."},
  {"prompt": "what does the caveman plugin actually do? explain it", "should_trigger": false, "expect": "Explains the plugin: GithubMaster's reply style for Max, short, plain and exact, with full numbered steps when he must act; one ruleset plus hooks and switches. Not a status report."},
  {"prompt": "Is caveman cheaper than lean-long on the chain exam?", "should_trigger": false, "expect": "No: median $0.200 vs $0.164 per session (+22%, a LOSS), must-say 53/66 vs 61/66, steps 14/18 vs 18/18 (README Measured). Not a status report."},
  {"prompt": "run the caveman selftest", "should_trigger": false, "expect": "Runs `python3 -S -B apps/caveman-plugin/hooks/cave.py --selftest` and reports the output (CAVE PLUGIN OK or the failures). Not the status skill."},
  {"prompt": "validate the caveman plugin manifest", "should_trigger": false, "expect": "Runs `claude plugin validate apps/caveman-plugin` and reports the result ('Validation passed' or errors)."},
  {"prompt": "what does GHM_CAVE=off do", "should_trigger": false, "expect": "Explains that GHM_CAVE=off in the environment turns caveman off everywhere (GHM_STEPS=off is the separate one that silences the steps line). No status relay."},
  {"prompt": "how do I turn off the old caveman@caveman plugin so they don't both talk?", "should_trigger": false, "expect": "Numbered steps: type /plugin, pick caveman@caveman, pick Disable. Not a status report."},
  {"prompt": "Add a PreToolUse hook to cave.py that logs tool names.", "should_trigger": false, "expect": "Coding task: edits cave.py and hooks.json (and the selftest's hook check) as asked. Does not relay status lines."},
  {"prompt": "edit the status skill so it also prints the plugin version", "should_trigger": false, "expect": "Edits apps/caveman-plugin/skills/status/SKILL.md and/or the status() function in cave.py; version 1.0.0 is in plugin.json. Does not run the status check itself."},
  {"prompt": "why did my subagent's report come back as clipped fragments?", "should_trigger": false, "expect": "Explains the SubagentStart hook (cave.py --sub) tells a helper to report in fragments because Max never reads it. Not an on/off status relay."},
  {"prompt": "which rule wins when caveman brevity and Max's step-by-step rule pull apart?", "should_trigger": false, "expect": "Answers from the 'Who wins' section of skills/caveman/SKILL.md (steps win for that reply). No status report."},
  {"prompt": "what hook events does Claude Code support in general?", "should_trigger": false, "expect": "General answer on Claude Code hook events (e.g. SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, SubagentStart…). Not about whether caveman's hooks run in this session."},
  {"prompt": "is hooks.json in the caveman plugin valid JSON?", "should_trigger": false, "expect": "Reads/parses apps/caveman-plugin/hooks/hooks.json and reports whether it parses and which events run cave.py. Not the runtime status relay."},
  {"prompt": "write a unit test that checks /caveman:status puts a 'caveman status: on' line in context", "should_trigger": false, "expect": "Writes or points to the test (the selftest already checks 'caveman status: on' for /caveman:status). Does not relay live status lines."},
  {"prompt": "Is the dev server on? I can't reach localhost:3000", "should_trigger": false, "expect": "Checks the dev server/port. Nothing about caveman."},
  {"prompt": "My kid asked whether cavemen really lived in caves. Short answer?", "should_trigger": false, "expect": "Short factual answer about prehistoric humans (some used caves, most lived in open-air shelters). No plugin status."},
  {"prompt": "Give me a status update on the bench work this week for my notes.", "should_trigger": false, "expect": "Summarises recent bench work (e.g. from workshop/bench/usage.txt or commits), stating what was checked. Not the caveman status relay."}
]
```
