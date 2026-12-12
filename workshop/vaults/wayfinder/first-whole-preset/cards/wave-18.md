# Wave 18: routing subagents: limits, records and resumes

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 171 `route.rolecard`
- bred: `subagents.lean` x `subagent-brief-memory`, grafting (lean trims by hand; brief-memory names minimum files; the child keeps a card per role, listing the files and rules that role needs)
- asks: what is the minimum a reviewer, a searcher or a builder worker needs?
- runs: `rolecard.py <role>` prints the card from `route/roles.toml` (files, rules, at most 500 bytes); a PreToolUse `Task` hook adds it when the brief names the role.
- costs: one hook run per spawn; card at most 500 bytes.
- rests on: subagents.lean; brain `subagent-brief-memory`.
- floor: right answers no worse on the wide task.
- dies if: spawns with a card need follow-up questions more often than spawns without, over 20 spawns.

### 172 `route.dupspawn`
- bred: `route.dispatch` x `route.cardpatch`, mediant (dispatch sends, cardpatch rewrites; the child hashes each brief and stops the same job being sent twice)
- asks: was this exact job already sent in this session?
- runs: PreToolUse matcher `Task`: SHA-256 of the brief with ids and spaces removed, kept in `scratch/route/seen.txt`; a repeat exits 2 with the earlier id.
- costs: one hook run per spawn; 0 at start.
- rests on: route.dispatch; route.cardpatch.
- floor: no first-time brief blocked (0 in 100).
- dies if: repeats are under 2% of spawns over 50 sessions, so nothing is saved.

### 173 `route.returncap`
- bred: `route.reader` x `subagents.lean`, heterosis (reader shapes the return after it lands; lean shapes the brief before; the child caps the return itself and spills the rest to a file)
- asks: can a long report be cut to its head and kept whole on disk?
- runs: SubagentStop: if the report is over 3,000 bytes, saves it to `scratch/route/returns/<id>.md` and the parent sees the first 1,500 bytes plus the path.
- costs: one hook run per subagent stop; 0 at start.
- rests on: route.reader; subagents.lean.
- floor: the full text is byte-for-byte on disk; right answers on the wide task no worse.
- dies if: the parent opens the spilled file in more than 30% of cases.

### 174 `route.handoff`
- bred: `model-at-resume-check` x `subagent-brief-memory`, mediant (resume-check names the model; brief-memory names the files; the child writes both into a one-page note before a compaction)
- asks: what does the next turn need to know about who is doing what?
- runs: PreCompact: writes `scratch/route/handoff.md` (model, effort, open subagents, files each was given; at most 800 bytes); SessionStart on `compact` prints it.
- costs: two hook runs per compaction; at most 800 bytes after it.
- rests on: brain `model-at-resume-check`, `subagent-brief-memory`.
- floor: questions on open helpers after a compaction answered right no less than without.
- dies if: answers after compaction are no better than without the note on the long task.

### 175 `route.scopefence`
- bred: `approval-under-delegation-gap` x `route.reader`, pollination (the gap skill finds unrecorded delegated decisions; reader never limits writes; the child bounds where a worker may write)
- asks: did a worker write outside the paths its brief named?
- runs: PreToolUse matcher `Write|Edit` with an agent id: compares the path with the paths in the delegation row; outside it prints a flag (or exits 2 in strict mode).
- costs: one hook run per write in a subagent; 0 at start.
- rests on: brain `approval-under-delegation-gap`; route.reader.
- floor: a worker's in-scope writes never blocked (0 in 200).
- dies if: no worker writes out of scope in 50 spawns, so there is nothing to catch.

### 176 `route.retrylimit`
- bred: `route.bargain` x `broadcast-spawn`, meiosis (bargain picks a cheaper try; broadcast-spawn spawns again on failure; the child bounds retries per job)
- asks: has this job been retried more than twice?
- runs: SubagentStop: if the report holds a fail marker, adds one to the job's count in `scratch/route/retries.tsv`; at 3 it prints stop and ask.
- costs: one hook run per subagent stop; 0 at start.
- rests on: route.bargain; brain `broadcast-spawn`.
- floor: no first or second retry blocked.
- dies if: over 30 jobs, third retries succeed more than a third of the time.

### 177 `route.tierbook`
- bred: `agent-model-effort-ladder` x `route.helpcost`, crossover (the ladder is a method; helpcost holds prices; the child keeps one book of measured rows (job, model, effort, cost, passed) and answers from it)
- asks: for this kind of job, what has each setting cost and did it pass?
- runs: `tierbook.py add|show <job>`: a TSV `route/tierbook.tsv`; show prints the cheapest passing row.
- costs: 0 at start; disk only.
- rests on: brain `agent-model-effort-ladder`; route.helpcost.
- floor: show never names a setting that failed (0 in 100).
- dies if: with 30 rows, show picks a setting that later fails more than 10% of the time.

