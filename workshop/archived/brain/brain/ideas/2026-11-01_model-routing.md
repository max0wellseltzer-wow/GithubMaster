# Model routing: Sonnet for almost everything, Opus main (2026-11-01)

Labels: MEASURED (transcripts/bench), READ (type file or settings), TESTED (run today), EST (my arithmetic), UNTESTED.
Claude Code 2.1.316. Type file: ~/.claude/mods/max-buttons/.claude-plugin/types/claude-code/index.d.ts.
Script: scratchpad route_spend.py (reads tools/cost_truth.py PRICE and scan_file; excludes Temp project folders; last 7 days to 2026-11-01).

## 1. Mechanisms

| Mechanism | Main mid-session? | Helper? | Sonnet start cost | Status |
|---|---|---|---|---|
| `CLAUDE_CODE_SUBAGENT_MODEL` | no | yes, forces ALL helpers | helper first reply median $0.022, first ctx ~11k tokens (MEASURED, 140 Sonnet helpers) | READ: already `sonnet` in ~/.claude/settings.json line 9 |
| Agent file `model:` | no | yes | same | READ: edge-adversary.md `opus`; numbers-auditor, terms-reader `sonnet`; lean-worker/lean-reader none |
| Agent tool `model` param | no | yes | same | READ (type l.300) |
| `agent.spawn` hook sets `e.model` | no | yes | same | READ + TESTED (route.test.tsx). Already live: tools.tsx l.761 (🤖 button, helperModel, leanType) |
| Skill / slash-command frontmatter `model:` | no (a skill runs in the main loop; not verified it switches) | no | n/a | NOT FOUND in the type file; UNTESTED, do not rely |
| `opusplan` alias | yes, but only inside plan mode (Opus plans, Sonnet executes) | no | cache forfeited on each flip | UNTESTED here; it is a `/model` value, not a trigger Max controls per task |
| `--fallback-model` | no | no | n/a | Only fires on overload of the primary; not a cost router. UNTESTED |
| `claude -p --model sonnet` | n/a (new process) | yes, a whole separate session | new process pays full system prompt, no cache share with main (EST $0.03-0.08) | Works from a Bash call or hook script; not tested today |
| `$.model.complete / classify / fork` (mod) | no | one-shot call, no tools | cheapest: no agent loop; haiku/sonnet by name | READ (l.2676, 6379) |
| `PreModelSwitch` / `PostModelSwitch` hooks | can only allow or deny a switch (and see `prompt_cache_warm`, `estimated_cache_write_usd`) | no | n/a | READ (l.8147). It never starts a switch. |
| `$.command.run({command:'model', args:'sonnet'})` | PLAUSIBLY yes: "as if the person typed it, queued, run once idle" (l.3175); PreModelSwitch `source:'command'` covers it | no | forfeits cache: re-write whole context at the new model's rate | READ only, UNTESTED against a live session. Also needs `model` to be runnable by a plugin; not confirmed |
| `/model` typed, `/config`, picker | yes (Max only) | no | forfeits cache | READ |

Finding A (READ, not tested): the type file says a session that forces one model on every subagent outranks a hook's `model` and a workflow agent's. With the env var at `sonnet`, `edge-adversary.md model: opus` is probably overridden to Sonnet. MEASURED side: 42 Opus helpers still ran in 7 days, so either they predate the env var or the file wins; I could not tell which. One test settles it: spawn edge-adversary and read its transcript model. If it runs on Sonnet, the adversary is not on Opus today.
Finding B: no hook can change the main model by itself except possibly `$.command.run` (UNTESTED). So "switch main to Sonnet for a stretch" is not hard-codable with confidence yet; routing helpers is.

## 2. What the Opus main does, last 7 days (MEASURED)

Main spend: Opus $502.78 (3,5xx replies), Fable $35.21, Sonnet $1.57, Haiku $0.38. Helpers: Sonnet 140 jobs $158, Opus 42 jobs $110, Haiku 6, Fable 1 ($14.67).
Opus main by what the reply did (classifier is mine: tools in the reply, Bash command text; "other" is a catch-all of Skill, ToolSearch, MCP, Task tools, mixed):

