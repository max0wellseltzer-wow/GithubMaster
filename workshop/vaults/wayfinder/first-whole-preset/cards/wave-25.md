# Wave 25: what a handoff names, and whether it holds

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 241 `handoff.census`
- bred: `handoff-link-census` x `packet.receipts`, crossover (it counts the parts a handoff names and also checks each one on disk; each parent does half)
- asks: does every file, id and command the handoff names exist right now?
- runs: `census.py HANDOFF.md`: pulls every path and `sha:` token, tests each with `os.path.exists`, prints `named N, reachable M`, lists the misses. Also a Stop hook that runs it on the handoff file just written.
- costs: 0 at start; one run when a handoff is written.
- rests on: `handoff-link-census`, `packet.receipts`.
- floor: never calls a live path missing (0 in 200); under 1 s.
- dies if: a next session meets fewer than 1 dead reference per 20 handoffs without it.

### 242 `handoff.size`
- bred: `handoff-loadout-size` x `packet.brief`, mediant (the first measures the load a handoff asks for; the second caps the brief; the child cuts the named files to the cap)
- asks: how many bytes will the next session load if it follows this handoff?
- runs: `size.py HANDOFF.md --cap N`: sums the bytes of every named file, prints the total and the files to drop, largest first, until under the cap.
- costs: 0 at start; one script run.
- rests on: `handoff-loadout-size`, `packet.brief`.
- floor: the byte sum equals `wc -c` of the files (exact).
- dies if: handoffs in this repo already load under the cap, so it never fires.

### 243 `compact.lossdiff`
- bred: `compaction-loss-diff` x `compact.seal`, heterosis (the seal keeps a list but cannot say what the summary dropped; the diff says what dropped but keeps nothing)
- asks: which named things were in the transcript and are gone from the summary?
- runs: PreCompact hook saves the set of paths, ids and numbers in the transcript tail; SessionStart (matcher `compact`) diffs it against the summary and injects the lost names, capped at 400 bytes.
- costs: about 400 bytes after a compaction; 2 hook runs.
- rests on: `compaction-loss-diff`, `compact.seal`.
- floor: no false loss on a name still in the summary (0 in 100).
- dies if: the lost names, once shown, are not asked for again in the next 10 turns less often than without it.

### 244 `compact.flip`
- bred: `summary-flip-cadence` x `compact.probe`, grafting (probe tests what a summary kept; flip cadence finds a decision that reversed across summaries)
- asks: did a decision change between two compactions without anyone saying so?
- runs: `flip.py`: keeps the last row per decision name from each summary in `scratch/cadence.jsonl`; SessionStart (`compact`) prints names whose value changed.
- costs: under 300 bytes, only when a flip exists; 1 hook run.
- rests on: `summary-flip-cadence`, `compact.probe`.
- floor: finds all 10 planted flips in 10 chains; no flag on 10 unchanged chains.
- dies if: real flips are under 1 in 20 chains, so the card is mostly silent.

### 245 `spore.pack`
- bred: `spore-handoff` x `packet.state`, symbiogenesis (the spore carries files byte-exact but no state; the state packet has state but no files; fused they are one JSON)
- asks: can the next session start from one file with nothing else on disk?
- runs: `pack.py write|read`: writes thread, state and listed files into one JSON with a sha256 each; `read` restores them and refuses on a hash mismatch.
- costs: 0 at start; the JSON is read once on the next session.
- rests on: `spore-handoff`, `packet.state`.
- floor: round trip returns the same bytes on 100 files, CRLF and binary included.
- dies if: plain `git stash` or a branch carries the same state at the same size.

### 246 `drift.carry`
- bred: `drift-ledger-carry` x `sleep.handoff`, crossover (the ledger tags drift but ends with the session; the handoff survives but has no tags)
- asks: which claims did this session find drifted from the files, and does the next one know?
- runs: Stop hook appends rows `claim | file | verdict` from the session ledger to the handoff; SessionStart prints the open ones, capped at 300 bytes.
- costs: under 300 bytes at start; 2 hook runs.
- rests on: `drift-ledger-carry`, `sleep.handoff`.
- floor: every open row reaches the next session (0 lost in 50).
- dies if: next sessions re-check a carried claim anyway, so the cost is not saved.

### 247 `packet.stale`
- bred: `corpus-state-feed-check` x `packet.parity`, mediant (one compares a state feed with real files; the other compares two packets)
- asks: which lines of the state packet no longer match the files they describe?
- runs: `stale.py PACKET`: for each line naming a file, compares size or mtime recorded in the packet with disk; prints the stale lines.
- costs: 0 at start; one run on SessionStart if a packet exists.
- rests on: `corpus-state-feed-check`, `packet.parity`.
- floor: zero false stale on untouched files (0 in 200).
- dies if: git diff since the packet date shows the same set as fast.

### 248 `handoff.pins`
- bred: `[found]` x `compact.drop`, grafting (the handoff skill points at artifacts instead of copying; the drop piece removes text; the child drops text that an artifact already holds)
- asks: what in this summary is already stored in a file, so it can be a pointer?
- runs: `pins.py SUMMARY`: finds blocks of 3 or more lines that occur verbatim in a repo file and replaces each with `see path:lines`.
- costs: 0 at start; one script run.
- rests on: `[found]`, `compact.drop`.
- floor: the pointer resolves to the same lines (exact).
- dies if: under 5 percent of a summary is a copy of a file.

### 249 `compact.names`
- bred: `compact.window` x `compaction-loss-diff`, heterosis (the window keeps the last turns; the diff checks names; the child keeps every identifier seen, not just recent)
- asks: which identifiers (function, file, ticket) must the summary keep?
- runs: PreCompact hook prints the 30 most-used identifiers in the transcript as an instruction to keep them; one hook run.
- costs: about 300 bytes at compaction.
- rests on: `compact.window`, `compaction-loss-diff`.
- floor: after compaction at least 90 percent of the listed identifiers still appear.
- dies if: the summary already keeps them without the nudge.

### 250 `packet.expiry`
- bred: `packet.state` x logrotate, conjugation (far: a log tool ages lines out by date; a packet line gets a date and drops after N days)
- asks: which facts in the packet are too old to trust?
- runs: `expiry.py PACKET --days N`: lines carry `@YYYY-MM-DD`; older ones move under `expired:` and are not loaded.
- costs: 0 at start; a packet shrinks by what expired.
- rests on: `packet.state`, logrotate (far).
- floor: no live line moves (0 in 100).
- dies if: packets are rewritten each session, so nothing ever ages.

