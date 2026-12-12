# Wave 37: far crosses, part one: immunology, markets, auctions, viruses, information theory, ecology, law, linguistics, physics, games

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 361 `immune.clonal`
- bred: `watch.reverts` x `immunologist`, pollination (clonal selection: a failure seen twice is boosted, so a repeat gets the old fix, not a fresh guess; neither parent remembers a fix)
- asks: Has this exact failure happened before in this session, and what cured it?
- runs: PostToolUse, matcher `Bash`: hashes the command word plus the first error line; stores hash, fix (the next command that exits 0) in `scratch/clonal.tsv`. On the second sight it prints the stored fix in one line.
- costs: 0 at start; one small hook run per Bash call.
- rests on: `watch.reverts`, `immunologist`, `immune-memory`.
- floor: Right answers on the wide task not below the bare arm by more than 1 run in 10; added bytes under 200 per failure.
- dies if: The stored fix is wrong or unused on more than half of repeats in 10 logged failures.

### 362 `market.spread`
- bred: `budget.price` x `market-impact`, heterosis (a read is priced like a trade: the spread is bytes asked minus bytes needed, which neither parent shows)
- asks: How much more than the answer needs is this read costing?
- runs: PreToolUse, matcher `Read`: for a file over 8 KB with no offset or limit, prints one line: file size, an estimate of the lines the last Grep hit, and the suggested offset and limit.
- costs: 0 at start; one hook run per Read.
- rests on: `budget.price`, `market-impact`, `big-game-pricing`.
- floor: No task gets a wrong answer because a read was narrowed; wide task input bytes fall at least 10 percent.
- dies if: Wide task bytes read fall under 5 percent, or `reads.fence` already saves the same.

### 363 `auction.second`
- bred: `route.pool` x `big-game-pricing`, grafting (many hooks bid to inject; the winner pays the second bid, so honest bids are the best bid; neither parent has a price for attention)
- asks: When five pieces want the next 400 bytes of context, which wins?
- runs: UserPromptSubmit: reads `scratch/bids/*.json` (piece, bytes, value 0-100); sorts by value per byte; admits until a 400-byte slot is full; writes the losers and the clearing price to `scratch/bids/lost.log`.
- costs: About 300 bytes at start of each prompt, the slot; one hook run per prompt.
- rests on: `route.pool`, `big-game-pricing`, second-price auction.
- floor: Injected bytes per prompt never above the slot; right answers on the wide task not lower by more than 1 in 10.
- dies if: Total injected bytes with the auction are not at least 30 percent under the same pieces loaded unsorted.

### 364 `phage.induce`
- bred: `recent.files` x `phage-biologist`, conjugation (notes sleep in the file like a prophage and wake only when their trigger path is touched; a recent-files list only shows, it never sleeps a note)
- asks: Can a warning cost nothing until the day someone touches its file?
- runs: PreToolUse, matcher `Read|Edit|Write`: looks up the target path in `scratch/prophage.tsv` (glob, note); prints the note once per session per glob.
- costs: 0 at start; one lookup per file tool call.
- rests on: `recent.files`, `phage-biologist`.
- floor: Notes shown only for matching paths: zero false wakes in 20 touches of non-matching files.
- dies if: Edits to a flagged file still skip the note in more than 1 of 10 runs, or the note is shown twice.

### 365 `entropy.loop`
- bred: `watch.rhythm` x `entropy-meter`, mediant (Shannon entropy of the last 20 tool names; a low value is a loop, which a plain repeat counter misses when the loop has three steps)
- asks: Is the session cycling without progress?
- runs: PostToolUse, no matcher: keeps the last 20 tool+target pairs in `scratch/loop.json`; if entropy is under 1.2 bits and no file changed, prints one line naming the cycle.
- costs: 0 at start; one hook run per tool call.
- rests on: `watch.rhythm`, `entropy-meter`, `breaker.trip`.
- floor: Zero alerts in a 200-call session that made progress; alert within 8 calls of a planted 3-step loop.
- dies if: It misses a planted 3-step loop, or fires on a normal edit-test-edit cycle in 2 of 10 runs.

### 366 `niche.overlap`
- bred: `budget.meter` x `molecular-ecologist`, symbiogenesis (competitive exclusion: two hooks that inject near-identical text are one niche; the piece scores pairs so one can go)
- asks: Which two installed pieces say the same thing?
- runs: Script `niche.py --workspace .`: runs each installed hook on a recorded event, takes the output words, prints pairs with Jaccard over 0.5.
- costs: Disk only; run on demand.
- rests on: `budget.meter`, `molecular-ecologist`.
- floor: Lists no pair that differs in meaning in a hand check of 10 pairs.
- dies if: It finds no overlap in a stack where two pieces were planted to say the same.

### 367 `law.hearsay`
- bred: `breath.commit` x `prompt-law-citation-gate`, grafting (a claim of "tests pass" is hearsay without an exhibit: the final answer needs a test run with exit 0 in this session)
- asks: Does the answer claim a result that no command in this session produced?
- runs: Stop: reads the transcript, finds claim words ("passes", "all green", "fixed") and checks for a Bash call with a test word and exit 0; if none, blocks once with one line.
- costs: 0 at start; one hook run per Stop.
- rests on: `breath.commit`, `prompt-law-citation-gate`.
- floor: No block on 20 answers that have a real passing run; at most 1 extra turn per block.
- dies if: It blocks a true answer in more than 1 of 20, or lets a planted false claim through.

### 368 `zipf.fold`
- bred: `ansi.strip` x linguistics Zipf law, heterosis (lines in logs follow a rank-frequency curve: fold the head lines into one count and keep the rare tail, which strip-only cannot)
- asks: Which lines in this long output are noise?
- runs: PostToolUse, matcher `Bash`: if output over 120 lines, groups equal lines (digits masked), shows each group over 5 as "xN line", keeps all singletons, and writes the original to `scratch/out/`.
- costs: 0 at start; one run per long output.
- rests on: `ansi.strip`, `entropy.zlib`, Zipf rank-frequency.
- floor: Every error line of a test log survives in 20 logs; answers on the wide task unchanged.
- dies if: Output bytes fall under 30 percent on log-heavy runs, or an error line is lost once.

### 369 `decay.halflife`
- bred: `memory.clock` x radioactive decay, mediant (each note weighs 2 to the minus age over half-life, plus its uses; old unused notes fade, used ones renew)
- asks: Which notes are worth the bytes at start?
- runs: Script `halflife.py --budget N --days 14`: reads note files and `scratch/uses.log`, ranks by decayed weight, prints the top notes under the budget; SessionStart may call it.
- costs: N bytes at start (set by the user); disk for the log.
- rests on: `memory.clock`, `sleep.fold`, exponential decay.
- floor: A note read 3 times last week is always in the top set.
- dies if: Selection by age alone gets the same right answers on a late-question task.

### 370 `chess.clock`
- bred: `budget.cap` x chess time control, crossover (each success adds an increment, each call spends; the flag falls only on a long run of no progress)
- asks: Is this session spending faster than it earns?
- runs: PostToolUse, no matcher: a bank starts at 60 units; each call costs 1, each exit 0 or changed file adds 2; at 10 left, prints one line; at 0, asks to stop and report.
- costs: 0 at start; one hook run per call.
- rests on: `budget.cap`, `watch.since`, chess increment clocks.
- floor: No flag in the 5 sessions that finish the long task; a planted stuck session flags within 40 calls.
- dies if: A hard flat cap flags the same sessions at the same call.

