# Token floor: how low can a real task go (2026-11-01)

Question (Max): how far do the limits of computer science take token efficiency? This note measures it on our own
10 real tasks. Before and after only; no claim about anyone else. Every number marked (est) is an estimate.
Script that made the tables: the session scratchpad `floor.py` (not committed; one run, no tests, git show + gzip + lzma).

## Data and what is verified
- Actual: `lean-study/evidence/bench_real_quiet.jsonl` (10 tasks on sonnet-medium, 2 on opus-medium; one trial each, so no
  variance) and `bench_real.jsonl` (5 opus-medium ok rows; its sonnet rows all timed out under low RAM, so quiet replaces them).
  Trees and commits: `texts/lean-study/real_trees` (ORACLE.md); true fix = `git diff parent commit` of the code files in meta.json src.
- Prices: `tools/cost_truth.py` line 22 ($/M in/5m write/1h write/read/out): Sonnet 2/2.5/4/.1/10, Opus 4/5/8/.2/20.
- Verified: `list $` in the rows equals W x 1h-write + R x read + O x out to 4 decimals for all 15 rows. So (1) these runs were billed
  at the 1-hour write price, (2) uncached input is about 0 (the rows do not save input_tokens), (3) thinking tokens are inside O,
  so I count them once as a share of O.
- Tokens of text = chars / 3.5 (est; no tokenizer on this PC). Turn T = num_turns, which may differ from API replies (est risk).
- Start-up text per reply S = 7,000 tokens (est). Upper bound from the data: the smallest read/turns is 7.9k
  (core_relief_next); exec_contract_mult has read/turns 6.7k (sonnet) and 3.5k (opus), so S or T is off for those two.

## 1. Floor per task
True minimum = Kolmogorov complexity of the fix given the request and the tree: uncomputable. gzip/lzma only bound it from above.

| task | files in tree | log2(files) bits | request tok | fix diff tok (est) | diff bytes | gzip B | lzma B | touched code tok | test file tok |
|---|---|---|---|---|---|---|---|---|---|
| exec_stale_halt | 42 | 5.4 | 241 | 1428 | 4999 | 1852 | 1908 | 5132 | 12357 |
| exec_contract_mult | 22 | 4.5 | 128 | 1815 | 6354 | 1917 | 1948 | 6057 | 3940 |
| guard_perl_inplace | 26 | 4.7 | 125 | 757 | 2649 | 990 | 1072 | 4741 | 787 |
| guard_crash_blocks | 26 | 4.7 | 91 | 675 | 2363 | 1027 | 1104 | 4957 | 1369 |
| core_relief_next | 163 | 7.3 | 125 | 375 | 1311 | 733 | 824 | 4708 | 1561 |
| core_signing_chain | 159 | 7.3 | 100 | 611 | 2140 | 942 | 1020 | 5935 | 1586 |
| screener_jumps | 448 | 8.8 | 106 | 2457 | 8600 | 3278 | 3280 | 8431 | 1777 |
| harvest_update | 29 | 4.9 | 130 | 2295 | 8031 | 3075 | 3096 | 2623 | 1309 |
| forward_redteam | 25 | 4.6 | 210 | 2850 | 9974 | 3423 | 3380 | 2609 | 2831 |
| lens_fracdiff | 98 | 6.6 | 197 | 1211 | 4239 | 1884 | 1952 | 1080 | 3867 |

- Search floor: mean 5.9 bits (at most 8.8) names the file. A path hint costs about 10 tokens, so search is nearly free in
  information; the model pays for it by looking.
- Information bound: the 10 diffs are 50.7 KB raw, 19.1 KB gzip, 19.6 KB lzma (about 0.38 of raw). The model must emit the diff as
  tokens (14.5k tokens (est)), so the compressed size is a bound on information, not on tokens we can reach.
- Token floor per task = request + touched code + test file + diff (est): 6.4k to 19.2k, total 93.6k for the 10 tasks.
- Dollar floor (est, sonnet): warm start-up read each reply, 1h writes, replies N=3 (read, edit, report): $0.600 for the 10.
  N=1 (files handed in the prompt) $0.480; N=2 (read, edit blind) $0.583; N=5 $0.683. These come from a ladder I wrote, see 4.

