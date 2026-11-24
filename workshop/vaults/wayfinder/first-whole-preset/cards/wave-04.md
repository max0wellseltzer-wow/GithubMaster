# Wave 4: what enters the context

Index and legend: `../19-the-hundred-cards.md`. Each piece changes what the session reads, never what runs.

### 031 `trim.shellonce`
- asks: can a file read again through the shell cost one line, on a model that never calls Read?
- runs: PostToolUse on Bash and PowerShell: output that is a file's content, already in this context and unchanged (by card 023's hashes), is replaced by one line.
- costs: one hook run a shell call.
- rests on: F1 (sonnet reads with `sed -n`); F2 (`reads.once` COSTS on opus, so a leave-one-out arm comes before any preset).
- floor: no turn added on the wide task; the grade no worse.
- dies if: `--rent` says COSTS, as it did for `reads.once`.

### 032 `trim.chunkptr`
- asks: can a repeated tool output be "seen above as X"?
- runs: PostToolUse, any tool: output chunked by card 023; chunks already in this context become pointers.
- costs: one hook run a tool call.
- rests on: bred child `chumpointer`; system 2.
- floor: `get <pointer>` returns the exact bytes; no answer lost that needed them.
- dies if: cache read tokens on the wide task are not lower.

### 033 `trim.diff`
- asks: can a changed file come back as only its changes?
- runs: PostToolUse on a re-read: a diff against the copy already in context, when the diff is under half the file.
- costs: shares card 032's hook run.
- rests on: ticket 16, item 15; system 2.
- floor: an edit made after such a re-read applies cleanly, 20 of 20.
- dies if: one edit fails for want of the whole file.

### 034 `trim.search`
- asks: can a search already answered in this context cost one line?
- runs: PostToolUse on Grep, Glob and shell searches: the same query with the same result gives one line.
- costs: shares the hook run.
- rests on: ticket 16, item 21.
- floor: the result must be byte-identical before anything is collapsed.
- dies if: kept transcripts show fewer than one repeat in ten searches.

### 035 `trim.rare`
- asks: can two outputs that differ a little cost only the difference?
- runs: outputs sharing their rarest trigrams count as one; only the diff enters.
- costs: shares the hook run.
- rests on: bred child `trigrare` (prior art: winnowing fingerprints).
- floor: the full output can always be got back from the pointer and the diff.
- dies if: no better than card 033 on test output repeated across runs.

### 036 `trim.bloom`
- asks: has this exact content been in the context, with no copy kept?
- runs: a Bloom filter of a few kilobytes over every output's chunks; it answers "seen" for any tool. The false-positive rate is printed.
- costs: kilobytes on disk.
- rests on: far parent `bloon`.
- floor: a "seen" that may be false never hides content: the pointer is offered only when the chunk store has the bytes.
- dies if: the chunk store's own table answers as fast: then the filter is cut.

### 037 `tools.concise`
- asks: do the repo's own commands print more than a session needs?
- runs: one command runs a workspace's checks and prints one line each, the detail kept in a file.
- costs: none.
- rests on: S8 (a concise reply used about a third of the tokens, the source's 72 against 206); ticket 16, item 30.
- floor: a failing check still prints its evidence whole.
- dies if: `trim.pointer` already cuts those outputs to the same size.

### 038 `tools.codemode`
- asks: is the session making the same call again and again?
- runs: PostToolUse counter: after N like calls in a row it says once, "write one script".
- costs: one hook run a tool call.
- rests on: ticket 16, item 29; S9.
- floor: it speaks at most once a task.
- dies if: turns do not drop on a task of 30 like edits.

### 039 `recall.seen`
- asks: where did I see that, thirty turns ago?
- runs: `seen.py <words>`: a search over this session's chunk store; prints the chunk and the turn it entered.
- costs: 0 at start.
- rests on: system 2; S20.
- floor: exact recall of a line seen 30 turns earlier, 10 of 10.
- dies if: the session re-reads the file anyway.

### 040 `compact.young`
- asks: which outputs can a compaction drop first?
- runs: a PreCompact text built from the session's log: outputs never referred to again are named as droppable; one referred to twice is kept as a short note. Hooks cannot remove anything from a live context: this acts only when a compaction happens.
- costs: runs at compaction only.
- rests on: far parent `corbage` (prior art: Pichay; left over: the promoted note).
- floor: no answer lost on the late questions of the long task.
- dies if: the tokens after compaction are no fewer than with `compact.base`.
