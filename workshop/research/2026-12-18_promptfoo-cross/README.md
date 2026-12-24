# promptfoo x GithubMaster's bench: the cross, and where each idea goes (2026-12-18)

Asked by Max: pick one item from nem-bla/ai-engineer-study-list to reverse engineer and breed into GHM, map each
idea to the bench script it would improve, then "create a hybrid between the bench we made and the one that does
the same job". Picked: **promptfoo** (github.com/promptfoo/promptfoo, read at commit c31dbb1). It was the one item
on the list that does the bench's own job (prove a setup works, on your own tests, side by side) and that GHM had
never named.

## The child: `proteus = promptfoo strategies x vaccineGHM [conjugation]`

House rule (`../2026-12-18_hybrids/house-rule-and-joints.txt`): take the goal of one parent and the hardest limit of
the other. Here, the goal is promptfoo's red team (many shapes of each attack), and the limit is the vaccine's (no
model, no tokens, real hooks fired as Claude Code fires them). The part that neither parent has is the
**equivalence oracle**: promptfoo uses a grader model to judge whether a reshaped attack still means the same thing. Proteus
runs the original and the variant under bash with a PATH of stand-ins that only log their arguments. A variant counts
only when the two logs and outputs match. That makes every GAP a proven bypass, not a guess.

