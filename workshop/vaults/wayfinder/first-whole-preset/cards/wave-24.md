# Wave 24: trim, tools, reads: what enters the context (part 2)

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 231 `trim.ansi`
- bred: `trim.quiet` x `trim.echo`, crossover (trim.quiet drops banners and trim.echo drops echoed input; neither removes colour codes or progress bars, which the child does)
- asks: how many bytes of output are only terminal control?
- runs: PostToolUse, matcher `Bash`. Strips ANSI escapes and keeps only the last state of each carriage-return line.
- costs: one hook run per Bash call
- rests on: trim.quiet, trim.echo
- floor: text outside escapes is unchanged byte for byte on 100 outputs.
- dies if: saved bytes are under 2 percent over 20 sessions.

### 232 `trim.jsonkeys`
- bred: `trim.novel` x `tools.codemode`, grafting (trim.novel keeps new lines; codemode keeps results out of the context; the child keeps the shape of a big JSON result and its first item)
- asks: what is the shape of this big JSON?
- runs: PostToolUse, matcher `Bash|mcp__.*`, JSON over 6,000 bytes. Replaces it with keys, types, array lengths and the first item, and stores the whole at `scratch/json/<hash>.json`.
- costs: one hook run per big result
- rests on: trim.novel, tools.codemode
- floor: every key path in the original is listed in the skeleton; 0 missing in 50 files.
- dies if: the model fetches the stored whole in more than half of the cases.

### 233 `tools.price`
- bred: `tools.core` x `context-audit`, heterosis (tools.core names the keepers; context-audit says what is wasteful in prose; the child prints one number per tool, in bytes at start)
- asks: what does each tool cost me before I type?
- runs: `price.py`: reads the settings and the tool list and prints bytes per tool, biggest first, with the sum.
- costs: 0 at start
- rests on: tools.core; brain `context-audit`
- floor: the sum is within 5 percent of the measured start size on 5 workspaces.
- dies if: a hand count by `wc -c` is as quick and as exact.

### 234 `reads.samefile`
- bred: `reads.once` x `trim.paths`, conjugation (reads.once keys on the path text; trim.paths shortens paths; the child resolves `./a`, `a/../a` and symlinks to one key, so spelling cannot hide a repeat)
- asks: is this the file I already read under another spelling?
- runs: PreToolUse, matcher `Read`. Resolves with `os.path.realpath`, then asks reads.once's table.
- costs: one hook run per Read
- rests on: reads.once, trim.paths
- floor: a file with a different real path is never called a repeat (0 in 200).
- dies if: fewer than 1 in 50 Reads are an alias repeat in real sessions.

### 235 `trim.generated`
- bred: `deny.base` x `trim.rare`, grafting (deny.base blocks by name; the child treats lock files, minified files and generated code as head-and-size only, since their lines are rare in no useful way)
- asks: does this file carry anything the model should read?
- runs: PreToolUse, matcher `Read`, files named `*.lock`, `*.min.*`, `*-lock.json`, or with a 'generated' mark in line 1-5. Returns the first 20 lines and the byte size.
- costs: one hook run per Read
- rests on: deny.base, trim.rare
- floor: the first 20 lines of any such file are still available (0 failures in 50).
- dies if: tasks that need a lock file's content are more than 1 in 20.

### 236 `trim.retry`
- bred: `trim.shellonce` x `trim.same`, crossover (shellonce stops a repeated command; trim.same a repeated output; the child spots the same command failing the same way and sends back the last 5 lines and the turn of the first failure)
- asks: is this the same failure again?
- runs: PostToolUse, matcher `Bash`, exit not 0. Hash of command and last 20 output lines; second hit returns a 6-line note.
- costs: one hook run per failed call
- rests on: trim.shellonce, trim.same
- floor: a changed command is never called a retry (0 in 100).
- dies if: failed commands repeat identically in fewer than 1 session in 10.

### 237 `trim.rows`
- bred: `trim.chunkptr` x `trim.blob`, crossover (chunkptr works on repeated blocks, blob on one big block; the child folds consecutive rows with the same first 12 characters into one row and a count)
- asks: can runs of alike rows be said once?
- runs: PostToolUse, matcher `Bash`, outputs over 3,000 bytes. Folds runs of 4 or more rows that share a prefix into `<row> x n`.
- costs: one hook run per long output
- rests on: trim.chunkptr, trim.blob
- floor: unfolding gives the original text in 100 of 100 outputs.
- dies if: bytes saved are under 5 percent on listings and logs.

