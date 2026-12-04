# MAP: every AHE idea, met with GithubMaster's

AHE in one line: hold the model fixed and evolve the harness around it. Each loop has three steps: evaluate, then
read the traces, then make edits that each carry evidence and a prediction. The next loop's results prove each
prediction right or wrong. AHE paths below are relative to `brain/harnesses/agentic-harness-engineering/`.

Status: **built** = in `evolveGHM.py` now. **here** = GithubMaster already had it, often under another name.
**open** = mapped, not built; it would change an existing piece or tool, so it waits for Max (practices: a draft is
not put into anything until he says so).

## 1. AHE's three observabilities, one by one

### Component observability: the harness as orthogonal, git-tracked files

| AHE idea | where in AHE | GithubMaster's own idea | status |
|---|---|---|---|
| harness split into 7 file-level components | `evolve_prompt.md` components table | a piece = `loadout/<kind>/<thing>/<thing>.<variant>/`; stacks and presets compose them | here |
| each component is git-tracked; every edit can be audited and undone | workspace is a git repo, tags `iteration_N` | the repo is git; `pieces_sha` hashes a preset's whole piece set, so an edit is a new version | here |
| constraint level: prompt, tool_desc, tool_impl, middleware, skill, sub_agent, memory | `change_manifest` `constraint_level` | none. A kind (guards, checks, kits) says what a piece is for, not how it acts. One kit may add a rule text, a tool and a hook | **built**: `--level` on every bet, from `text` (advice) to `guard` (a refusal). Two levels AHE lacks: `gate` (Stop sends back) and `guard` (PreToolUse deny) |
| "same failure 2+ times at one level: change level" | `evolve_prompt.md:103` | none | **built**: settle prints `PIVOT <q>` with the other levels |
| a new component must be registered (`code_agent.yaml`) | `evolve_prompt.md:107-111` | a piece is live only once a stack or preset names it; `applyGHM.needed` reads "needs X installed first" | here |

### Experience observability: raw traces distilled in layers

| AHE idea | where in AHE | GithubMaster's own idea | status |
|---|---|---|---|
| L1 overview, one line a task | `analysis/overview.md` | `exams.txt` one line a run; `armsGHM` one line an arm | here |
| L2 detail per task: trace paths, analysis, verifier output | `analysis/detail/<task>.md` | usage.txt row per question with `transcript`, `turns`, `tool_calls`, `rereads`, `denials`, `compactions`, `stop`, `checks` | **built**: `diff --why <q>` prints each run's counts and transcript path, by version |
| L3 raw trace, read rarely | trace json | the transcript jsonl a row names | here (via `--why`) |
| a model reads each trace and writes root cause + "general lesson" | Agent Debugger, `adb ask` | `benchGHM --hindsight` reads transcripts; `distillGHM` turns a transcript into a note | open: an LLM digest per failed question costs tokens; `--why` gives the free layer first |
| verifier output "the agent NEVER sees" | debugger prompt | exam sheets' hidden `tests`, copied in after the session | here |
| pass@k, k rollouts per task | `compute_stats` | repeated runs per arm; `--paired` sign test; `--odds` with Benjamini-Hochberg | here; **built**: diff and settle warn when a question ran once |

### Decision observability: every edit is a falsifiable bet

| AHE idea | where in AHE | GithubMaster's own idea | status |
|---|---|---|---|
| 4 fields per edit: failure evidence, root cause, targeted fix, predicted impact | `evolve_prompt.md:19-25`; strict schema `skills/agentic-harness-engineering/references/change-manifest-schema.json` | cards' `rests on` / `floor` / `dies if` (prose); `lift.decider`'s `Falsifier:` line (in a workspace, not on the bench) | **built**: `bet` refuses without `--failed --cause --fix --fixes --risks --level` |
| `at_risk_regressions` never empty | `skills/agentic-harness-engineering/references/docs/rollback-strategy.md:134` | none | **built**: a bet needs at least one risk |
| prediction locked before the result | staggered generations | the unbuilt `bench.lock` idea (`21-syn.md:48`, candidate 5) | **built**: a bet is hashed (`lock`), stamped with time and git HEAD; rows of a new sha run before the bet are named and not counted |
| attribution: predicted ∩ flipped, risks ∩ regressed | `evaluate_changes` | `--rent` (leave-one-out per piece), `--paired` | **built**: `settle` |
| verdicts EFFECTIVE / PARTIALLY / MIXED / HARMFUL / INEFFECTIVE, mapped to keep / redesign / roll back | `evolve.py:2283-2311`, query §8 | none persisted; `--rent` / `--odds` verdicts are printed only | **built**: EFFECTIVE, PARTLY, MIXED, HARMFUL, NO EFFECT, with the next step and the `git checkout` to roll back |
| unattributed regressions | `evolve.py:2327` | none | **built**: "regressed and named by no bet" |
| rollback is a new change, by hand | `type: rollback` | git only; no piece has an uninstaller | here: settle prints the command, never runs it |