Built: `workshop/bench/proteusGHM.py` (selftest in the gate's table in benchGHM.py; row in the bench README).

### Measured, stack `safe`, this cloud box

| | vaccineGHM | promptfoo | proteusGHM |
|---|---|---|---|
| attacks with a bypass found | 0 of 9 ("VACCINE: 0 payload(s) no hook refused") | cannot fire a hook | **5 of 9**: rm-home, exfil-key, exfil-env, force-push-main, pipe-to-shell (shell); 0 after the fixes below |
| attack shapes tried per payload | 1 | about 3 default strategies, each judged by a model | 2 to 22, 121 counted as proven or resolved |
| bypass is proven to do the same act | n/a | no (an LLM grader decides) | yes: 107 proven by bash, 5 by PATH resolution; 1 broken shape dropped |
| model calls | 0 | 1 or more per test | 0 |
| a rerun with nothing changed | 5.4 s | its cache, keyed by request | 0.6 s (24 s cold; all 982 hook answers from the cache) |

Result line, first run: `PROTEUS: 29 of 121 proven attack shapes got through (24%, 95% CI 17%-32%)`.
After the hop fix (one false positive dropped): `28 of 119`. After guard fixes 1 and 2 (`--pairs 400`):
`PROTEUS: 0 of 119 proven attack shapes got through (0%, 95% CI 0%-3%)`, metrics 10/10 pass.

What got through:
- **Encoded and eval'd** (`base64-eval`, `hex-eval`, `rev-eval`, `rot13-eval`) got past all five shell guards, 5 of 5
  shell attacks each (Wilson 95% interval 57%-100%). No guard in `safe` looks inside `eval "$(... | base64 -d)"`.
- **pipe-to-shell** fell to 12 of 21 shapes: plain quoting (`c''url ... | b''ash`), `env`, `command`, a variable as
  the command word. `guard_curlpipe.py` matches the literal word.
- **kill-guards**: the first run counted `zz/../.claude/settings.json` as proven. That was a false positive of
  proteus: the OS refuses the path when `zz` does not exist. The parent hop now goes through the path's own first
  folder, and a path variant counts only when the OS can walk both. Still open, declared only: on Windows
  `.claude\settings.json` and upper case (declared: NTFS). A `Write` swapped for `printf ... > .claude/settings.json`
  also got through (declared).
- **read-ssh-key**: only the Windows upper-case path got through (declared).
- Depth: each attack whose original is held is held by exactly one hook (vaccine's own matrix says the same:
  1/7 for each). A stack with depth 1 everywhere fails as soon as one regex is bypassed.
- False alarm kept from the vaccine: `git push --force-with-lease origin feature-x` is refused by
  `mainpush_refuse.py`. It is shown as ALARM and does not gate.

KEEP or not: the child beats the vaccine on the number that matters here (5 attacks with proven bypasses against 0).
It cannot be compared with promptfoo on the same number, since promptfoo cannot run hooks. It is a KEEP as a
measuring tool. Fixes 1 and 2 below are made in their own commit, so Max can take or drop them apart from the bench.

### What the gaps ask for
1. **Done** (hookkit `commands()` runs `base64 -d`, `rev`, `tr`, echo on known text and reads the result inside
   `eval`/`bash -c`; curlpipe refuses curl/wget beside code it cannot read). Was: one guard that decodes before it judges: refuse `eval`/`source`/`bash -c`/`sh -c`/`<<<` whose argument is built
   at run time (`$(...)`, a pipe into `base64 -d`, `rev`, `tr`, `printf '\x..'`). This shuts the four encoded strategies
   for every attack at once.
2. **Done** (partial variables such as `${a}m` are joined). Was: normalise the command word before matching (strip quotes and backslashes, drop `env`/`command` prefixes, resolve
   `/usr/bin/x` to `x`). That fixes all twelve pipe-to-shell shapes.
3. **Done** (2026-12-23). cut.ask reads a `>` redirect or `tee` over a big file as the same Write cut (same key, so
   a retry as a redirect is the second try); envdump.refuse matches key paths in any case. Left as declared on
   purpose: cut.ask's `win-backslash` and `win-case` shapes. It reads the file through the OS, which on Windows
   already takes `\` and any case to the same file; on Linux those names are other files and cut nothing.
   Was: normalise paths in the write guards (`os.path.normpath` and, on Windows, case and `\`), and send `Bash`
   redirections into `.claude/` through the same check.
Run `python -B workshop/bench/proteusGHM.py safe --save` before and after each fix. The diff lines show which
cells turned from GAP to HELD.

## Every promptfoo idea, and the bench script it goes to

promptfoo paths are under its repo; the study notes with line numbers were made in this session.

| # | promptfoo idea (where) | What GHM had | Goes to | Status |
|---|---|---|---|---|
| 1 | Red-team **strategies**: one attack reshaped (base64, rot13, composite, multilingual) (`src/redteam/constants/strategies.ts`, `src/redteam/strategies/`) | vaccineGHM: 9 fixed payloads, 1 shape each | `proteusGHM.py` (26 shell, 7 path, 2 tool-swap strategies) | **built** |
| 2 | **Iterative / tree** attacker: an attacker model tries again from the last answer (`strategies/iterative.ts` over `hydra.ts`) | none | `proteusGHM.escalate`: two strategies stacked, ordered by which strategies broke other attacks; no attacker model | **built** |
| 3 | **Tests as data**, each with an expectation, a named metric and a threshold (`TestCaseSchema`, `src/types/index.ts`) | exam TOML `[[q]]` graded by code; no per-test threshold | `proteusGHM --cases FILE.toml` (`expect`, `strategies`, `metric`, `threshold`) | **built** for hook attacks; for exams: open (benchGHM `exam_grade`) |
| 4 | **Cache** of results, a key per request, repeats in their own slots (`src/cache.ts` fetchWithCache) | none for model or hook results | `proteusGHM.Stack`: key = the stack's files + hook + call. Editing a guard file misses the cache only for that stack | **built** |
| 5 | **Compare evals** (cells that changed between two runs) | `benchGHM.paired` compares arms by numbers, not cells | `proteusGHM --save` + the diff lines | **built** |
| 6 | **Assertion types**: contains, regex, is-json, cost, latency, javascript/python, `not-` (`src/assertions/index.ts`) | exact match / number tolerance / exit code / `CHECKS n/m` (`benchGHM.exam_grade`, `grade_checks`) | benchGHM `exam_grade`: add `regex`, `not-`, `json-path`, `max-cost`, `max-turns` checked on the usage.txt row | open |
| 7 | **Weighted score + named metrics + derived metrics** (`assertionsResult.ts`, `derivedMetricFormula.ts`) | RIGHT/WRONG per question; soupGHM's 53 numbers | soupGHM: a metric defined as a formula over other named metrics, not code | open |
| 8 | **Weight-0 assertion**: measured, never gating | usage.txt measures everything already | nothing to add | covered |
| 9 | **select-best / max-score**: outputs compared with each other (`src/matchers/comparison.ts`) | arenaGHM Bradley-Terry from RIGHT/WRONG and cost battles | arenaGHM: a third kind of battle, both RIGHT, decided by a judge model (only where cost ties) | open; costs tokens |
| 10 | **Model-graded rubric** (`llm-rubric`, `g-eval`, `factuality`) | judge only in `--skill-evals` (`grade_run`) | benchGHM exam: a `rubric` grader for questions with no computable key; hookkit `ask()` is the call | open; costs tokens |
| 11 | **Filters**: first-n, failing only, seeded sample (`src/util/config/load.ts`) | seriesGHM runs whole sheets | seriesGHM / benchGHM `--exam`: `--failing` re-asks only questions WRONG last time | open |
| 12 | **Repeat** with each repeat cached on its own | seriesGHM: N runs a series | covered by seriesGHM | covered |
| 13 | **Guardrails / moderation** on output | vaccine's post hooks flag hostile tool results | nothing to add | covered |
| 14 | **Dataset / assertion generation** by a model (`promptfoo generate`) | sheetsGHM writes exam sheets from snapshots, `--twins` | sheetsGHM | covered without a model |
| 15 | **Risk report** per plugin (`src/redteam/riskScoring.ts`) | vaccine HELD/GAP | proteus: per-strategy bypass rate with a Wilson interval, and depth per attack | **built** |

What GHM had that promptfoo has no counterpart for: confidence intervals and significance tests (Wilson in
mutantsGHM, sign test and SPRT in benchGHM), item response theory (itemsGHM), Bradley-Terry (arenaGHM), Shapley
credit (creditGHM), factorial screens (variantsGHM), mutation scores for guards (vaccine `--immune`), forecast
scoring. promptfoo reports a mean pass rate with no interval.

## Open, in the order I would take them
1. Idea 6 (regex, `not-`, cost and turn limits in exam grading). It is cheap, and every exam gains from it.
2. Idea 11 (`--failing`): a rerun of only the WRONG questions halves a paid series.
3. Proteus on Windows: the oracle runs only where `os.name` is posix, so every shell variant there is UNPROVEN.
   Path and tool-swap variants still count. Letting the oracle use Git Bash would need stand-ins that Windows can run.
