# Forge: an idea's whole life, from a wish said once to a piece the bench has measured

GithubMaster guards space: where files go, what may run. The forge guards the *time* of ideas. A wish Max said does
not evaporate. A plan does not sit unread. A piece built does not stall before it reaches a stack. The same mistake
is not made twice. The ideas behind it: a ramble, the four questions, references, a plan read before building, an
MVP, a stranger's eyes, and the process kept so nothing starts from zero.

```
          well ──► heat ──► FORGE (the workflow) ──► card ──► life ──► lessons ─┐
   Max's wishes    where the    distill scout plan     the run's    rambled → planned →   what strangers  │
   already in the  conviction   build stranger refine  record       built → merged →      sent back twice │
   repo, ranked    is                                               reachable → measured                  │
          ▲                                                                                               │
          └──────────────── the next ramble starts with all of it ◄───────────────────────────────────────┘
```

Everything around the workflow is code reading the repo: **no tokens** until the forge itself runs.
Nothing here is read at session start. Nothing is wired to a hook. It writes only `cards/`.

| File | Holds |
|---|---|
| `.claude/workflows/ramble-forge.js` | the forge: six phases, each running a house recipe (below) |
| `forgeGHM.py` | the one command: `well`, `heat`, `args`, `record`, `life`, `lessons`, `deck` |
| `cycle.py` | the cycle's reading: well, heat, life, lessons (uses lookGHM, presetGHM and watch.mood, never copies them) |
| `deck.json` | profiles (how far a run goes) and strangers (who walks the result). Yours to edit |
| `cards/` | one card per run and `ledger.jsonl`. Made on first use |

## What is proven, and what is not (2026-12-04)

| Part | Status |
|---|---|
| `well` | Proven on the real repo: it finds 16 asks, one said three times. With `workshop/maps/ASKED.md` it knows exactly which are answered and what gap is left. Without the map it guessed and was wrong. |
| `heat` | Tested on the video's own words (hot, tentative, pain). Not yet tested on a real forge run. |
| the forge (workflow) | One real run, to the plan (`cards/2026-12-02_all-work-pushed.md`); it waits on Max. No piece has been built with it. A run costs 1 to 10 agents. |
| the graph pre-scout | Proven on the real repo: `args well:<n>` on the "all our work is saved" ask gives Scout the five remember functions and their callers, at zero tokens. A ramble in most of an ask's words gets the same. |
| `life`, `lessons` | Tested only on made-up data; they need real runs to mean anything. |

The cheapest real test: `forgeGHM.py args well:1 --profile sketch`, which runs 1 agent on the top open gap.

## A run

    python -B workshop/build/forge/forgeGHM.py well               # what Max already asked for, unanswered first
    python -B workshop/build/forge/forgeGHM.py args well:1        # or args "<a new ramble>"

`args` prints the workflow's args. It also lists pieces, presets and recipes that already sound close; read those
first. Run the workflow `ramble-forge` with those args. It stops after the plan. To revise, add `--notes "<what to change>"`
and pass `resumeFromRunId`. To build, use `--profile build`. The result lands on a `forge-<slug>` worktree branch. It is
never pushed or merged. Save the returned object, then `forgeGHM.py record <file>`.

## The four readings

**well:** the quoted wishes in `loadout/practices/`, the handoffs and the wayfinder maps, each with where and when it
was said. The same wish said in several files counts once, with its echoes: saying it again is how a wish shows demand.
Each one is looked up in `workshop/maps/ASKED.md`, the demand map, which says whether it is a wish, a ruling, a task or a question; whether it is answered, and by what; and what gap is left. Open
gaps come first. `args well:<n>` forges only the gap, and Distill is told where Max said it, so it quotes him instead
of rewording him. An ask not in the map yet falls back to a word-match guess, shown as a guess.
When the ask has a `where` (the functions that answer it), `args` asks graphify what depends on each one and
hands that to Scout: the existing code it starts from, found at zero tokens.

**heat:** each clause is marked *pain*, *hot*, *plain* or *tentative*. The pain signs are watch.mood's (how the owner
sounds when stuck), plus words like "I don't like". Hot means need, must, really, literally, or a word said twice.
Tentative means maybe, sort of, something like. Distill must find the one thing in a hot or pain clause. Tentative
clauses become questions. Try `forgeGHM.py heat "<anything you said>"`.

**life:** where every forged idea is now, read from git, lookGHM and the bench. The stages are
`●ramb ●plan ●buil ○merg ○reac ○meas`, then what comes next. An idea still waiting after 7 days is marked STALLED.
Being built is not shipped. Reachable (in a stack or preset) is. Measured is done.

**lessons:** a stranger finding that comes back in two or more runs. The next run's Plan and Build are told to prevent it.
This is the forge learning from its own reviews.

## The forge's phases, and the house recipe each runs

| Phase | Does | Runs |
|---|---|---|
| Distill | the four questions, the one thing (from the heat), who it is for. Too big becomes a map | `recipes/grill-and-quote.md` |
| Scout | is it built already; where it sits beside what exists; references on top of the templates | `recipes/find-before-build.md`, `/triangulate` |
| Plan | the bet (Failed, Why, Change, Moves, Risks), the MVP, its checks and claude-usage, the lessons | `/bet-first`, `makeGHM.py steps piece` |
| Build | scaffold and fill in a worktree; checks; commit there | `makeGHM.py piece`, the main-folder guard |
| Stranger | each stranger in the deck, blind to the others | `deck.json` |
| Refine | fix what blocks; taste notes left for Max; the bet settled in one word | evolveGHM's verdicts |

Profiles (`forgeGHM.py deck`):

| Profile | Agents | What it runs |
|---|---|---|
| `sketch` | 1 | Distill only |
| `scout` | 2 | up to Scout |
| `plan` | 3 | up to the plan; the default |
| `well` | 3 | up to the plan, for a wish drawn with `well:<n>` |
| `build` | 7 | all the way |
| `gauntlet` | 10 | all the way, with four strangers and a recipe draft |
| `blend` | 3 | up to the plan, from two ideas |

The strangers are newcomer, cost, **max-taste**, breaker, future, plain, twin, constitution and other-agent.
max-taste holds the work to Max's rulings in `loadout/practices/README.md` and quotes the row it breaks.
`--blend "<A or well:n>" "<B or well:n>"` finds the third idea between two: word1-word2=word3.

The workflow designer `githubmaster` uses the same readings: `flowGHM.py args "<ramble>|well:<n>"` gives it the heat,
the source and the lessons, and `flowGHM.py record <result.json>` keeps its run here as a card (kind `workflow`), so
lessons learned designing workflows and forging pieces are one list.

## Check

    python -B workshop/build/forge/forgeGHM.py --selftest
