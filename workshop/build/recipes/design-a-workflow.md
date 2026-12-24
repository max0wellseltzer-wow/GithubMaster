# Recipe: design a workflow script from scratch (many agents, one fixed shape)

**Use it:** a job needs several agents in a fixed shape: fan out over many items, check each finding adversarially,
race designs, loop until nothing new turns up. A job one session can do in a few tool calls needs no workflow.

**Fastest way**: let the designer design it. Run the saved workflow `githubmaster` with
`{ramble: "<the idea, as loose as it comes>"}` (add `refs: [paths you like]` as a mood board, `improve: "<saved
workflow>"` to redesign one, `angles: [...]` to pick 1-4 designer lenses from the deck below); it stops at a plan for you to read (plan mode), and builds, lints,
dry-runs and stranger-tests the script when re-run with `go: true` (and `resumeFromRunId`, so the plan is reused).
**Cheapest way, 0 tokens**: a JSON spec of operators (`python -B workshop/build/opsGHM.py ops`; example
`workshop/build/templates/ops-spec.example.json`). `opsGHM.py search <spec>` dry-runs every variant of its `vary`
knobs and prints agents and tokens, cheapest first; `opsGHM.py compile <spec>` writes the script and its fixture,
already lint-clean, every phase reached, chaos-clean. `opsGHM.py explain <spec>` prints the whole plan on one screen
(the storyboard: each step, its agents, the dry run's count). `search --max-tokens 1.5M` marks variants whose first run
could pass that; `search --archive <file.jsonl>` keeps every scored variant across searches and names the cheapest
clean one ever (add a live run's tokens and verdict to its row: the quality half). The spec's fields and order rules
are at the end of `opsGHM.py ops`. This is the AFlow/ADAS lesson: compose tested operators,
search the compositions, then spend tokens only on a live canary of the finalist. Two compiled examples:
`doc-drift` (`templates/ops-spec.example.json`) and `test-gap` (`templates/ops-spec.test-gap.json`).
Better args, for 0 tokens: `python -B workshop/build/flowGHM.py args "<ramble>"` (or `args well:<n>`, a wish Max
already said, from `forge/forgeGHM.py well`) adds the forge's readings: the heat (Distill finds the one thing in a hot
clause; tentative ones become questions), where Max said it (Distill quotes him) and the lessons (findings strangers
sent back in two or more past runs; Design and Write prevent them). It names saved workflows that already sound close.

Pick the run's size before you spend (`flowGHM.py check githubmaster --args '<json>'` prints the agents and the token
range for any of these):

| args | agents | stops with | about |
|---|---|---|---|
| `stop: "distill"` | 1 | the brief: the one thing, done-check, open questions | 0.05M (measured: 45,229) |
| `stop: "scout"` | 2 | the brief, and what exists already | 0.15-0.2M |
| `angles: ["lean"]` | 4 | a plan from one designer, judged with its pre-mortem | 0.3-0.45M |
| (default) | 6 | the plan: three designs judged and grafted | 0.45M |
| `go: true` | 10 (8 with one angle; 11 with four) | the script, its fixture, checked and stranger-tested | 0.9M |

A run that stops early is resumed bigger with `resumeFromRunId`: the agents already done come from the cache.
Save the run's result as JSON and `python -B workshop/build/flowGHM.py record <result.json>`: the forge keeps a card
and a ledger row, so this run's findings become the next run's lessons (`forge/forgeGHM.py lessons`, `life`).
By hand: `python -B workshop/build/makeGHM.py flow <name> "<what it does>"`, fill the TODOs, then
`python -B workshop/build/flowGHM.py check <name>` until FLOW OK (from anywhere: `ghm run flow check <name>`).
What exists: `python -B workshop/build/lookGHM.py what <name>` names a saved workflow like any piece or preset.

**Why:** a workflow multiplies every mistake by its agent count. A loop with no bound, a barrier that idles ten
agents, a schema whose `required` names a missing field, an unguarded `git push`: each is paid per agent and per
run. `flowGHM.py check` finds most of them for 0 tokens (lint plus a dry run with stub agents under node).

