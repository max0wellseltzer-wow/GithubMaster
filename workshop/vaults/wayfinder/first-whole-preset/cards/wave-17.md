# Wave 17: routing subagents: who gets the job, what it is told, what comes back

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 161 `route.briefsize`
- bred: `route.dispatch` x `subagent-brief-memory`, heterosis (it checks size and needed files in one gate; dispatch only routes, brief-memory only audits after the fact)
- asks: how many bytes is this subagent brief, and does it name the files the job needs?
- runs: PreToolUse, matcher `Task`: counts brief bytes, flags a brief over 4,000 bytes or with no file path in it, prints one line; writes `scratch/route/briefs.tsv`.
- costs: one hook run per spawn; 0 at start.
- rests on: route.dispatch; brain `subagent-brief-memory`.
- floor: right answers on the wide task, no worse; spawns not blocked, only flagged.
- dies if: briefs flagged by it are not later re-sent with a fix more often than unflagged ones, over 20 spawns.

### 162 `route.stamp`
- bred: `route.ladder` x `model-at-resume-check`, crossover (ladder picks a setting but never records it; resume-check records nothing at start; the child stores and compares)
- asks: was this resumed session started on the model and effort the job was priced for?
- runs: SessionStart (all sources): writes model and effort to `scratch/route/stamp.json`; on source `resume` prints one line naming a mismatch with the stamp.
- costs: one hook run at start; about 200 bytes printed only on mismatch.
- rests on: route.ladder; brain `model-at-resume-check`.
- floor: no extra bytes on a clean resume; no false mismatch in 20 resumes.
- dies if: the mismatch line never changes what the user does in 10 resumes.

### 163 `route.preamble`
- bred: `subagents.lean` x `subagent-preamble`, grafting (lean already trims what a worker gets; the preamble adds the rules once, in one fixed block, so no brief repeats them)
- asks: does every subagent get the session's rules once, and nothing else extra?
- runs: PreToolUse, matcher `Task`: if the brief lacks the marker line, prepends a block read from `route/preamble.txt` (capped 600 bytes) through updatedInput.
- costs: one hook run per spawn; block of at most 600 bytes per spawn.
- rests on: subagents.lean; brain `subagent-preamble`.
- floor: right answers on the wide task no worse; bytes per spawn up by at most 600.
- dies if: spawns with the block break the rules (heredoc writes, wrong paths) no less often than spawns without it, over 20 spawns.

### 164 `route.pastecap`
- bred: `subagents.base` x `subagent-loadout-trim`, crossover (base passes the brief through; loadout-trim says paste less; the child finds pasted blocks and names the path to send instead)
- asks: is the brief pasting file text the worker could read itself?
- runs: PreToolUse, matcher `Task`: finds fenced blocks or runs of over 40 lines in the brief that match a file under the cwd; prints the path and the saved bytes.
- costs: one hook run per spawn; 0 at start.
- rests on: subagents.base; brain `subagent-loadout-trim`.
- floor: right answers no worse on the wide task.
- dies if: saved bytes over 20 spawns are under 5% of brief bytes.

### 165 `route.fanout`
- bred: `route.pool` x `broadcast-spawn`, pollination (pool holds helpers; broadcast-spawn spawns many with no cap; the child counts live spawns and stops the runaway)
- asks: how many subagents are running now, and is that over the cap?
- runs: PreToolUse matcher `Task` adds one to a counter file; SubagentStop takes one off; over the cap (default 6) it exits 2 with one line.
- costs: two small hook runs per spawn; 0 at start.
- rests on: route.pool; brain `broadcast-spawn`.
- floor: no legitimate batch of 6 or fewer blocked.
- dies if: it blocks a batch the user wanted in 10 sessions, or the counter drifts by more than 1 after 50 spawns.

### 166 `route.survival`
- bred: `broadcast-spawn` x `route.helpcost`, heterosis (helpcost prices one helper; broadcast-spawn reports survival; the child prints survived/spawned and cost per survivor)
- asks: of the helpers spawned this session, how many produced a kept result, and at what cost each?
- runs: SubagentStop appends one row (id, bytes returned, kept yes/no from a marker in the report) to `scratch/route/survival.tsv`; `survival.py` prints the rate and bytes per kept result.
- costs: one hook run per subagent stop; 0 at start.
- rests on: route.helpcost; brain `broadcast-spawn`.
- floor: reads only; no change to answers.
- dies if: the printed rate differs from a hand count by more than 1 in 20 rows.

### 167 `route.echo`
- bred: `route.reader` x `subagent-preamble`, crossover (reader makes the parent read a report cheaply; the preamble tells the worker its format; the child checks the report matched the format)
- asks: did the worker report in the length and shape its brief asked?
- runs: SubagentStop: compares report lines to the `at most N lines` in the brief (read from the transcript) and prints one line when it is over.
- costs: one hook run per subagent stop; 0 at start.
- rests on: route.reader; brain `subagent-preamble`.
- floor: no report altered or dropped.
- dies if: over 20 subagents, the over-length reports it flags are not larger on average than the others.

### 168 `route.delegid`
- bred: `approval-under-delegation-gap` x `route.dispatch`, symbiogenesis (dispatch sends work but leaves no id; the gap skill lists delegation ids after the fact; the child stamps each spawn with an id at the moment)
- asks: which delegation was this decision made under?
- runs: PreToolUse matcher `Task`: writes a row (id, time, first 80 bytes of brief, model) to `scratch/route/delegations.tsv` and adds `[d:<id>]` to the brief.
- costs: one hook run per spawn; 12 bytes added to each brief.
- rests on: route.dispatch; brain `approval-under-delegation-gap`.
- floor: right answers no worse; ids unique over 1,000 spawns.
- dies if: a later tool call cannot be traced to an id by `grep` on the file in 10 spawn trees.

### 169 `route.cheapfirst`
- bred: `route.ladder` x `openrouter-model-routing`, far crossover (ladder is a fixed table; the routing skill classifies by task kind; the child classifies a prompt by words and prints the cheapest setting that kept the result)
- asks: for this prompt, what is the cheapest model and effort the ladder says held the answer?
- runs: UserPromptSubmit: counts verbs (find, list, rename vs design, debug) and long-word ratio, looks up `route/ladder.json`, prints one line of at most 120 bytes.
- costs: one hook run a prompt; at most 120 bytes.
- rests on: route.ladder; brain `agent-model-effort-ladder`, found skill on OpenRouter routing.
- floor: right answers no worse than the always-top setting on the wide task, cost lower.
- dies if: its pick matches the setting a human picks in under 14 of 20 prompts.

### 170 `route.stoploss`
- bred: `route.allowance` x `subagent-loadout-trim`, mediant (allowance caps a session; trim prices a worker; the child cuts a single worker off at its own cap)
- asks: has this one subagent used more than its share?
- runs: PostToolUse inside a subagent: sums tool-result bytes per agent id in `scratch/route/spend.tsv`; over the cap (default 60,000 bytes) prints one stop line.
- costs: one hook run per tool call in a subagent; 0 at start.
- rests on: route.allowance; brain `subagent-loadout-trim`.
- floor: no worker that finishes under the cap is touched.
- dies if: workers over the cap do not finish with right answers less often than those under it, over 20 spawns.