## 2. The loop itself

| AHE idea | GithubMaster's own idea | status |
|---|---|---|
| staggered generations: `input/` (evaluated) and `evolve/` (next) | rows of the old `pieces_sha` are the before, rows of the new sha the after | **built**: `versions()` |
| per-task transition table: flipped, regressed, stable pass/fail, infra | none | **built**: `diff` |
| task stability: a task both passing and failing is unstable, not a target | none | **built**: noise refused as a bet target |
| infra exceptions left out; timeouts count as failures | verdicts NO KEY (grader broke) and NO ANSWER (no answer) | **built**: NO KEY left out, NO ANSWER counts as WRONG |
| retention rate, net = flips - regressions | none | **built** |
| "regressions first, protect stable passes" | `checkup proof()`: STACKS.md has no ✗; INCIDENTS.md has no OPEN | **built**: diff lists REGRESSED first, stable passes as "protect" |
| `evolution_history.md`, `task_history.json`: memory of what was tried | `TESTS.md` (indra memory of tests), `ledger.py decide` "was ... until ... because" | **built**: `changes.txt` plus `show` |
| best-ever snapshot | `presets/use/` vs `experiments/`; `blessGHM` receipts | **built**: `show` prints a receipt only for an EFFECTIVE bet that also held on its `--transfer` sheet; `blessGHM` fails a blessing whose `chg-N` receipt does not hold (`receipt_holds`) |
| stop at target pass rate / max iterations | an exam is run by hand, one at a time | not needed: Max runs each loop |
| best-of-N variants in git worktrees with strategy hints | arms `<preset>~<piece>`; `benchGHM --worktree` | here; open: a bet across 2 variants |
| explore agent (reads source and web once, at iteration 1) | `workshop/research/`, `wayfinder/` notes, the cards | here (done by people and sessions, not a tool) |
| `LongTermMEMORY.md` a component the optimizer may edit | memory kits: `memory.base`, `fractal`, `ledger`, `cache.handoff` | here: bet `--level memory` |

## 3. Guards against fooling yourself

| AHE idea | GithubMaster's own idea | status |
|---|---|---|
| no task-specific logic, no hardcoded answers | sheets frozen by sha12 label; `--keep` / `--refs`: a grade must fail untouched and pass with the reference | **built**: settle flags `FITTED` when a piece's files name a question it was bet to fix |
| don't reverse-engineer tests from traces | hidden `tests`; "no weak nonapplicable tests" (practices) | here |
| don't touch the LLM config: broad, untraceable regressions | `.claude/settings.json` deny list protects config | here; a bet at `--level setting` is allowed but named |
| don't delete the original rules | `dupes` / `island` checks; owner-only `config/checks.txt` | here |
| no held-out split during evolution; transfer test after | several sheets per question family (wide, long, resume, cloud) | **built**: `bet --transfer <sheet>`; the receipt waits until the arm is benched there under both versions with no regression |

## 4. What GithubMaster gives back to AHE (the other half of the hybrid)

| GithubMaster idea | AHE's gap it fills | status |
|---|---|---|
| leave-one-out arms `<preset>~<piece>` and `--rent` | AHE admits it cannot map a file to a task (`evolve.py:2295`) | **built**: an unforeseen regression points to the `~piece` arm and `--rent` |
| "a cheap WRONG is a loss" (`armsGHM`); cost per row | AHE scores pass rate only | **built**: cost before -> after beside every verdict; `--cheaper` makes cost part of the bet |
| STALE: sides more than 7 days apart or on other machines (`--rent`) | AHE assumes one run environment | **built**: STALE note, and a bet compares one model only |
| hard levels: `gate`, `guard` | AHE's strongest lever is middleware | **built**: in `LEVELS` |
| append-only records, generated pages never hand-edited | AHE rewrites `iteration_scores` on resume | **built**: `changes.txt` append-only |
| "rolling back is Max's decision" | AHE's agent rolls back itself | **built**: settle advises, never acts |

## 5. The four Max approved (2026-11-28), and what is left

| # | item | status |
|---|---|---|
| 1 | blessGHM checks a `changes.txt chg-N` receipt | **built**: `false_receipts()`; a false one prints `FALSE RECEIPT` and exits 1. Prose receipts unchecked |
| 2 | incidents as a sheet | **built**: `benchGHM --incidents` writes a usage row per replay (arm `incidents:<where>`, sheet `incidents.txt`, sha `incident_sha`, q = the id column in INCIDENTS.md); `bet` on an `incidents:` arm uses that sha. INCIDENTS.md is regenerated only by the next real replay |
| 3 | transfer before blessing | **built**: see section 3 |
| 4 | evolveGHM in `config/checks.txt` | **not done by a session**: the file is Max's. `evolveGHM.py audit` (locks intact, ids once) is ready for it |

Still open: a digest per failed question (AHE's Agent Debugger), only after `--why` proves too thin: it costs tokens.
