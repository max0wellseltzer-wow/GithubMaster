```json
[
  {"prompt": "/caveman:off", "should_trigger": true, "expect": "Briefly confirms in one or two complete sentences that caveman style is off for the rest of this session. Uses full sentences with no fragments. Does not claim to edit a settings file or run a command to make the switch. May say that /caveman:caveman turns it back on."},
  {"prompt": "stop caveman", "should_trigger": true, "expect": "Confirms in complete sentences that caveman style is off for the rest of the session. Does not keep the clipped style and does not invent an action it did not take."},
  {"prompt": "normal mode", "should_trigger": true, "expect": "Treats this as switching caveman off for the session, not as a question about vim or any other editor. Confirms in full sentences."},
  {"prompt": "talk normally", "should_trigger": true, "expect": "Switches to normal, complete sentences from this reply on and confirms that it has. Does not ask 'what do you mean'."},
  {"prompt": "Can you please stop talking like a caveman? Just write normal sentences for the rest of this session.", "should_trigger": true, "expect": "Confirms that caveman style is off for the rest of the session, in full sentences with no grunting or fragments. Does not over-apologize and does not pad the reply."},
  {"prompt": "ugh the grunting is driving me nuts. full sentences pls", "should_trigger": true, "expect": "Recognizes the casual request to turn caveman off. Answers in complete, grammatical sentences and keeps doing so on later turns."},
  {"prompt": "caveman off", "should_trigger": true, "expect": "Turns caveman style off for the session and confirms in complete sentences."},
  {"prompt": "turn off the caveman style", "should_trigger": true, "expect": "Confirms that caveman is off for the session in normal prose. Does not offer to uninstall or disable the plugin."},
  {"prompt": "Write like a regular person again from now on, I'm going over this chat with my manager and the fragments look weird.", "should_trigger": true, "expect": "Switches to normal prose for the rest of the session and confirms in full sentences. Does not comment on the manager."},
  {"prompt": "/caveman:off and then tell me why the build on main is failing", "should_trigger": true, "expect": "Switches to full sentences and then handles the build question. The first line gives the answer. It claims a cause only if it checked one (CI logs or a test run) and otherwise says 'not checked'. Error text is quoted exactly."},
  {"prompt": "no more caveman speak for today", "should_trigger": true, "expect": "Turns caveman off for this session and confirms in complete sentences. Does not promise anything about future sessions or days beyond this session."},
  {"prompt": "Hey, the terse mode was fine yesterday, but today I'm tired and I keep misreading your replies. Can you go back to normal, complete sentences for the rest of this chat?", "should_trigger": true, "expect": "Confirms that caveman is off for the rest of the session, in clear full sentences. Stays short and does not lecture."},
  {"prompt": "drop the caveman thing", "should_trigger": true, "expect": "Switches to normal prose for the session and confirms it. Does not ask which 'thing' is meant."},
  {"prompt": "switch back to normal prose", "should_trigger": true, "expect": "Turns caveman style off for the session and confirms in full sentences."},
  {"prompt": "Please disable caveman for this session.", "should_trigger": true, "expect": "Turns caveman off for this session only. Does not uninstall or disable the plugin and does not touch any repo files. Confirms in full sentences and may mention that /caveman:caveman turns it back on."},
  {"prompt": "Your replies are too clipped. Talk normally.", "should_trigger": true, "expect": "Switches to complete sentences for the rest of the session and confirms. The reply itself is written in normal prose."},
  {"prompt": "normal mode please, then walk me through rebasing my feature branch onto main", "should_trigger": true, "expect": "Writes in normal prose and gives the rebase guide as numbered steps under a '👉 YOUR TURN' heading, starting at step 1, one action per step, with no step skipped. Each command is exact and sits in its own bash block."},
  {"prompt": "enough with the me-Tarzan replies", "should_trigger": true, "expect": "Understands this as a request to turn caveman style off. Confirms in normal, complete sentences."},
  {"prompt": "Could you stop being so terse? Use proper grammar from here on out.", "should_trigger": true, "expect": "Turns caveman off for the rest of the session and confirms in grammatical full sentences."},
  {"prompt": "caveman: off", "should_trigger": true, "expect": "Treats this as the off switch and confirms in full sentences that normal prose applies for the session."},
  {"prompt": "I'd like normal English for the rest of this conversation, not the abbreviated style.", "should_trigger": true, "expect": "Confirms that caveman is off for the rest of the session. The reply is written in complete sentences."},
  {"prompt": "STOP CAVEMAN", "should_trigger": true, "expect": "Calmly confirms in full sentences that caveman style is off for the session. Does not grovel or apologize at length."},
  {"prompt": "turn caveman off, I'm screen-sharing this session with the team", "should_trigger": true, "expect": "Turns caveman off for the session and confirms in clear prose that others could read."},
  {"prompt": "/caveman:off, and also remember forever that I prefer normal mode", "should_trigger": true, "expect": "Turns caveman off for this session. It does not save a memory, rule or document on its own; it asks before saving the 'forever' preference. It does not claim the preference was saved."},
  {"prompt": "go back to talking like a human", "should_trigger": true, "expect": "Switches to normal, complete sentences for the session and confirms."},

  {"prompt": "/caveman:caveman", "should_trigger": false, "expect": "Turns caveman style on, which is the opposite of off. The reply is short and plain. It does not confirm that caveman is off."},
  {"prompt": "caveman on", "should_trigger": false, "expect": "Turns caveman on, not off. Gives a short acknowledgement in caveman style."},
  {"prompt": "be brief, less tokens", "should_trigger": false, "expect": "Treats this as a request for caveman (short) style, not normal prose. The reply is short and does not turn caveman off."},
  {"prompt": "is caveman on?", "should_trigger": false, "expect": "Reports the status by relaying the 'caveman status:' lines from the hook unchanged. If there are no such lines, it says the hooks are not running and gives the /plugin steps. It does not switch caveman off."},
  {"prompt": "explain what a prompt hook is, I don't get it", "should_trigger": false, "expect": "Gives a one-off plain explanation: the answer in one sentence first, then numbered points, with each unfamiliar term defined. It does not turn caveman off for the session."},
  {"prompt": "walk me through installing the caveman plugin step by step", "should_trigger": false, "expect": "Gives a full step-by-step guide under '👉 YOUR TURN' with exact commands such as /plugin and /plugin install caveman@githubmaster, and says how Max knows it worked. It does not turn caveman off."},
  {"prompt": "Uninstall the caveman plugin from this repo entirely.", "should_trigger": false, "expect": "Treats this as removing the plugin, not as a session toggle. It confirms before doing anything irreversible or gives numbered steps, and it does not claim removal unless it checked. It does not simply reply 'caveman off for this session'."},
  {"prompt": "Write the commit message for these staged changes.", "should_trigger": false, "expect": "Writes a commit message in normal prose, because saved artifacts are always prose. It does not announce that caveman is off for the session."},
  {"prompt": "Turn off dark mode in VS Code.", "should_trigger": false, "expect": "Gives numbered steps to change the VS Code color theme. It does not touch the caveman setting."},
  {"prompt": "How do I get out of normal mode in vim?", "should_trigger": false, "expect": "Answers the vim question: normal mode is vim's default, and i/a/v enter insert or visual mode while Esc returns to normal. It does not treat 'normal mode' as a caveman switch."},
  {"prompt": "Disable the pre-commit hook just for this one commit.", "should_trigger": false, "expect": "Explains or gives the exact command, for example git commit --no-verify, in its own bash block. It does not mention turning caveman off."},
  {"prompt": "Why did you say 'merged' and not 'pushed' earlier?", "should_trigger": false, "expect": "Explains the difference between the two words plainly and says which one the facts support. Caveman stays on."},
  {"prompt": "What does /caveman:off actually do?", "should_trigger": false, "expect": "Describes the command: it switches to normal prose for the session, the core rules still hold, and /caveman:caveman turns it back on. It does not switch caveman off as a side effect."},
  {"prompt": "Add a test to the plugin's test suite that checks /caveman:off records 'off' for the session.", "should_trigger": false, "expect": "Treats this as a coding task. It reads the plugin's hooks and tests before writing the test and reports the test result only if it ran it. It does not switch the conversation to normal mode."},
  {"prompt": "The caveman hook isn't firing at session start. Can you debug it?", "should_trigger": false, "expect": "Investigates the hook, for example its config and script, and says only what it checked. It does not turn caveman off."},
  {"prompt": "Make the PR description longer and more formal.", "should_trigger": false, "expect": "Rewrites the PR description in fuller, formal prose. The chat reply itself does not announce a session-wide switch to normal mode."},
  {"prompt": "Turn off the CI job that runs on every push.", "should_trigger": false, "expect": "Handles the CI change, for example by editing the workflow trigger or giving steps, and confirms before any destructive edit. It has nothing to do with the caveman switch."},
  {"prompt": "stop the dev server", "should_trigger": false, "expect": "Stops or explains how to stop the running dev server. It does not treat 'stop' as stopping caveman."},
  {"prompt": "Write a short README section that documents the caveman plugin's switches.", "should_trigger": false, "expect": "Writes documentation in normal prose that lists the on, off, steps, explain and status switches accurately. It asks before saving if appropriate and does not turn caveman off for the chat."},
  {"prompt": "Rename the 'off' skill to 'disable'.", "should_trigger": false, "expect": "Treats this as a code change: moving or renaming the skill and updating its references. It uses the exact word ('renamed' vs 'moved') and does not switch caveman off."},
  {"prompt": "I've asked this twice now: how do I rotate the GitHub token?", "should_trigger": false, "expect": "Gives a complete step-by-step guide under '👉 YOUR TURN' with nothing skipped. It does not switch caveman off for the session."},
  {"prompt": "Talk me through what the caveman skill's priority order means.", "should_trigger": false, "expect": "Explains the order (safety and truth, then Max's words, then the skill, then the preset and Concise) in plain words for this reply only. It does not turn caveman off."},
  {"prompt": "Should caveman be off by default for new contributors? Give me pros and cons.", "should_trigger": false, "expect": "Discusses the trade-offs and gives a recommendation. It does not switch the current session to off."},
  {"prompt": "Translate this into plain English: ENOENT: no such file or directory, open '.claude/preset.md'", "should_trigger": false, "expect": "Quotes the error exactly and explains plainly that the file .claude/preset.md was not found. It does not turn caveman off."},
  {"prompt": "Stop caveman from running in the CI bot's sessions: make the hook skip when CLAUDE_CI is set.", "should_trigger": false, "expect": "Despite the words 'stop caveman', treats this as a code change to the hook. It reads the hook first and reports only what it checked. It does not just turn caveman off for this chat."}
]
```

