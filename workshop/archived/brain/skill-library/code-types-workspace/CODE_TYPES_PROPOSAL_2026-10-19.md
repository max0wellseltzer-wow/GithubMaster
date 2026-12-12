# CODE types: proposal for Max's approval (2026-10-19)

One page, as promised: names, definitions and the three decisions. Nothing is built until Max approves (or edits)
this page.

## The idea in one line

Coding is not one job. A honeybee queen and a worker carry the same DNA; what they are fed switches which genes
are expressed. Every Claude instance is the same genome. A CODE type is the "royal jelly": a profile that switches
its planning depth, tempo, tools, proof and memory so it is an expert at one kind of code. (Metaphor found by
kingdom-sweep; the mechanism is epigenetic-switch: a frozen base plus an overlay of marks, and clearing the marks
reverts to the base.)

## The 16 types (names are proposals: bred by word-sex where a child was good, otherwise coined)

| # | name | definition: the purpose of the code | plan | tempo | strategy | done when |
|---|---|---|---|---|---|---|
| 1 | **Keelwright** | strategic, long-lived code many things will stand on: core libraries, data models, architecture | deep | delta (slow, long view) | K (few, careful) | its interfaces have a written contract and a test each |
| 2 | **Quind** (quick x hand) | small, clear code that should be finished fast: one-off script, small utility, obvious addition | none | gamma (fast, focused) | clone (known pattern) | it ran once on the real input |
| 3 | **Rootmend** | make broken behaviour correct: bug, crash, wrong result | light | beta | K | a test that was red is green, and the diff is minimal |
| 4 | **Whetstone** | make existing code faster or cheaper without changing its answers | light | beta | K | same answers proved + a benchmark |
| 5 | **Trapsetter** | tests and checks whose job is to fail when something is wrong | medium | beta | r (many planted bugs) | planted mutants are killed |
| 6 | **Intact** (intake x intact) | get outside data in correctly: APIs, downloads, feeds, parsers | medium | beta | K | a real sample passes the schema |
| 7 | **Assayer** | research code that answers a question honestly: backtests, measurements | medium | theta (open, exploratory) | r | pre-registered, beats its null |
| 8 | **Wardsmith** | safety code that blocks bad actions: hooks, gates, money and secret boundaries | deep | beta | K | bypass attempts fail |
| 9 | **Splicer** | connect existing pieces and land them: merges, wiring, CI, push | light | alpha (calm, steady) | clone | the full check suite passes |
| 10 | **Pruner** | remove or simplify without changing behaviour | medium | alpha | K | net-negative diff, same answers |
| 11 | **Spatch** (sketch x spark) | throwaway prototype to see if an idea has legs | none | theta | r | someone looked at it; it is labelled disposable |
| 12 | **Marvey** (map x survey) | read, understand or audit code without changing it | none | alpha | clone | every claim cites file:line; zero edits |
| 13 | **Ferryman** | make code work on another OS, platform or language | light | beta | clone | parity on the same inputs |
| 14 | **Crace** (face x craft) | human-facing output: CLIs, HTML pages, reports | medium | alpha | r (variants) | a command tour on real data finds no friction |
| 15 | **Nightwatch** | unattended code: schedulers, long jobs, pollers, restarts | deep | delta | K | a soak run survives a kill and a restart |
| 16 | **Loomwright** | skills, prompts and the agent harness: Claude-behaviour code | medium | theta | r | beats the no-skill baseline in an eval |

"Strategy" is reproductive-strategy's measured regime map (`repro.py map`): a target that holds still with costly
defects -> K; holds still with cheap defects -> clone; a moving target -> r. That is Max's example made precise:
Keelwright never under-plans, Quind never over-plans.

## Evidence the partition holds

- **Distinct** (chimera, 16 types as parents, 120 pairs): every pair clashes on at least 2 of the 6 invariants. The
  closest pairs are Rootmend x Whetstone and Keelwright x Nightwatch (2 each).
- **Covers real work** (60 of Max's real prompts from his transcripts, seeded sample, classified by a separate agent):
  - 42 were coding requests, and 38 of them fit a type.
  - The other 4 are open mandates ("do what is most productive"). That is a routing step, not a missing type.
  - The 18 non-coding prompts (status, questions, pastes) need a front door that says "not a code type".
- **Overlap is real but structured.** 19 prompts had a genuine second type, most often Marvey -> Splicer ("check what
  is merged, then land it"). So a request is often a short chain of types, and the profile switches at each step.
- **Weak spots.** Loomwright took 15 of 60 (my sampling words included "skill", which inflates it). Within it,
  plan/rules documents are arguably not code, so they route to Keelwright or out of the family. Whetstone,
  Ferryman and Nightwatch got 0 hits in 60. They are kept because each is a narrow, real need on this PC (speed-proof,
  windows-port-audit and long-job already exist and get absorbed).

## Decision 1, the partition: by purpose (done above)

Each type absorbs the skills that already serve it, grafted on (cross-breed's operator) and never copied. Examples:
Whetstone grafts speed-proof; Trapsetter grafts plant-the-bug and mutation-audit; Assayer grafts pre-register and
signal-nulls; Wardsmith grafts hook-preflight and guard-respect; Splicer grafts land-a-change; Pruner grafts
code-cage's net-negative bar; Marvey grafts birds-eye and code-kaleidoscope.

## Decision 2, profile strength: written profile plus enforced parts

Each type is one skill folder: a SKILL.md profile with Max's fields (personality, strategy, protocols, actions,
state, brainwave/tempo, abilities, memory, toolset, context, harness, build) and a `profile.json` of marks over
the shared genome. The genome is Max's standing rules (paper-only, the pen, keys, memory), which no type can
switch off. Following rules-binding-audit's principle that every rule names its mechanism or is marked advisory,
the enforceable marks get a mechanism:
- scope: a check per type, e.g. Marvey blocks edits, Trapsetter may only touch tests, Pruner's diff must be
  net-negative;
- proof: a done-check script per type;
- toolset: the allowed tools listed in the profile;
- memory: one memory note per type (what this type learned).

Personality and tempo stay written guidance, labelled advisory.

## Decision 3, selection: marker + auto + a dispatcher (the reading-dial pattern)

- **Marker**: `#keelwright` (or `#type 1`) for one prompt; `#keelwright on` keeps it until `#off`.
- **Auto**: the dispatcher reads the request and names the type, or a chain of types ("Marvey -> Splicer"), with one
  line of why. It also says "not a code type" for status and questions, and "open mandate: pick the work first".
- **Dispatcher skill** (`code-types`): the family's front door and its only router. Its eval set is the 60 labelled
  prompts above (a 61st type would need new prompts first).

## What Max decides now

1. The 16 names: keep, or replace any.
2. Whether plan/rules documents belong in the family (a 17th type) or stay outside.
3. Go ahead and build: the dispatcher first, then the 16 profiles, each with its done-check and an eval.
