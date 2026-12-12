# Wave 26: what a handoff keeps, joins and hides

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 251 `handoff.ask`
- bred: `[found]` x `sleep.handoff`, crossover (both write what was done; neither lists what is still open)
- asks: what question did the last session leave open?
- runs: Stop hook scans the last 40 turns for lines ending in `?` with no answer after and writes them under `open:`; SessionStart prints them.
- costs: under 300 bytes at start; 2 hook runs.
- rests on: `[found]`, `sleep.handoff`.
- floor: finds 9 of 10 planted open questions.
- dies if: open questions are already in the summary text.

### 252 `compact.numbers`
- bred: `compact.probe` x `compaction-loss-diff`, mediant (probe asks if facts survive; the diff lists what was lost; this checks only figures)
- asks: did every number and path survive the compaction?
- runs: SessionStart (`compact`) compares numbers, paths and hashes seen before with the summary; prints the missing, max 10.
- costs: under 250 bytes after compaction.
- rests on: `compact.probe`, `compaction-loss-diff`.
- floor: no false miss on a number the summary holds (0 in 100).
- dies if: numbers lost are not used again later in the session.

### 253 `packet.order`
- bred: `packet.brief` x `handoff-loadout-size`, heterosis (the brief lists; the size piece weighs; the child orders by need per byte)
- asks: which named file should the next session read first?
- runs: `order.py HANDOFF.md`: ranks named files by times referred to in the handoff divided by size; prints the order.
- costs: 0 at start; one run.
- rests on: `packet.brief`, `handoff-loadout-size`.
- floor: same file set, only reordered (exact).
- dies if: sessions already read in an order that costs no more tokens.

### 254 `handoff.hash`
- bred: `handoff-link-census` x restic, grafting (far: a backup tool names data by hash; a handoff names files by path, which can change)
- asks: is the file named in the handoff the same file the writer saw?
- runs: `hash.py stamp|check HANDOFF.md`: appends `sha:8` to each named path; `check` lists the ones whose hash changed.
- costs: 0 at start; one run.
- rests on: `handoff-link-census`, restic (far).
- floor: flags every one of 20 edited files and none of 20 untouched.
- dies if: git log since the handoff gives the same list as cheaply.

### 255 `compact.echo`
- bred: `compact.young` x `cache.handoff`, crossover (young keeps recent turns; the cache piece keeps the prefix; the child re-injects the last user request word for word)
- asks: what exactly did the user last ask, after the summary reworded it?
- runs: SessionStart (`compact`) injects the last user prompt verbatim from the transcript, capped at 600 bytes.
- costs: up to 600 bytes after compaction; 1 hook run.
- rests on: `compact.young`, `cache.handoff`.
- floor: bytes equal the original prompt (exact).
- dies if: the summary already quotes the last request.

### 256 `packet.merge`
- bred: `packet.pair` x git merge, conjugation (far: version control merges two lines of work with a common base; two parallel sessions leave two packets)
- asks: what do two packets from parallel sessions agree on, and where do they clash?
- runs: `merge.py A B`: takes lines in both, lists lines in only one, and prints clashes where the same key has two values.
- costs: 0 at start; one run.
- rests on: `packet.pair`, git merge (far).
- floor: finds all 10 planted clashes; invents none.
- dies if: parallel sessions are rare here.

### 257 `handoff.redact`
- bred: `sleep.handoff` x secret scanning, grafting (far: security scanners find keys by pattern; a handoff is copied to places a key must not go)
- asks: does the handoff contain a key, token or password?
- runs: Stop hook (or `redact.py FILE`) matches 8 key patterns and masks them as `[redacted:kind]` before the handoff is written.
- costs: 0 at start; one run per write.
- rests on: `sleep.handoff`, secret scanning (far).
- floor: catches all 8 planted keys; changes no other byte.
- dies if: the workspace already blocks keys earlier, so none reach a handoff.

### 258 `compact.budget`
- bred: `compact.base` x `handoff-loadout-size`, mediant (base compacts; the size piece measures; the child says how big the summary may be)
- asks: how many bytes should this summary be?
- runs: PreCompact hook prints a target size: the load the next task needs, from the files named in the last 20 turns, plus a margin.
- costs: about 120 bytes at compaction.
- rests on: `compact.base`, `handoff-loadout-size`.
- floor: target within 25 percent of the bytes the next 10 turns read.
- dies if: a fixed size does as well on the wide task.

### 259 `packet.scar`
- bred: `packet.fix` x `drift-ledger-carry`, crossover (the fix piece records repairs; the ledger carries tags; the child carries commands that failed and why)
- asks: which commands already failed here, so the next session does not retry them?
- runs: PostToolUse hook (matcher `Bash`) logs a command and its first error line on a non-zero exit; SessionStart prints the last 5.
- costs: about 400 bytes at start; one run per Bash call.
- rests on: `packet.fix`, `drift-ledger-carry`.
- floor: logs 100 percent of non-zero exits in 50 runs; no log on exit 0.
- dies if: next sessions retry the same failures at the same rate.

### 260 `handoff.clock`
- bred: `sleep.handoff` x calendar parsing, grafting (far: a date parser turns words into dates; a handoff written "tomorrow" is wrong the next day)
- asks: what date does "today", "tomorrow" or "last week" in the handoff mean?
- runs: `clock.py HANDOFF.md`: rewrites relative day words to `YYYY-MM-DD` using the file date; prints each change.
- costs: 0 at start; one run.
- rests on: `sleep.handoff`, calendar parsing (far).
- floor: changes only day words (diff shows no other byte).
- dies if: handoffs already use absolute dates.

## Culled in waves 25-26
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| handoff.summarize | `[found]` x `packet.brief`, crossover | not buildable: needs a model |
| compact.semantic | `compact.probe` x embeddings, grafting | not buildable: needs a model |
| packet.sync | `packet.state` x rsync, conjugation | not buildable: needs a network |
| handoff.priority | `packet.brief` x `[found]`, mediant | depression: thinner than both |
| compact.tag | `compact.seal` x `compact.window`, crossover | sterile: `compact.seal` lightly edited |
| packet.diff | `packet.delta` x `packet.parity`, crossover | duplicate of packet.delta |
| handoff.sha | `spore-handoff` x `handoff-link-census` | duplicate of handoff.hash |
| compact.rank | `compact.young` x `compact.drop` | sterile: one parent edited |
| packet.compress | `packet.state` x zlib | depression: bytes at start are not the cost |
| handoff.graph | `handoff-link-census` x graphify | duplicate of graphify map |
| compact.replay | `compact.base` x session replay | not buildable: needs a model |
| packet.vote | `packet.pair` x `packet.parity`, heterosis | mimicry: borrows the name only |
| handoff.tone | `sleep.handoff` x style check | not buildable: needs a model |
| cache.pack | `cache.handoff` x `spore-handoff` | duplicate of cache.handoff |
| compact.timer | `compact.window` x cron | depression: compaction is not on a timer |
| packet.sign | `spore-handoff` x gpg | not buildable: new external program |
| handoff.diffstat | `[found]` x git diff | duplicate of packet.delta |
| compact.mirror | `compact.indra` x `compact.seal` | sterile: one parent edited |
| packet.whisper | `sleep.handoff` x chat | mimicry: borrows the name only |
| handoff.audit | `handoff-link-census` x `packet.receipts` | duplicate of handoff.census |

Survival: 20 of 40 candidates (50%).