## 2 and 3. Actual and gap (sonnet-medium, 10 tasks)
| task | T | write | read | out | think | list $ | floor tok (est) | tok gap x | floor $ N=3 (est) | $ gap x |
|---|---|---|---|---|---|---|---|---|---|---|
| exec_stale_halt | 10 | 28149 | 118913 | 3385 | 548 | 0.158 | 19158 | 8 | 0.101 | 1.6 |
| exec_contract_mult | 20 | 19128 | 133366 | 4861 | 251 | 0.139 | 11941 | 13 | 0.074 | 1.9 |
| guard_perl_inplace | 8 | 17893 | 162563 | 2853 | 933 | 0.116 | 6411 | 29 | 0.041 | 2.9 |
| guard_crash_blocks | 7 | 19249 | 128192 | 2956 | 146 | 0.119 | 7092 | 21 | 0.043 | 2.8 |
| core_relief_next | 8 | 16879 | 63375 | 2180 | 174 | 0.096 | 6769 | 12 | 0.039 | 2.5 |
| core_signing_chain | 9 | 22352 | 103515 | 2212 | 134 | 0.122 | 8233 | 16 | 0.047 | 2.6 |
| harvest_update | 14 | 24828 | 132236 | 8735 | 1127 | 0.200 | 6357 | 26 | 0.056 | 3.6 |
| screener_jumps | 19 | 38031 | 631450 | 9843 | 3311 | 0.314 | 12771 | 53 | 0.084 | 3.7 |
| forward_redteam | 14 | 30257 | 287471 | 10150 | 4001 | 0.251 | 8499 | 39 | 0.070 | 3.6 |
| lens_fracdiff | 11 | 35277 | 261511 | 5293 | 1097 | 0.220 | 6355 | 48 | 0.045 | 4.9 |
| total | 12 mean | 252043 | 2022592 | 52468 | 11722 | 1.7355 | 93586 | 24.9 | 0.600 | 2.9 |

Opus-medium, 5 tasks (bench_real; core_relief 9 turns, quiet row for exec_*): list $2.98 against floor $0.59 (est): 5.0x.
Opus costs 1.7x to 4.7x Sonnet per task on the same task here.

Key fact: tokens and dollars disagree. Tokens are 24.9x the floor, but 87% of them are cache reads at $0.10/M, so dollars are 2.9x.
Dollars by token kind (sonnet total $1.7355): writes $1.008 (58%), output $0.525 (30%), reads $0.202 (12%).
Writes are the big bill, not the re-sent context.

Gap split, sonnet total (est; split model: start-up = T x 7k reads; conversation = remaining reads; thinking = think x out price;
tool overhead = visible output minus diff minus final text; file reads = written tool results up to the touched files + test file;
search/extra = the rest of the tool results; out+req rewrite = own output and request re-sent once as cache write):
| part | $ | share of list | floor or gap |
|---|---|---|---|
| search / extra reads (tool results beyond the touched files) | 0.529 | 30.5% | gap |
| file reads (touched code + test file) | 0.311 | 17.9% | floor |
| tool-call and narration output beyond diff and final text | 0.223 | 12.8% | gap |
| diff and final text output | 0.185 | 10.6% | floor |
| own output and request written to cache once | 0.169 | 9.7% | wall (mostly) |
| re-sent conversation (cache reads) | 0.119 | 6.9% | gap |
| thinking | 0.117 | 6.8% | gap |
| start-up text re-read each reply | 0.084 | 4.8% | gap, partly wall |

Gap per task is the same story: search/extra reads is the largest part in 9 of 10 tasks (exception: exec_stale_halt, where the
12k-token test file makes file reads the largest). Extra written tool-result tokens: about 13k per task against 7.8k floor reads (est).

## 4. What is reachable, with a mechanism, versus a wall
Reachable (all est, as a share of the $1.7355; the numbers come from the table above, the fractions are my guesses):
1. Search/extra reads, 30.5%: put the paths in the request (a project map or a one-line pointer, about 10 tokens, 5.9 bits needed).
   Cut half of the excess: -15% ($0.26). Wall under it: the model must read the touched files (17.9%) and the test file.
