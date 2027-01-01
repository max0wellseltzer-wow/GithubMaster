---
name: token-usage-guide
description: Prices a model switch, /clear, /compact, cheaper subagent or lower effort and says if it pays. Use when asked whether switching models, clearing or compacting saves tokens or money, or before a switch to Haiku.
---

# token-usage-guide

## Where it came from

Max, 2026-10-19 (the seed in `skill-foundry/IDEAS.md`): he asked whether switching to Haiku mid-conversation saved
or wasted tokens. Worked out by hand from the price list and the cache rules, it came out about break-even: Haiku
saved about $0.75 to $1 over its stretch, and Opus re-reading the whole conversation on the way back cost about $1,
once. This skill does that sum in one command and adds the other moves the seed named: a clear or compact, a
subagent on a cheaper model, and a lower effort. Built 2026-10-26 in session b0f113f4.

## The tool (ships with this skill)

`token_usage_guide.py`: pure stdlib and read-only. It prints and writes nothing, and runs in well under a second.

```
python token_usage_guide.py switch   --context 120k --from opus --to haiku --steps 20 [--away-min 25] [--token-factor 1.3]
python token_usage_guide.py clear    --context 150k --model opus --summary 6k --steps 30 [--how compact] [--base 20k]
python token_usage_guide.py subagent --context 150k --main opus --sub haiku --steps 15 [--brief 15k] [--result 1500] [--token-factor 1.3]
python token_usage_guide.py effort   --context 150k --model opus --steps 20 --out-now 3k --out-lower 1k [--change per-message]
python token_usage_guide.py prices
python token_usage_guide.py --selftest
```

- **Every pricing command** also takes `--per-step-in` and `--per-step-out` (thinking counts as output),
  `--ttl 5m|1h`, `--plan api|subscription` and `--price MODEL=IN,OUT[,READ]` in $ per million tokens (repeatable).
- **Sizes** take `120k` or `120000`. The short names fable, opus, sonnet and haiku mean the newest of each.
- **It prints** both totals, the verdict, where the move starts paying (and where it stops and pays again), every
  default it assumed and the date of the price table. BREAK-EVEN means within 5% either way: decide on quality.

## How it prices a step

- **One request per step.** The prompt is the context plus the step's input. The cached part is read at the read
  rate, the rest is written at input times 1.25 (5m) or 2 (1h), and the output is billed at the output rate. The
  price tier follows the whole prompt: Haiku 5.5 bills $0.10 up to 100,000 tokens and $0.50 above.
- **Caches are per model.** A switch starts cold on B. Coming back, A is warm while the minutes away stay within its
  cache lifetime (`--away-min`, or steps times `--min-per-step`), and is re-written whole once they do not.
- **Two tokenizers.** `--token-factor F` is B's count for text that is 1 token on A. A's own steps, the trip back,
  the hand-back and the result stay in A's tokens. With no factor, it warns when the two models differ and either is
  Haiku 5.5 or a model outside its table, and tells you to count a sample on both with `count_tokens`.

## Receipts (2026-10-26, the patched tool; 3k in and 1k out a step, 1h cache)

| move | what it printed | verdict |
|---|---|---|
| switch Opus 5.5 to Haiku 5.5, 120k, 20 steps | stay $1.660; on Haiku $0.400; back +$0.616, warm | WORTH IT, saves $0.644 (39%), pays from 4 |
| the same, 90 minutes away | back +$1.552, A expired from step 14 | WASTEFUL, $0.292 more (18%); pays at 4 to 13 and from 27 |
| the same, `--token-factor 1.3` | Haiku context 156,000 tokens | WORTH IT, saves $0.524 (32%), pays from 5 |
| switch Haiku 5.5 to Opus 5.5, 5 steps | stay $0.063; on Opus $1.315; back +$0.018 | WASTEFUL, a quality decision; never pays |
| clear 150k on Opus to a 6k summary, 30 steps | $2.794 vs $1.977 | WORTH IT, saves 29%, pays from 2 |
| compact, the same sizes | $2.127, of which the compact request $0.150 | WORTH IT, saves 24%, pays from 7 |
| subagent on Haiku, Opus main at 150k, 15 steps | inline $1.303; subagent $0.028 plus hand-off $0.042 | WORTH IT, saves 95%, pays from 1 |
| the same, `--token-factor 1.3` | the subagent starts from 19,500 tokens, $0.037 | WORTH IT, saves 94% |
| effort on Opus at 150k, 20 steps, 3k to 1k out | one context re-write $1.170; $2.953 vs $2.950 | BREAK-EVEN |

