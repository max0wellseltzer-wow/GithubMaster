# Wave 23: trim, tools, reads: what enters the context (part 1)

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 221 `trim.agebin`
- bred: `trim.same` x `telephoto-compression`, symbiogenesis (trim.same pointers are one size at any age; the child shrinks a repeat more the older the first copy is, so it saves more bytes than a flat pointer)
- asks: how many bytes should a repeated output cost, given how long ago it was first seen?
- runs: PostToolUse, matcher `Bash|Read|Grep`. Reads the session's own seen-output table (hash, turn). Writes a pointer of 1 line if the copy is under 5 turns old, 1 short token if older, bins at 2, 4, 8, 16 turns.
- costs: one hook run per tool call, about 3 ms
- rests on: trim.same; brain `telephoto-compression` (geometric age bins)
- floor: no repeated output is turned into a pointer to something not in the context; 0 in 500 pointers.
- dies if: a flat pointer saves the same bytes on 5 long sessions.

### 222 `reads.budget`
- bred: `reads.outline` x `reads.once`, crossover (reads.outline always shortens, reads.once only skips repeats; the child lets the first reads run whole and shortens only after a byte budget is spent, so early work loses nothing)
- asks: how many file bytes may a session read whole before reads turn to outlines?
- runs: PreToolUse, matcher `Read`. Keeps a running total in `scratch/reads_spent.json`. Under N bytes it lets the Read pass; over N it hands back the outline.
- costs: one hook run per Read
- rests on: reads.outline, reads.once
- floor: the first 40 Reads of any task are unchanged; task pass rate not lower by more than 2 points on 10 tasks.
- dies if: a fixed outline-always rule passes the same tasks with equal or fewer bytes.

### 223 `reads.since`
- bred: `reads.once` x `trim.diff`, grafting (reads.once only says 'seen'; trim.diff only works on shell output; the child answers a re-read of a changed file with just the changed lines)
- asks: what changed in this file since I last read it?
- runs: PreToolUse, matcher `Read`. Keeps the last-read text per path in `scratch/reads/`. Same path, changed: returns a unified diff with 3 lines of context. Unchanged: one-line note.
- costs: one hook run per Read; disk of one copy per file
- rests on: reads.once, trim.diff
- floor: applying the diff to the old text rebuilds the file exactly; 0 misses in 200 edits.
- dies if: a diff is larger than the file in more than 1 case in 5.

### 224 `deny.priced`
- bred: `tools.unused` x `hook-cost-ledger`, heterosis (tools.unused counts calls only; the ledger prices only hooks; the child ranks each tool by schema bytes per call actually made and denies the worst)
- asks: which tools cost the most start bytes for the fewest calls?
- runs: `priced.py <transcripts>`: reads tool schema sizes and call counts from past transcripts, prints a table, writes a deny list that `deny.tools` installs.
- costs: 0 at start; the deny list shrinks the start
- rests on: tools.unused, deny.tools; brain `hook-cost-ledger`
- floor: no tool called 3 or more times in the last 20 sessions is on the deny list.
- dies if: the deny list saves fewer bytes than tools.unused alone on the same 20 sessions.

### 225 `trim.noisefloor`
- bred: `trim.quiet` x `noise-floor-run`, pollination (trim.quiet claims savings from one run; the child runs the same task twice untrimmed, and says a saving is real only if it is bigger than the gap between those two runs)
- asks: is this trim's saving larger than chance?
- runs: `noisefloor.py <trim name> <transcript A> <transcript B>`: prints bytes saved, bytes of run-to-run gap, and 'real' or 'noise'.
- costs: 0 at start
- rests on: trim.quiet; brain `noise-floor-run`
- floor: the verdict on a trim known to save nothing is 'noise' in 20 of 20 pairs.
- dies if: its verdicts flip on the same input twice.

### 226 `tools.subset`
- bred: `tools.lean` x `subagent-loadout-trim`, grafting (tools.lean trims the main session; the child trims what each spawned worker is offered, by the words in its task)
- asks: which tools does this worker need?
- runs: SubagentStart hook. Matches words of the worker prompt to tool names and keeps a short list; emits the list as context, never a block.
- costs: one hook run per spawn; about 120 bytes
- rests on: tools.lean; brain `subagent-loadout-trim`
- floor: every tool the worker called in 20 past spawns is on its list; 0 misses.
- dies if: start bytes of a worker fall by less than 10 percent.

### 227 `trim.headtail`
- bred: `trim.shell` x `trim.checkline`, crossover (trim.shell cuts the middle blindly and trim.checkline keeps only pass/fail lines; the child keeps head, tail and every line with an error word, so the cause survives)
- asks: what is the shortest output that still holds the cause of a failure?
- runs: PostToolUse, matcher `Bash`, outputs over 4,000 bytes. Keeps 20 first lines, 20 last lines and lines matching error, fail, traceback, warning, with line numbers.
- costs: one hook run per long output
- rests on: trim.shell, trim.checkline
- floor: the failing test name is in the kept text in 50 of 50 failing runs.
- dies if: kept text is longer than trim.shell's on the same 50 runs.

### 228 `reads.logtail`
- bred: `reads.fence` x `reads.search`, grafting (reads.fence only stops big reads; the child turns a big log read into its last N lines plus the lines matching the task words)
- asks: can a big log be read as its tail and its hits?
- runs: PreToolUse, matcher `Read`, file over 200 KB with a log extension. Rewrites to offset and limit for the tail and prints hit line numbers for words of the last prompt.
- costs: one hook run per Read
- rests on: reads.fence, reads.search
- floor: the line the task needed is in the tail or the hits in 20 of 20 log tasks.
- dies if: the model asks for the whole file again in more than 1 task in 5.

### 229 `trim.zipshare`
- bred: `suite-compression-redundancy` x `trim.same`, heterosis (trim.same acts on exact repeats; the suite skill measures repeat share by compressed size; the child finds near-repeats too and says which tool output carries the most)
- asks: which tool's outputs repeat the most in my sessions?
- runs: `zipshare.py <transcripts>`: zlib ratio of each tool's outputs against the session so far; prints a table, worst first.
- costs: 0 at start
- rests on: trim.same; brain `suite-compression-redundancy`
- floor: the table is the same on two runs of one input (byte for byte).
- dies if: its top tool is not the tool where trim.same later saves most.

### 230 `deny.widesearch`
- bred: `deny.base` x `reads.fence`, crossover (deny.base blocks named paths; reads.fence blocks big files; the child blocks a Grep or Glob that would return more than N hits and asks for a narrower one)
- asks: is this search too wide to be worth reading?
- runs: PreToolUse, matcher `Grep|Glob`. Runs a count-only search (stdlib walk, capped at 2 s) and denies over N hits with the count in the message.
- costs: one hook run per search; 0 at start
- rests on: deny.base, reads.fence
- floor: a search with under N hits is never denied (0 in 200).
- dies if: denials in more than 1 case in 10 are followed by the same search with a narrower word that finds the same hits.
