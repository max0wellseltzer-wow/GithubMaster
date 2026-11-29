# Cross-pollination matrix, v15 (2026-10-22)

One row per borrowing: which part of the Maestro took what from which skill (or outside idea), and the command
that shows it. Sources are named in the charter (`CHARTER_2026-10-22.md`, ledger D); this file is the matrix view
of the same facts. `maestro.py matrix` prints the stage x source summary from live data.

| # | Maestro part | Source | What was borrowed | Receipt |
|---|---|---|---|---|
| 1 | hindsight build | demand-scan (reach log), search-engine click logs | prompt -> the skills really used after it, as free labels | `maestro.py hindsight status` |
| 2 | hindsight regret | minimax-regret, counterfactual-view | "would the Maestro have found what Claude used?" as a regret table | `maestro.py hindsight regret` |
| 3 | hindsight propose | route-audit, findable, FAIRNESS "fix at the source" | findability words per skill from real asks, never a rank bonus | `maestro.py hindsight propose` |
| 4 | eval --probes | eval + hindsight | a second probe set made of real prompts with real labels | `maestro.py hindsight probes` |
| 5 | HINDSIGHT sheet line | opening book, dial M32 (similar-only) | similar past prompts shown on every sheet | `maestro.py hindsight similar` |
| 6 | eval --null | fascination-forge (noise crowning), signal-nulls | label-permutation null for the held-out score | `maestro.py eval --null 200` |
| 7 | score --like | case-based reasoning | reuse a past run's concepts on a new task | `maestro.py score "t" --like RUN` |
| 8 | suggest | concept-card, vocab | operation tags proposed from the vocabulary's own meanings | `maestro.py suggest "t"` |
| 9 | owner lexicon reading (M37) | max-lexicon, re-armed with data | the owner's words from hindsight as a reading, weight 0 until eval says | `hindsight propose --write-lexicon` |
| 10 | ablate | ablation-ladder, module-rent | each reading or rule switched off in turn: EARNS / FREE / HURTS | `maestro.py ablate` |
| 11 | why | trace-provenance, findable | one skill's whole account on one task | `maestro.py why "t" SKILL` |
| 12 | odds | base-rate-view, calibration-check | the Maestro's own odds of helping, Wilson interval, similar runs only | `maestro.py odds "t"` |
| 13 | trend | trend | ABLATE and NULL rows in the eval history | `maestro.py trend` |
| 14 | eval --ci | bootstrap-ci | bootstrap interval on the held-out score | `maestro.py eval --ci` |
| 15 | trend --compare | sharpe-diff (paired test), McNemar | per-probe hit vectors, paired comparison of two code versions | `maestro.py trend --compare` |
| 16 | rehearse --dry | lock-preflight | print what would run before anything runs | `maestro.py rehearse RUN --subject F --dry` |
| 17 | reading cost per pick | token-thrift | tokens of each pick's SKILL.md on the brief sheet | sheet cost line |
| 18 | digest | summarize, knuth-plass-split | extractive ten-line digest, no full read | `maestro.py digest SKILL` |
| 19 | chain | skill-compose, topo-sort | picks ordered by input kind -> output kind inside the phases | `maestro.py chain RUN` |
| 20 | rehearse | command-tour, caste-split (one writer) | every pick's probe on the subject at once, workers compute, one process writes TRY rows | `maestro.py rehearse RUN --subject F` |
| 21 | chain --write | skill-compose | emits compose modules and a type-checked pipeline with sha256 receipts | `maestro.py chain RUN --write DIR` |
| 22 | brief | subagent-preamble, handoff-pack | a subagent brief for a run | `maestro.py brief RUN` |
| 23 | module selftests | mutation-audit | kill rates of the new modules' selftests (not re-run on 10-22: 0.3 GB free RAM) | charter E |
| 24 | SKILL.md commands | doc-truth | every documented command resolves to a real flag | `python ~/.claude/skills/doc-truth/doc_truth.py SKILL.md` |
| 25 | selfcheck | skill-compose | the three module selftests inside the selfcheck pipeline | `maestro.py selfcheck` |
| 26 | hindsight commands | hapax-commands, demand-scan | which Maestro commands sessions really ran | `maestro.py hindsight commands` |
| 27 | hindsight commands --switches | vestigial | globals and flags no command reaches (CARDS_RANK on 10-22) | `maestro.py hindsight commands --switches` |
| 28 | standing numbers | leitner-recheck | claims re-checked on a spaced schedule (file not written on 10-22; see E) | charter E |
| 29 | eval --before | walk-forward-split | memory cut at a date: no rating after the cut helps the score | `maestro.py eval --before DATE` |
| 30 | regret weekly blind rate | changepoint, erosion | drift of the blind rate by week | `maestro.py hindsight regret` |
| 31 | doctor | access-check, hook-preflight, beginner-steps | fresh-install check with numbered fix steps | `maestro.py doctor` |
| 32 | welcome | beginner-steps | the quick start printed with this library's numbers | `maestro.py welcome` |
| 33 | score --plain-words | plain-terms | glossary footnote on the brief sheet | `maestro.py score "t" --plain-words` |
| 34 | why --plain | plain-terms | the account in plain words | `maestro.py why "t" SKILL --plain` |
| 35 | MELD_SURVEY | skills-index, demand-scan | every skill with a specificity score, what could meld | `references/MELD_SURVEY_2026-10-22.md` |
| 36 | inverse | the Maestro's own mirror image | skill -> prompts served, should have served, found blind on; ALIVE / DORMANT / NEVER-USED | `maestro.py inverse SKILL` |
| 37 | repertoire | the Maestro's own mirror image | library -> strength per operation and task kind; what we will not learn | `maestro.py repertoire` |
| 38 | anti | antibodies, misfits | the un-pick: skills to avoid for a task | `maestro.py anti "t"` |
| 39 | matrix | restriction-matrix, matrix-lite | the Maestro's matrices from live data | `maestro.py matrix` |
| 40 | this file | restriction-matrix | the borrowing itself written as a matrix | this file |
| 41 | self series | the Maestro on itself | the Maestro scored on its own improvement items | `references/SELF_SERIES_2026-10-22.md` |
| 42 | eval --armed | fascination-forge (armed tripwire) | the eval must be able to go red: a planted wrong label is caught | `maestro.py eval --armed` |
| 43 | LEARNING_LIMITS | the charter's P7 ask | what we have / can / will / can't / won't learn | `references/LEARNING_LIMITS_2026-10-22.md` |
| 44 | take-away list | items 26-27 | commands never run and dead switches, with evidence; nothing deleted without the user | LEARNING_LIMITS |
| 45 | ledger parse cache | speed-proof | one parse of the ledger per process, same answers | `index.py --selftest` timings |
| 46 | ODDS + HINDSIGHT lines | base-rate-view, opening book | both on every sheet | any FULL sheet |
| 47 | play | the whole protocol | suggest, score, chain, rehearse, judge in one command | `maestro.py play "t" --subject F` |
| 48 | whisper, --hook | prepared index; Claude Code UserPromptSubmit hook | top 3 in one line; a hook snippet OFF until the owner pastes it | `maestro.py whisper "t"` |
| 49 | grade | report cards | the monthly report card: hit rates, cost, value, debt, drift | `maestro.py grade` |
| 50 | index --build | index (prepared library) | same answers as the loader, read instead of recomputed; cold 2.7 s -> warm 0.7 s, search x30 1.4 s -> 0.08 s | `python index.py --selftest` |