| Class | Replies | $ | Share | Avg ctx | $/reply |
|---|---|---|---|---|---|
| other | 1566 | 114.77 | 22.8% | 87k | 0.073 |
| other Bash (not test, not git) | 1463 | 80.09 | 15.9% | 106k | 0.055 |
| Edit / short Write | 849 | 66.15 | 13.2% | 109k | 0.078 |
| git / landing | 559 | 64.01 | 12.7% | 176k | 0.115 |
| search / read | 765 | 58.10 | 11.6% | 99k | 0.076 |
| long Write (>3000 chars) | 232 | 43.70 | 8.7% | 144k | 0.188 |
| plain answer | 562 | 39.91 | 7.9% | 174k | 0.071 |
| delegating | 111 | 20.29 | 4.0% | 313k | 0.183 |
| run tests | 85 | 10.49 | 2.1% | 168k | 0.123 |
| planning | 19 | 5.27 | 1.0% | 170-270k | 0.32 |

Price ratio (PRICE table): Sonnet is exactly 0.5x Opus on input, write, read and output ($2/$2.5/$0.1/$10 vs $4/$5/$0.2/$20). So moving a class to Sonnet saves at most 50% of that class, never more.

Break-even, helper vs main doing a k-step job (EST: main step = ctx read + 600 output tokens + 3k new tokens written; Sonnet helper step at ~11-40k ctx; fixed helper cost = start $0.022 + delegating prompt ~$0.010 + result kept in main ~$0.005 = ~$0.04):
- Main step cost: 50k ctx $0.037, 100k $0.047, 150k $0.057 (EST).
- Sonnet helper step: ~$0.017 (EST).
- Break-even steps: 50k about 2 steps, 100k about 1.3, 150k about 1 (EST). Helper wins from the second step on.
- Caution (MEASURED): the real average Sonnet helper reply costs $0.058 (job median $0.61 over 10.5 replies), about the same as a main reply at $0.055-0.076. So the per-step saving in my model is NOT confirmed in practice: helper replies carry big tool results and sit on 11k+ of fresh cache writes. The sure gain of a helper is that its tool output never enters the main context (every later main reply reads less), not a cheaper step. Hence "delegate only multi-step, output-heavy jobs".
- Switching the MAIN model (EST): round trip rewrites the context twice. At 100k: Sonnet write 100k x $2.5/M = $0.25, back to Opus 100k x $5/M = $0.50, total ~$0.75. Saving per Sonnet reply ~0.5 x $0.055 = $0.028. Pays only after ~27 replies at 100k, ~37 at 150k (EST). A switch right after /compact, /clear or a new session start (context under 20k, round trip about $0.15) pays in 5-6 replies. So main switching is only worth it at session start or after a compaction.

Quality evidence for Sonnet (MEASURED, files in brain/library/lean-study/evidence/):
- bench.jsonl (8 trials per config): sonnet-high/medium/low 8/8 ok each, opus-high 8/8, opus-medium 8/8; cost per trial sonnet-medium $0.027 vs opus-medium $0.078 (2.9x).
- bench_hard.jsonl (6 per config): sonnet 6/6 on all efforts, opus 6/6, haiku-high 6/6. Tasks do not separate the models (all pass).
- bench_real.jsonl: opus-medium 5/12 ok, sonnet-medium 7/10 ok; bench_real_quiet.jsonl: sonnet-medium 10/10 at $0.174 avg vs opus-medium 6/9 at $0.448 avg. One trial per task, the Opus failures are likely harness or scope escapes, not skill. Read this as "no evidence Sonnet is worse on these jobs", not "Sonnet is better".
- Nothing here tests judgment on trading results or adversarial review. No evidence either way; keep those on Opus.
- Existing helper prices (agent_prices.txt, MEASURED earlier): general-purpose 125 jobs median $2.28, total $361; lean-worker 29 jobs median $0.24; lean-reader 49 median $0.49. General-purpose is the money: send it to lean-worker (the 🤖 hook already does this unless NEEDS_GENERAL matches).

## 3. Routing table