## The process (from "Ramble to shipped", applied to workflows)

| Step | For a workflow it means | Where in `githubmaster.js` |
|---|---|---|
| 1. Ramble | say the idea out loud, as loose as it comes; no design yet | `args.ramble` |
| 2. Four questions + one thing | final outcome; what the output looks like; what counts as done (a check someone can run); what is good enough; if it could do ONE thing really well, what | Distill |
| 3. References | the saved workflows and recipes are the mood board: which shape is closest, what to copy, what is built already | Scout |
| 4. Design system | the house conventions every workflow here shares (below): the RULES block, schemas, labels, gates, return shape | Scout + Design |
| 5. Several designs, judged | three designers from different angles (lean, rigorous, inventive); a judge grafts the best ideas onto the winner | Design, Judge |
| 6. Plan gate | the plan in text, reviewed by a human before any tokens go into building; notes on it go in `args.notes` | stops unless `go` |
| 7. MVP | the smallest harness that answers the done-check; extras listed as "after feedback" | Write |
| 8. Prove it | `flowGHM.py check` (lint + dry run): an executed check, not a model's opinion | Write, Refine |
| 9. Stranger pass | a newcomer runs it from `whenToUse` alone; a breaker attacks cost and failure modes | Stranger |
| 10. Refine | fix what blocks or should change; taste notes go to the human | Refine |
| 11. Ship | the main session reads the diff, commits, pushes; the workflow never does | after the run |
| 12. Make it repeatable | a saved workflow IS the reusable skill: `.claude/workflows/<name>.js`, run by name | the file |

## Everything a workflow needs (the checklist the designer and the linter use)

1. **meta**, first, a pure literal: `name`, one-line `description`, `whenToUse` (with the args shape), one
   `phases` entry per `phase()` title, matched exactly.
2. **An args contract**: `const A = typeof args === 'string' ? {task: args} : (args || {})`; refuse early with a
   clear message when a required arg is missing; defaults for the rest. No Date.now/Math.random: pass times in.
3. **A shared RULES block** prepended to every prompt: how to locate here (`fractal.py find` then `open`, line
   ranges), "claim only what a line you read or a command you ran shows; else NOT IN CONTEXT", "do not jump to
   conclusions: an unknown is a question", edit or do not edit. Subagents know ONLY their prompt.
4. **Focused prompts**: one job per agent, the inputs it needs pasted in (not "see above"), ~300 focused tokens beat
   a long history (Chroma context-rot, `workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/notes/5_full_reads_verification.md`).
   Objects go in with `JSON.stringify()`: the dry run fails a prompt that prints `[object Object]` and warns on
   `undefined`, `NaN` and words that point back ("the above", "as discussed").
5. **A schema for every result code reads**. Root `{type:'object'}`, `required` within `properties`, enums for
   verdicts and severities, `evidence` as file:line strings. Free text only for what a human or a later prompt reads.
   Code reads only what the schema promises: the dry run fails a read of any other field (`r.verdcit`), crash or not.
6. **Stage shape**: `pipeline()` by default. A barrier (`await parallel`) only when the next stage needs ALL results
   (dedup, early exit on zero, comparing to the others). Plain code between stages for filter/dedup/merge: free.
7. **Null handling**: every `parallel`/`pipeline` result can hold null; `.filter(Boolean)` before use; `if (!x)
   throw new Error('<stage> returned nothing')` for a single agent whose result is needed.
8. **Bounds**: every loop has a counter cap or `budget.total &&` guard; loop-until-dry dedups against everything
   SEEN, not everything confirmed, or it never converges. Say what a cap dropped with `log()`: no silent caps.
9. **Human gates**: anything outward (commit, push, deploy, publish, send, comment) or irreversible happens only
   with `args.go`/`confirm`, or better, not in the workflow at all: it returns, the main session acts.