### 238 `reads.limit`
- bred: `reads.outline` x `context-audit`, heterosis (reads.outline works only when a file has a parser; the child adds a `limit` to any Read that has none, so no file enters whole by accident)
- asks: did I mean to read the whole file?
- runs: PreToolUse, matcher `Read`, no `limit`, file over 400 lines. Sets `updatedInput.limit` to 400 and appends 'N lines more'.
- costs: one hook run per Read
- rests on: reads.outline; brain `context-audit`
- floor: a Read with a limit is untouched (0 changes in 200).
- dies if: the model re-reads the rest in more than half of the cases.

### 239 `tools.mcpgate`
- bred: `tools.connectors` x `zero-hits-bound`, heterosis (tools.connectors turns off a server by feel; the child turns it off only when it has had zero calls in K sessions, with the false-drop bound printed from the rule of three)
- asks: how sure am I that this server is not needed?
- runs: `mcpgate.py <transcripts> --k 30`: lists servers with 0 calls in K sessions and an upper bound of 3/K on the chance of a needed server being cut.
- costs: 0 at start; saves the server's schema bytes
- rests on: tools.connectors; brain `zero-hits-bound`
- floor: no server called even once in the K sessions is listed.
- dies if: a listed server is called in the next 10 sessions.

### 240 `trim.tree`
- bred: `trim.paths` x `trim.rare`, crossover (trim.paths shortens path strings; the child folds a listing (`ls -R`, `find`, `tree`) into directories with counts and shows the rare names)
- asks: what does this listing show beyond its shape?
- runs: PostToolUse, matcher `Bash`, listings over 3,000 bytes. Groups by directory, prints count and the 5 rarest extensions or names.
- costs: one hook run per listing
- rests on: trim.paths, trim.rare
- floor: the files a later Read names are found in the folded text or its stored whole in 50 of 50 tasks.
- dies if: the model asks for the full listing in more than 1 task in 5.

## Culled in waves 23-24
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `trim.dit` | trim.diff x trim.quiet, graft | duplicate of trim.diff |
| `reads.off` | trim.diff x reads.once, conjugation | mimicry (name only); folded into reads.since |
| `trim.dission` | trim.diff x telephoto-compression, symbiogenesis | sterile: trim.agebin is the same idea on trim.same |
| `noise-flooff` | trim.diff x noise-floor-run, meiosis | sterile: trim.noisefloor covers it |
| `ream.quiet` | trim.quiet x reads.once, reassortment | mimicry |
| `trim.ledger` | trim.quiet x hook-cost-ledger, symbiogenesis | duplicate of deny.priced / tools.price |
| `noisem.quiet` | trim.quiet x noise-floor-run, pollination | duplicate of trim.noisefloor |
| `reads.ossion` | reads.once x telephoto-compression, pollination | depression: thinner than trim.agebin |
| `trim.subshell` | trim.shell x subagent-loadout-trim, graft | not buildable: a hook cannot rewrite a worker's past output |
| `trim.cap` | trim.blob x trim.quiet, crossover | duplicate of trim.blob |
| `tools.order` | tools.core x hook-cost-ledger, crossover | not buildable: tool order is not set by a hook |
| `reads.stale` | reads.once x trim.same, crossover | duplicate of reads.since |
| `trim.hashnum` | trim.novel x trim.bloom, crossover | depression: thinner than both |
| `deny.secrets` | deny.base x context-audit, graft | duplicate of deny.base |
| `trim.chess` | trim.diff x chess-opening-book (far), mediant | not buildable: no measurable link to output |
| `reads.sourdough` | reads.once x sourdough-starter (far), pollination | mimicry (borrows a name only) |
| `trim.tide` | trim.quiet x tide-table (far), crossover | sterile: one parent lightly edited |
| `tools.orchard` | tools.lean x orchard-pruning (far), graft | sterile: restates tools.unused |
| `trim.wrap` | trim.echo x trim.quiet, crossover | depression: wrapping saves no bytes |
| `reads.twice` | reads.once x reads.outline, mediant | duplicate of reads.budget |

Survival: 20 of 40 candidates (50%).