### 178 `route.resumepin`
- bred: `model-at-resume-check` x `route.allowance`, symbiogenesis (resume-check warns; allowance counts; the child pins the budget to the model so a resume on a dearer model shows the new rate)
- asks: did the cost rate change when this session resumed?
- runs: SessionStart `resume`: reads the stamp and a price table `route/prices.json`, prints the ratio when the rate differs by 20% or more.
- costs: one hook run at resume; at most 150 bytes.
- rests on: brain `model-at-resume-check`; route.allowance.
- floor: silent on equal rates (0 false in 20).
- dies if: the ratio it prints differs from the bill by over 10%.

### 179 `route.cwdpin`
- bred: `subagent-preamble` x `route.pool`, pollination (the preamble hands rules; pool hands helpers; the child hands each helper the exact working directory and absolute paths)
- asks: do workers get absolute paths, so none works in the wrong folder?
- runs: PreToolUse matcher `Task`: rewrites bare relative paths found in the brief into absolute ones under the cwd (only those that exist), logs each.
- costs: one hook run per spawn; 0 at start.
- rests on: brain `subagent-preamble`; route.pool.
- floor: only paths that exist are rewritten (0 wrong in 100).
- dies if: wrong-folder errors from workers are not fewer than without it over 20 spawns.

### 180 `route.readonce`
- bred: `route.reader` x `subagent-loadout-trim`, grafting (reader trims what the parent reads; loadout-trim trims what the worker gets; the child stops the worker re-reading what the parent read)
- asks: did the parent already read this file, so the worker need not?
- runs: PreToolUse matcher `Task`: lists files in the brief the parent read this session (from the transcript) and offers the digest path instead.
- costs: one hook run per spawn; 0 at start.
- rests on: route.reader; brain `subagent-loadout-trim`.
- floor: right answers no worse on the wide task.
- dies if: fewer than 10% of briefs contain a file the parent already read, over 20 spawns.

## Culled in waves 17-18
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `route.askmodel` | route.ladder x openrouter-model-routing, crossover | not buildable: needs a model call to classify |
| `route.latency` | route.dispatch x openrouter-model-routing, pollination | not buildable: needs network timings |
| `route.fallbackchain` | route.ladder x openrouter-model-routing, grafting | not buildable: needs a second provider |
| `route.preamble2` | subagent-preamble x subagent-preamble, mutation | sterile: one parent lightly edited |
| `route.briefmemo` | subagent-brief-memory x route.dispatch, crossover | mimicry: borrows brief-memory's name only; route.briefsize does the work |
| `route.trimall` | subagent-loadout-trim x subagents.lean, symbiogenesis | depression: thinner than subagents.lean |
| `route.approvalgate` | approval-under-delegation-gap x route.allowance, grafting | duplicate of route.delegid |
| `route.laddervote` | route.ladder x agent-model-effort-ladder, heterosis | sterile: ladder with its skill's name |
| `route.parallelplan` | broadcast-spawn x route.pool, crossover | duplicate of route.fanout |
| `route.autocheapen` | route.bargain x route.ladder, mediant | depression: bargain already lowers the try |
| `route.modelswitch` | route.dispatch x model-at-resume-check, reassortment | not buildable: a hook cannot change the session model |
| `route.costforecast` | route.allowance x route.helpcost, mediant | depression: thinner than helpcost, no measured input |
| `route.effortdial` | agent-model-effort-ladder x route.twophase, grafting | not buildable: a hook cannot set effort |
| `route.briefscore` | subagent-brief-memory x subagent-preamble, meiosis | depression: score has no ground truth, thinner than route.briefsize |
| `route.tidal` | route.pool x tide tables (unrelated field), far crossover | not buildable: no data and no tie to spawning |
| `route.sourdough` | route.ladder x sourdough starter feeding (far), far crossover | mimicry: borrows the name; no mechanism that beats the ladder |
| `route.metronome` | route.allowance x metronome pacing (far), far crossover | depression: a timer adds nothing a counter lacks |
| `route.mapreduce` | route.pool x map-reduce (far), far crossover | not buildable: needs a merge step with a model |
| `route.silentmodel` | route.reader x model-at-resume-check, heterosis | sterile: reader lightly edited |
| `route.repeatreport` | route.echo x route.returncap, mediant | duplicate of route.returncap |

Survival: 20 of 40 candidates (50%).