- **The "from 27" line** was rechecked by a separate brute-force script that shares no code with the tool: it pays
  at 4 to 13 steps and from 27 on, the same answer.
- **The seed's rule of thumb** ("a short detour costs about what it saves") holds only near the pay-from step: at
  120k with the cache still warm, the detour starts paying at 4 steps and saves 39% at 20.
- **The 2026-10-19 hand sum** came out break-even; the table above uses the 2026-10-06 prices and a 1h cache.

## What the docs settled (claude-api skill, `shared/model-migration.md`, read 2026-10-26)

- **Same tokenizer on these upgrades:** Fable 5 to 5.1, Opus 5 to 5.5 and Sonnet 5 to 5.5.
- **Haiku 5.5 counts about 30% more than Haiku 4.5**, and the guide does not tie it to Opus. An early plan defaulted
  Haiku to a factor of 1.3; the docs overturned it, so the tool warns and asks for a measured factor instead.
- **Older models** count roughly 1x to 1.35x as many tokens as the newest for the same text.

## Uses and limits

- **Prices drift.** Measured 2026-10-31 ($/M: input, 1h write, 5m write, read, output): Opus 5.5 4/8/5/0.20/20; Sonnet 5.5 half of Opus; Fable 5.1 10/20/12.50/0.25/50. A read is 5% of input (Fable 2.5%). The table is the claude-api skill's as of 2026-10-06. Re-check there before trusting a close
  call, and pass `--price` for a model or a price the table lacks.
- **Small prefixes.** It ignores the 512-token minimum cacheable prefix (every model in its table), which matters only
  for a summary or brief under about 512 tokens. The system prompt and tools stay cached across a clear only when
  `--base` says how big they are.
- **It assumes A's whole context is cached** when the plan starts.
- **It does not price quality.** Work a cheaper model or a lower effort gets wrong costs more than this says; a
  switch up never pays and is printed as a quality decision.
- **Subscriptions.** On a plan, dollars stand in for the share of the usage limit (`--plan subscription` says so);
  the limit's own sums are not published.
- **One tokenizer** unless `--token-factor` is given; the warning names when that is a guess.
- **Idle gaps.** The docs note that for 5 to 60 minute idle gaps a `max_tokens: 0` keep-alive on the 5m cache
  usually beats the 1h cache. The tool prices the two lifetimes, not the keep-alive.

## Pairs with

- **token-thrift**: spend fewer tokens in the first place; this skill prices a move once you plan one.
- **claude-api**: the only source for prices and cache rules; never price from memory.
- **skill-foundry**: where the seed waited and the gates ran (`LINEAGE.jsonl` has its birth line).

## Proof

- `--selftest`: 14 checks, each against a sum worked by hand or a rule in the docs; PASS (14/14) on 2026-10-26.
- A mutation run planted 4 bugs in a copy of the tool; the selftest caught all 4.

## Original description

Price a planned model switch, a /clear or /compact, a subagent on a cheaper model or a lower effort against staying put, from the claude-api price table, the cache write and read multipliers, the cache lifetime and the token factor between two models, and say WORTH IT, BREAK-EVEN or WASTEFUL with the step count where it starts paying. Use this whenever Max or anyone asks whether switching models mid-conversation, clearing, compacting, handing steps to a subagent or lowering effort saves or wastes tokens, dollars or usage, before a planned switch to Haiku or back, or when a cost question needs the cache rules worked out by hand. Pairs with token-thrift, claude-api and skill-foundry.