| Trigger | Target | Mechanism | Saving per week (EST) | Quality risk | Notes |
|---|---|---|---|---|---|
| Any helper with no model set | sonnet | env var (live) + 🤖 hook (live) | already taken; remaining Opus helpers $110/wk x 50% = up to ~$55 if they are not edge-adversary | low (bench) | Verify Finding A first |
| Helper type general-purpose without web/spawn need | lean-worker on sonnet | `leanType` (live) | included above | low | |
| Searching, reading many files, grep, log scans | lean-reader (sonnet) | agent file | main search/read $58/wk; delegate maybe a third = ~$10-15 saved (context kept out of main is the larger gain) | low | multi-step only |
| Git, commit, push, landing, issue #41 post | lean-worker sonnet, or better a script (zero model) | agent file now; script later | git/landing $64/wk; if half moves: ~$15-25 | low; mechanical | main reply there averages 176k ctx, so the helper is relatively cheap |
| Long Write of boilerplate or docs from a spec | lean-worker sonnet | agent prompt with the spec | long Write $43.7/wk; a quarter moves: ~$3-6 | medium: wording of rules | rule text stays Opus |
| Run tests / check scripts | lean-worker sonnet reports pass/fail only | agent file | tests are only $10.5/wk of main; ~$2-4 | low | main still needs the verdict |
| Test-gated step-up: Sonnet does the edit, the test runs, failure steps to Opus | helper level: yes. Main level: UNTESTED | helper: Agent calls in order, the caller (Opus) reads the test result and re-dispatches with `model:'opus'`; mod: a `tool.call`/`turn.step` hook seeing a failed Bash test, then `$.command.run('/model opus')`; prototype `stepUp()` pure part TESTED, the switch itself UNTESTED | not measured | low | Cheapest hard-code: a lean-fixer agent with `model: sonnet` whose prompt ends "run tests; if red, reply FAILED + output", and a rule that FAILED is re-sent to Opus. Needs the rule text change (ask Max) |
| Fable | stays only when Max names it | n/a | main Fable $35/wk | | |

Must stay Opus: judgment on trading results, edge-adversary, final reports' claims (the numbers Max reads), anything that writes or changes rule text (CLAUDE.md, DECISIONS.md), planning (~1% of spend, highest $/reply), the decision to step up.

## 4. Ranked build list

Now, settings or agent files only (Max's decision, no mod code):
1. Test Finding A (one edge-adversary spawn, check model in transcript). If env overrides the file, either drop the env var and rely on file `model:` per agent (hard-coded per agent, more control) or keep env and accept the adversary on Sonnet. Needs Max's call.
2. Add `model: sonnet` to lean-worker.md and lean-reader.md so they do not depend on the env var (edit of an agent file; not a CLAUDE.md, but they sit in .claude/agents and ~/.claude/agents; not done today).
3. A mechanical "git-lander" agent file (sonnet). Offered, not built.

Needs mod code held by session 0f77bdf2 (tools.tsx / register.tsx):
4. Per-type table with keep-Opus list inside the live `agent.spawn` hook (replace `helperModel` logic by `routeFor`). Prototype: mod_lab/hooks/route.ts + route.test.tsx, TESTED 3 pass in a scratch copy (scratchpad rt/, `claude plugin test .`). It covers: edge-adversary forced to opus, caller-chosen model kept (haiku stays), forks untouched, unknown agent types untouched, general to sonnet. The `register(on)` export registers the hook; not wired into register.tsx.
5. Main-model step-up after a failed test (`stepUp()` pure part tested; the `$.command.run('model')` call is not).

Needs a test first:
6. Does `$.command.run({command:'model'})` change the main model from a hook? One mod_lab test in a live session; also what it costs in cache.
7. Does a skill or command frontmatter `model:` switch anything? Not in the type file.
8. Session-start-on-Sonnet for light chores (cheap because the context is small), Opus for plan work: only /model by hand today.

Caveats: weekly figures are 7-day MEASURED totals; savings columns are my EST. The classifier puts 22.8% in "other", so shares in the table are rough. Opus main is $503 of ~$830 total weekly spend (main + helpers, approximate).

## Result, 11-01
Finding A is DEAD: one edge-adversary spawn ran on claude-opus-5-5 with CLAUDE_CODE_SUBAGENT_MODEL=sonnet set, so the agent file's `model:` wins and keep-Opus agents stay on Opus. lean-worker and lean-reader now pin `model: sonnet` in their files (a33608a5; the global lean-reader file does not exist). Next: items 4 and 5 (mod code, held by 0f77bdf2), test 6.

## 11-02, Max's new word (D199)
"lets just use mostly sonnet unless its a even simpler task in which case we still probably have to use sonnet, and very very rarely we can use haiku as well". Project `.claude/settings.json` model set to sonnet (f9cfed9b). This replaces "main usually opus". Haiku: by hand, very rarely.