2. Tool overhead output, 12.8%: fewer, larger edits and no narration between calls. Cut 30%: -3.8%. Wall: the diff itself (10.6%).
3. Thinking, 6.8%: lower effort. Evidence: bench.jsonl sonnet-low vs medium is 7% cheaper on easy and 6% on hard synthetic tasks,
   with n=8 and 6; take half: -3.4%. Risk: accuracy, not measured on these tasks.
4. Re-sent context, 11.7% (conversation plus start-up): fewer replies and a shorter start-up. Cut 60% of the conversation part and
   a quarter of the start-up text (lab: 1,738 tokens of 7k removed by flags, w_prices.md): -5.2% -1.2% = -6.4%.
5. Sum of 1 to 4: about -29% (est), $1.74 to about $1.23 for the ten tasks. The N=3 floor ($0.60) is 2x below that.

Walls (not reachable by us):
- A model must read a file before editing it: touched files + test file = 17.9% of the bill.
- It must write the diff once: 10.6%; plus every token it says or is told gets written to the cache once: 9.7%.
- A cached re-read has a price per reply: 20k context x $0.10/M = $0.002 sonnet, $0.004 opus. Floor per extra reply, not removable.
- Claude Code's request format (system prompt, tool schemas, the 1h cache write price) is outside our control; we can only trim
  what flags and settings allow. The write price ($4/M against $2 uncached input) is the vendor's; whether a 5-minute write ($2.5)
  can be selected for the main conversation is unverified here (research_1_anthropic.md says only subagents get 5m by default).
  If it could: 37.5% off the write bill = -21.8% of list (est, unverified).
- Uncomputable minimum: no program computes the shortest fix; the best one can do is compare against compressors and real diffs.

### Cost as a function of turns (sonnet, est, per the 10 tasks together, warm start-up 7k, same work in N replies)
| N replies | what happens | total $ for 10 tasks | per task |
|---|---|---|---|
| 1 | files supplied in the prompt, answer is the diff (needs outside help to know the files) | 0.480 | 0.048 |
| 2 | read, then edit and report (blind, no check) | 0.583 | 0.058 |
| 3 | read, edit, report | 0.600 | 0.060 |
| 5 | search, read, edit, check, report | 0.683 | 0.068 |
| actual (mean 12 turns) | | 1.736 | 0.174 |
- A turn adds about $0.004 per task at the floor (N=3 to N=5), because the context is small. Actual rows differ: across the
  10 sonnet rows, reads grow about 20.7k tokens per extra turn (a cross-task fit, confounded by task size), which is $0.002 of reads.
- So turns are not the main lever. From N=5 to the actual 12 turns the gap is $1.05 of $1.74, and the rest of the gap is context
  mass (extra tool results written) and output overhead. Fewer turns helps only when it also stops the model reading the wrong files.

## Proposed experiments (at most 5; each has the number that kills it)
1. Path hint: add "Files: <the touched paths>" to each request, rerun the 10 sonnet-medium tasks once (RAM above 500 MB).
   Prediction: -15% list. Killed if mean list $ falls under 10% (below $0.156 a task from $0.174) or any task stops passing.
2. Split the 13k extra written tokens per task by tool (search, read, test output, other) from stream-json on 3 tasks, before
   building anything. Killed (as the target of 1) if test-run output is over half of it: then the lever is quieter test output.
3. One-shot bound: files and test pasted into the prompt, no tools, ask for a unified diff, apply it with patch, run the test.
   Prediction (est): $0.048 a task, 72% below actual. Killed if mean cost is above $0.060 (the N=3 floor) or fewer than 7 of 10 pass.
4. Effort low on these 10 tasks. Prediction: -3.4% to -6.8% of list. Killed if the saving is under 3% or any task fails (the
   synthetic tasks showed 6-7%, not enough to justify a pass loss).
5. Find a switch for the main-conversation cache TTL (docs and flags only; no code). Prediction: -21.8% if a 5-minute write is
   selectable and the billed `usd` follows. Killed if no switch exists or `usd` for one task moves by under 2%.

Caveats: one trial per cell, 10 tasks from one repo, Sonnet-medium; thinking-tokens column from the usage field; the split
model assumes S = 7k and clamps where read/turn is below it; floor $ uses my reply ladder, which is a model, not a run.