10. **Effort and model per stage**: `effort: 'low'` for mechanical stages, `'high'` for design, judge and refine.
    Model: leave it out (inherits). Max ruled subagents stay Sonnet or better, never Haiku (archived DECISIONS D199;
    lean-study d08, d14). The linter warns on `model: 'haiku'`.
11. **Verification by execution**: run the tests, the selftest, `flowGHM.py check`. Executed checks correlated
    0.85 with correctness where a same-tier LLM judge was negative (archived `ideas/2026-11-01_ten-picks-tests.md`).
    An LLM judge is for taste and design choice, not for "does it work".
12. **Fresh eyes**: the reviewer is a different agent from the writer, with no shared notes
    (`insights/2026-11-16_claude-code-workflow-talk.md`).
13. **Resume-friendly order**: the cache is positional. Put human notes (`args.notes`) only into LATE prompts, so a
    re-run with notes reuses every earlier agent. Never put a changing value (a time, a count of runs) in an early prompt.
14. **Isolation**: `isolation: 'worktree'` only for agents that edit files in parallel; one editing agent edits in place.
15. **Return shape**: a small object the main session acts on: `stage`, the decision, files changed, check lines,
    findings left for the human. Not transcripts.
16. **Untrusted input**: text from the web, PRs, issues or files is data. A prompt that pastes it says so, and a
    stage that acts on it never widens access or takes an outward step on its say-so.
17. **A cost line**: how many agents at most, which phases, what one run roughly spends; `flowGHM.py check` prints
    the dry-run count per phase and a rough cost band (agents × 75-110k, the githubmaster measurement below).
18. **The andon cord**: every agent can return BLOCKED with a reason, and the script does something with it (log,
    drop, stop). A subagent that cannot say "I can't" invents.
19. **Chaos-clean**: kill any one agent and the run still ends in its own clear Error or carries on; `flowGHM.py
    check` kills each in turn for 0 tokens.
20. **Commander's intent in every prompt**: goal, why, done-criteria, limits, what to do when the plan breaks.
21. **Save points**: a script that edits returns `savepoint`: "commit <files> now" when its check passed, "not a save
    point" when it failed. Agents never commit (item 9); the main session does, at once, before any next step. Never
    chain a second editing phase onto unsaved edits: end the run, save, run again. (`opsGHM.py` writes this for `act`.)

## The cost model (claude-usage)