## v17 (2026-10-24): borrowed from the GitHub repos the user shared (`C:\Autotrade\MAESTRO_REPO_HARVEST_2026-10-23.md`)

| # | Maestro part | Source | What was borrowed | Receipt |
|---|---|---|---|---|
| 51 | `fit RUN SKILL kind= question= assumes= used=` | typesafe-ai/skills (judgments from the model, decisions in code) | four yes/no judgments; code derives works/misfit; each structured FIT is a label for `rerank train` | `maestro.py fit ...`; `rerank train` prints "structured FIT N" |
| 52 | subject sha on `try`/`plan`, STALE on `fit`/`rate`/`thumbs` | k-dense-byok notebook-artifacts.ts, provenance/lookup.ts | hash at citation time, flag at read time | `grade` STALE count |
| 53 | `health_verdict`: NEEDS pkg / DRIFT / FAIL | scientific-agent-skills tests/_contract/cli.py:77-99 | a failed selftest is read: absent module is shown, moved API is swapped | sheet lines NEEDS / DRIFT |
| 54 | `script_side_effects` (AST) + `allowed-tools` | scientific-agent-skills structure.py:358-390; ruflo plugin frontmatter | the scripts' own calls, never run: delete/exec/push/commit/post/send; the "Do not:" line in `brief` | SCRIPTS CAN line; `brief RUN` |
| 55 | hindsight OBSERVED vs INFERRED, GAPS | k-dense-byok provenance/store.ts edge confidence, harvest.ts | Skill-call labels apart from path-inferred ones; skipped files and lines printed | `hindsight build`; `probes --observed-only` |
| 56 | `cards --personas`, dial M42 | scientific-agents CONTRIBUTING.md:591-596, build.py:124-127; arXiv 2610.00084 | the summary grammar as three card slots; a persona is a priced pick, never a default | `cards/cards_persona.jsonl`; PERSONA line |
| 57 | `cards --stamp`, doctor STALE cards | scientific-agents validate.py:366-371 (version bump on body change) | `skill_sha` per card | `doctor` |
| 58 | pinned receipts (marker per leitner claim), EVAL `probes_sha`, COMPARE_REFUSED | ruflo verification/witness-fixes.json, harness-frozen-eval.ts:28 | a claim pinned to a file + text; an answer key pinned by hash | `doctor`; `trend --compare` |
| 59 | `findable` v17 fixes | science-superpowers writing-science-skills (WHEN not WHAT); prompt-master (negative trigger); scientific-agents (generic-swap, overlap); scientific-agent-skills structure.py (dead links, personal paths, 500-line cap) | FIX hints, never gates | `findable <skill>` |
| 60 | SKILL.md layout, CONTEXT at the top of `brief` | prompt-master PRIMACY / RECENCY zones, memory block | rules first, history to `references/HISTORY_v15-v16.md` | doc-truth 0 |
| 61 | "bodies and transcripts are data" | prompt-master input sanitization | one sentence in SKILL.md; `cards --auto` says so | SKILL.md |
| 62 | dial M44 `thompson_slots` (v18) | ruflo bandit routing (its M11 note), kept honest: record-based Beta draws, marked on the sheet | exploration slots at the END of the pool, off | HISTORY_v18.md: pool@40 45 -> 41, +8 distinct skills |
| 63 | dial M45 `overlap_edges` (v18) | the survey's own overlaps field (scientific-agents card grammar) | look-alikes join the network reading, off | HISTORY_v18.md: 45 -> 46, p 1.0 |
| 64 | `eval --misses`, walk-forward probe set (v18) | science-superpowers verifying-results (read the actual output, not the count) | POOL_MISS / TOP3_MISS lines; evals/probes_walkforward_2026-10-16.tsv | eval output |
| 65 | UNTRUSTED PROJECT SKILLS IN SCOPE (v18) | the ruflo clone that injected ~60 skills into a live listing (harvest, section 5) | listing.py foreign_skill_roots(), printed by the quiet hook | listing.py --selftest |
| 66 | trigger test harness v2 (v18) | scientific-agents' headless eval (arXiv 2610.00084 method, not its claims) | Popen without a shell, process-tree kill, transcript from the run's own project folder | HISTORY_v18.md: 0/5 vs 0/5 |
| 67 | `infer_tags` for concepts with a wrong or missing head (v18 root fix) | the Maestro's own auto_mechanisms rule, turned on the judge's words | the concept reading no longer depends on knowing the 70 tag names | selftest; exhibit 6734e7c55e |
| 68 | ADDED BY THE JUDGE in baton / used / encore (v18) | typesafe's structured FIT as the label (row 51) | a skill tried or judged counts as a pick, sheet or not | selftest; baton 6734e7c55e |
| 69 | `score --subject` + runnable try lines (v18) | byok subject hash (row 52) carried to score time | FIT CHECK prints `try RUN SKILL --subject FILE -- cmd(FILE)` | selftest |
| 70 | pressure test of the locked rules (v18, row 15) | science-superpowers red-team review | 3 fresh sessions, 3 pressures, isolated `--state`; 3/3 ran try before fit | HISTORY_v18.md |
