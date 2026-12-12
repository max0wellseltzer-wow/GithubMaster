# Does a card at session start cut discovery at a multi-repo root? (2026-12-04)

What this page holds: an A/B of the "map before the first call" idea, at the folder where cloud sessions with many
repos start (`/home/user`, which has no `.claude` folder and so no hooks today). 90 real headless sessions, haiku (36 in version 1, 54 in version 2).

## Why

`../2026-12-04_lace-0-self-autopsy`: 55% of priced cost over 18 transcripts went on find calls, and 120 of 175
find calls were chained to the answer before. Batching cannot remove those. Only knowing more before the first call
can. The neural-lace run of the same day kept two strands for this (`workspace-card`, `fractal-parent-start-line`).
Both were amended: neither counts until a `/home/user` session actually loads it.

## How

- `ab.py`: one fresh `claude -p` per question per arm, started in `/home/user`, edits and web tools off. A card is
  given to that run only (`--settings` with a SessionStart hook that prints it); nothing is installed.
- Arms: **bare** (no hook, as today), **fractal** (`card_fractal.txt`, 10,530 bytes: every repo's existing fractal
  root card) and **map** (`card_map.txt`, 1,614 bytes, made by `mapcard.py`: each repo's README sentence and its
  biggest folders). Both cards are generated from files. Neither was written to answer the questions.
- 4 questions whose answers sit in different repos, graded by code (`ab.py` QUESTIONS; each grader was checked to
  accept the right answer and refuse a near miss). Arm order rotates by question and rep, so the prompt cache does
  not favour one arm. 3 reps per question per arm. Priced with `roundtrips.py` (usageGHM's weights).

## Results (`rows.jsonl`; `python -I -B ab.py --table rows.jsonl`)

| arm | runs | right | median priced | median calls | median find calls | median tax | mean $ | $ per right |
|---|---|---|---|---|---|---|---|---|
| bare | 12 | 12/12 | 25,411 | 4 | 4 | 85% | 0.0031 | 0.0031 |
| fractal | 12 | 11/12 | 21,244 | 5 | 4 | 85% | 0.0029 | 0.0032 |
| map | 12 | 12/12 | 18,823 | 4 | 3 | 84% | 0.0029 | 0.0029 |

Per question, median priced (bare / fractal / map): cache-weight 27,592 / 27,795 / 45,765; assay-check 14,594 /
17,315 / 13,773; brace-count 10,839 / 11,196 / 11,373; gate-file 39,099 / 23,000 / 19,466.

Paired on the same question and rep: map cheaper than bare in 5 of 12, fractal cheaper than bare in 5 of 12, map
cheaper than fractal in 7 of 12.

## What it says

- **No measured saving on targeted lookups.** The medians suggest -26% for map, but the paired counts are coin flips,
  and per question the sign changes. A one-fact question costs 2 to 5 calls with or without a card, and the model
  finds the fact by grep about as fast as it could read the card.
- **The bigger card is not better.** Fractal (10.5 KB) saved nothing over bare. Its one wrong answer (gate-file,
  rep 0) was not the card's doing: the run reported Bash and the graph tool blocked (in `-p` mode Bash needs
  permission) and gave up.
- **Refusals were part of every arm.** Most calls were Bash (43 bare, 50 fractal, 44 map), and 14 of 49, 18 of 54
  and 14 of 47 tool results were refusals of a command that needed approval (counted in the transcripts). The share
  is about the same in each arm, so the comparison stands, but each arm paid for calls that did nothing. Version 2
  (below) tried to allow read-only Bash.
- **Not tested in version 1:** open exploration ("what already exists for X?"), which is what cost the self-autopsy
  session 13 calls. Version 2 tests it.


## Version 2: open exploration (`rows-v2.jsonl`, 54 runs)

Same arms and the same 4 lookup questions, plus 2 open ones (`ab.py` EXPLORE: "which files already measure or price
the tokens a session spends?", "what already exists to give a session a map or card at start?"). Right = at least 3
of 6 (or 2 of 3) known real files named; no card names any of them. `--allowedTools` was given a list of read-only
Bash verbs.

| questions | arm | runs | right | median priced | median calls | mean $ | $ per right |
|---|---|---|---|---|---|---|---|
| lookup | bare | 12 | 12/12 | 16,524 | 5 | 0.0025 | 0.0025 |
| lookup | fractal | 12 | 11/12 | 17,758 | 5 | 0.0025 | 0.0028 |
| lookup | map | 12 | 12/12 | 15,916 | 4 | 0.0026 | 0.0026 |
| explore | bare | 6 | 3/6 | 67,816 | 8 | 0.0080 | 0.0160 |
| explore | fractal | 6 | 2/6 | 52,596 | 6 | 0.0274 | 0.0823 |
| explore | map | 6 | 3/6 | 78,845 | 8 | 0.0094 | 0.0187 |

Fractal's explore mean is one run at $0.129 (what-prices-tokens, rep 0); without it, $0.0072. Paired with bare on
the same question and rep, explore: fractal cheaper 3 of 6, map 2 of 6; lookup: fractal 5 of 12, map 6 of 12.

What version 2 says:

- **No card helped open exploration either.** Fractal's lower median is not borne out pair by pair (3 of 6), and
  map was dearer. Open questions cost 3 to 5 times a lookup in every arm. The card does not change that.
- **The what-maps-start grader is too narrow.** All three arms mostly named `graphify-out/GRAPH_REPORT.md`, READMEs and
  CLAUDE.md files: honest answers that the grader did not list (1 right in 9). Read that question's "right" column as
  uninformative. Its cost column still counts.
- **The read-only Bash allowlist did nothing.** Refusals in the lookup sessions: 46 of 150 tool results in version 1,
  47 of 160 in version 2. The refusals name compound commands ("contains multiple operations"), and commands
  with a variable that cannot be checked before they run. A prefix allowlist does not cover either. So version 1's
  refusal caveat stands for both runs.
- Lookups were cheaper in version 2 than in version 1 (bare 16,524 vs 25,411 median priced) in every arm. With
  refusals unchanged, this run does not explain why. Do not read it as an effect of anything in this study.

**Verdict on the "map before the first call" strand:** across 90 sessions, two cards, and lookup and open questions,
no measured saving. Do not install a card at the multi-repo root for cost reasons.

## Limits

- One model (haiku) and 3 reps per question per arm.
- 6 questions, one of them with a grader too narrow to score.
- Cards were injected through `--settings`, not an installed hook.
- About 30% of tool results in every arm were permission refusals, in both versions.