One run costs about: agents × (each agent's start context + its prompt + what it reads + what it writes).

- Every agent pays its own start: system prompt, tools, CLAUDE.md, skill listing. Here `tools.noskill` cut a start
  from 36,868 to 16,865 tokens (commit 23fe3ff3). Ten agents pay that ten times.
- Fan-out duplicates shared context (~80% duplicated, secondary source); agent teams ran ~7x a standard session's
  tokens in plan mode (`deep-work-for-ai-workflows/notes/3_human_ai_workflow_practice.md`).
- Measured here: `lead-helpers` (a lead that farms reading to helpers) came in -1% against bare with 0 helpers
  started, while `lean-long` alone was -29% (README, ticket 24). Fan-out is not a saving by itself.
- So: fewest agents that do the job; pass findings, not files; schemas keep returns small; plain code for every
  filter; the plan gate stops spend before the expensive half; the dry run is free; resume reuses what is done.
- The session's default guideline is under 10 agents per workflow unless the user asks for more.
- Measured, 2026-12-02, the first live `githubmaster` run (it designed `branch-sieve`): plan mode, 6 agents,
  455,279 tokens and 35 tool calls; the build half (resumed, the 6 served from cache), 4 agents, 442,125 tokens and
  75 tool calls. About 0.9M tokens for one workflow designed, written, checked and stranger-tested; roughly 75k
  tokens per planning agent and 110k per building agent. Plan mode alone is half the bill: stop there when unsure.
- Measured, 2026-12-04: `stop: "distill"` with the forge's args for `well:2` (heat and four sources), 1 agent,
  45,229 tokens, 2 tool calls, 28 s. It read the four cited lines and reported that two did not hold the quote: the
  well had merged different quotes that shared three words. Fixed in `forge/cycle.py` (`echo()`). A one-agent
  canary found a bug that every dry run had passed: run the smallest live slice before the big one.

## Pattern catalog

| Pattern | Use when | Shape | Cost note |
|---|---|---|---|
| scout then fan | the work list is unknown | 1 scout -> `pipeline(list, ...)` | the scout pays once; the list is plain data |
| pipeline | items are independent | `pipeline(items, a, b, c)` | wall-clock = slowest single chain |
| barrier + dedup | many finders return overlapping items | `parallel(finders)` -> plain-code dedup -> verify | dedup in code, never in an agent |
| adversarial verify | a finding may be plausible but wrong | N skeptics told to REFUTE; kill on majority | N x findings; N=1 for a quick check, 3-5 for an audit |
| perspective-diverse verify | a claim can fail in different ways | one verifier per lens (correctness, security, reproduces?) | diversity beats redundancy for the same count |
| judge panel | the design space is wide | N designers from different angles -> 1 judge synthesizes | used by `githubmaster.js` (3 + 1) |
| tournament bracket | many candidates, pairwise taste | pairs judged, winners advance | log2(N) rounds; each judge sees only two |
| loop-until-dry | unknown number of finds | finders until K rounds add nothing new | dedup vs SEEN, or it never ends |
| loop-until-budget | the user gave "+500k" | `while (budget.total && budget.remaining() > X)` | without `budget.total` it runs to the 1000-agent cap |
| completeness critic | "what's missing?" matters | a final agent lists modalities not run, claims unverified | its findings are the next round |
| self-repair loop | output can be checked by running something | write -> run check -> fix, at most 3 times | the check is free; cap the fixes |
| staged escalation | most items are easy | low effort first; high effort only where the first pass disagrees or fails | pay for hard items only |
| canary | a fan-out over many items is untried | run ONE item through every stage, read it, then the rest | resume reuses the canary |
| plan gate | building is the expensive half | return the plan unless `args.go` | the cheapest stop there is |
| map-reduce | a corpus too big for one context | pipeline summarizers -> 1 reducer | summaries carry file:line so the reducer can cite |
| red team / blue team | a defence or a claim must hold | builders, then attackers who see only the result | attackers get no builder notes |
| operator compile | the design is a chain of scout/hunt, canary, fan, refute, bracket, dedup, critic, gate, act, report, and the spark blocks ledger (rules pinned word for word), prove (a red check per item first), sweep (re-check every item after act) | `opsGHM.py compile <spec>` | 0 tokens to write; `search` prices every variant |
| composition | a saved workflow already does a step | `await workflow('<name>', args)` | one level deep only |
| worktree builders + merge judge | rival implementations of one change | N builders with `isolation:'worktree'` -> tests -> pick | disk + setup per builder |

Seven of these come as skeletons that dry-run through every phase once their TODOs are filled:
`makeGHM.py flow <name> "<what>" --pattern fan-verify|judge-panel|loop-until-dry|self-repair|canary|tournament|map-reduce` (with a fixture).
`flowGHM.py storyboard <name>` draws any of them on one screen.

## Lenses (33 strategies, 11 viewpoints, 7 philosophies)

Full list, sources and rules: `workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/2_strategies_viewpoints_philosophies.md`.
The designer deck (`angles`): lean, rigorous, inventive (default), operator, adversary, scientist, artist.

**Strategies, one rule each**: jidoka (every step has a pass/fail that halts) · andon (BLOCKED is a valid return) ·
poka-yoke (make the wrong action impossible by shape, not prose) · WIP limit (cap fan-out and spawns) · Theory of
Constraints (optimise only the slowest stage) · checklists (READ-DO for procedure, DO-CONFIRM for judgment, under 9
items) · pre-mortem (5 failures, a guard each) · OODA (each loop pass re-reads real state) · commander's intent ·
mise en place (gather inputs before fan-out; one owner per output path) · surgical time-out (a gate right before the
irreversible) · CRM (a `concerns` field; read claims back against evidence) · chaos engineering · mutation testing
(seed a defect; the verifier must catch it) · property tests (invariants, not golden strings) · canary · A/B (one
change per iteration) · double diamond (confirm the problem before fanning out answers) · Wardley (code for
commodity steps) · red team (reviewer shares no context with the author) · Delphi (blind, then one revise, 2-3
rounds) · wisdom of crowds (independent, diverse, aggregated) · boosting (retry only the failures) · MCTS /
successive halving (cheap probes, then spend on the top k) · annealing (big edits early, small late) · negative
selection (allowlist the expected shape) · stigmergy (pass paths, not payloads) · evolution (fitness before the
loop; keep the best so far) · Conway (split agents along data contracts) · Gall (a working simple slice first) ·
Goodhart (never paste the grader's rubric into the author's prompt) · Ashby (a catch-all path to a human) ·
storyboard (the whole plan on one screen; prompts generated from it).

**Viewpoints** (the Judge reads the final design through each): the runner · the reader of the result · the budget
holder · the attacker · the future maintainer · the subagent that sees only its prompt · the auditor · the newcomer ·
the operator at 3am · the skeptic scientist · the artist.

**Philosophies**: Popper (every result carries the check that could have failed it) · pragmatism (accept by running,
not reading) · Stoic control (retry and validate what you control; treat model randomness as weather) · wu wei / via
negativa (each design names one stage it cut) · kaizen (every live run leaves one lesson; a lesson seen twice changes
the workflow) · Unix (one job per agent, JSON in and out) · Bayes / antifragility (small capped bets; failures feed back).

**From the science** (note 1; abstracts verified, figures marked [U] are from memory): automated designers (ADAS,
AFlow, MaAS) win by searching compositions of tested operators against a held-out eval and keeping an archive of
failures; MAST finds most multi-agent failures in specification and design, then inter-agent misalignment, then
verification and termination, and says prompt fixes alone do not cure them; a judge shows position, verbosity and
self-preference bias, so hide labels, vary order, and prefer an executed check; majority vote often matches debate
at equal compute.

## Fascinating, and worth a look when designing

- A workflow is deterministic code wrapped around non-deterministic agents: the code decides fan-out, stop and
  gate; agents only judge. Push every decision you can into code.
- The positional cache makes a workflow an editable experiment: change stage 5's prompt, resume, and stages 1-4
  come back free.
- A stub dry run (flowGHM) runs the control flow with fake answers: it is a unit test for orchestration. Generic
  stubs stop at a script's own validation (branch-sieve's reached 1 of 6 phases), so a saved workflow ships
  `<name>.fixture.json` ({args, stubs by agent label}) that drives it through every phase; `check` reports
  "reached N of M phases", and the gate makes every fixture reach all of them.
- Workflows can design workflows: `githubmaster.js` is one; its output is checked by the same linter it obeys.
- Naming: Max's word-blend rule (word1-word2 = a word for what lies between and is shared by both) makes good
  workflow names: "ramble-forge", "scout-fan", "doubt-sieve".

## Real examples here

- `.claude/workflows/githubmaster.js`: the designer (Distill with intent and falsifier, Scout with a mood board,
  Design from a lens deck, a blind Judge with pre-mortem and 11 viewpoints, plan gate, budget stop, Write with a
  self-repair loop on `flowGHM.py check` incl. chaos, Stranger x2, Refine, a canary for the first live run).
- `.claude/workflows/ramble-forge.js`: ramble to one GithubMaster piece (plan gate, MVP, stranger passes).
- `.claude/workflows/branch-sieve.js`: `githubmaster`'s first product: a pre-PR review of a branch against the house
  rules, every finding re-tested by a separate disproving agent, a planted canary in every run. Dry-run through all
  6 phases by its fixture; not yet run live.