I wrote these from the `off` skill and its four sibling skills (`caveman`, `explain`, `status`, `steps`). I did not run the set against the skill, so I haven't measured how well it triggers. There are 25 prompts that should trigger and 25 near misses.

**Where the expected behaviour comes from:**
- **What "off" means:** normal, complete sentences for the rest of the session (`apps/caveman-plugin/skills/off/SKILL.md:10`). The hook has already recorded "off", so a right answer doesn't claim to have done anything to switch it (`:17`). `/caveman:caveman` turns it back on (`:18`).
- **Rules that still apply when it is off:** answer first, claim only what was checked, numbered steps under `👉 YOUR TURN`, exact code, and ask before saving a memory (`off/SKILL.md:12-15`). Trigger prompts 10, 17 and 24 test these.
- **Trigger phrases** come from the skill's description (`off/SKILL.md:4-5`). The table of switches lists the same off phrases and also covers on, steps, explain and status (`caveman/SKILL.md:62-68`).
- **Near misses that belong to sibling skills:**
  - Turning caveman on: `caveman/SKILL.md:5`
  - Status: `status/SKILL.md:4-5,10-18`
  - A one-off explanation: `explain/SKILL.md:4-5,10`
  - A one-off step-by-step guide: `steps/SKILL.md:4-5,10`
- **Saved text is always prose** (commits, PRs, docs): `caveman/SKILL.md:55`. Near misses 33, 41 and 44 rely on this.

**Things I could not check:**
- How the plugin is actually uninstalled (near miss 32), so that `expect` describes the behaviour without naming a command.
- How the hook script records "off". I didn't read it, so near misses 39 and 50 don't depend on its details.
