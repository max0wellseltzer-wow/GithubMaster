# Code-quality techniques: measured evidence and fit for Autotrade (2026-11-02)

Scope note. I read the first 60 lines of tv-forge/errata.md and tv-core/errata.md and grepped the CRASH, CONCURRENCY, DATA, TIME and CONTRACT tags (output was cut at 60 hits), so the class descriptions below come from a sample, not all 290 entries. Papers were checked through abstracts, search summaries and a few fetched pages, not full texts; items I could not verify are marked. "Estimate" means my guess, not a measurement.

## What the errata classes look like (sample, C:\Autotrade\tv-forge\errata.md and tv-core\errata.md)
- TEST-GAP in the sample is mostly a wrong hand-computed expectation, not a missing test. In tv-forge E3, E5, E7, E9, E11, E12, E13 and E14 the code was right and the test expectation was wrong. A smaller part is tests that cannot fail (tv-forge E52 `... or "x" in p`; tv-core E10 a check that read its expected values from the thing under test) and survivors found by mutation (tv-core E8: 6 of 45 mutants alive).
- TRUST is bypassable gates: an always-truthy dict (tv-forge E1), caller-supplied bookkeeping believed (tv-core E15), a spec that could loosen its own alpha (tv-forge E15).
- CONTRACT is producer and consumer disagreeing: a field read that is never written (tv-forge E2), a provider that returns less than the caller assumed (tv-forge E38), a KeyError on a learned reason (tv-core E25), unbounded size, NaN and negative values (tv-forge E29).
- DATA and CRASH are edge values and gaps: ZeroDivisionError on identical gains (tv-forge E58), windows counted across data gaps (E31, E37, E55), shorts coerced to 1 (E41).
- CONCURRENCY in the sample is check-then-append outside the lock (tv-forge E42, E43). PLATFORM is Windows-versus-Linux behaviour (tv-core E13, E22, E24), found by CI and by real runs.

## 1. Mutation testing versus coverage
- Strongest evidence in this area. On 357 real faults in 5 Java programs, 73% of real faults were coupled to mutants, 17% were not, 10% needed a stronger operator, and mutant detection correlated with real-fault detection independently of coverage. https://homes.cs.washington.edu/~mernst/pubs/mutation-effectiveness-fse2014.pdf
- Coverage is a weak predictor. With suite size held fixed, 31,000 generated suites over 5 systems showed only low to moderate correlation between coverage and effectiveness (effectiveness was itself measured with mutants). https://cs.ubc.ca/~rtholmes/papers/icse_2014_inozemtseva.pdf and https://neverworkintheory.org/2021/09/24/coverage-is-not-strongly-correlated-with-test-suite-effectiveness.html
- Against: once suite size is controlled, the correlation between mutation score and real-fault detection is also weak (Defects4J and CoreBench), though high-mutation-score suites still beat random suites of equal size. https://conf.researchr.org/details/icse-2018/icse-2018-Technical-Papers/78/Are-Mutation-Scores-Correlated-with-Real-Fault-Detection-A-Large-Scale-Empirical-stu
- Against: noise. Google developers first called 85% of reported mutants unproductive; it became workable only by running on changed lines in review, capping mutants per line, and filtering operators by history. https://arxiv.org/pdf/2102.11378v1 (earlier report of usefulness rising from 20% to 80%: https://research.google/pubs/state-of-mutation-testing-at-google/)
- For: developers shown mutants in review wrote more tests, and mutants would have flagged the changes that introduced real bugs later fixed. https://arxiv.org/abs/2103.07189v1
- LLM era: Meta's mutation-guided test generation made 571 tests from 9,095 mutants over 10,795 classes, 73% accepted by engineers, but only 36% were judged relevant to the privacy goal (a company report, not independent). The same paper's LLM equivalent-mutant detector had precision 0.79 and recall 0.47, rising to 0.95 and 0.96 with preprocessing. https://arxiv.org/html/2501.12862v1
- Fit: the project already measured this locally (tv-core E8: 39/45 became 45/45). Maps to TEST-GAP (vacuous and untested branches), TRUST, CONTRACT. It cannot catch a wrong hand-computed expectation, which is most of the sampled TEST-GAP.

## 2. Property-based testing (PBT)
- Python corpus: 426 Hypothesis-using programs; on 40 projects each property test found about 50 times as many mutations as the average unit test, and 76% of the mutations found were caught within 20 generated inputs. I saw this only in a search summary of the OOPSLA 2025 paper (Ravi and Coblenz). https://api.crossref.org/works/10.1145%2F3764068
- Practitioners (30 interviews, Jane Street): used mostly for components of complex systems; hard parts were writing properties and generators and judging whether the tests are any good. Interview data, no defect-rate effect size. https://cis.upenn.edu/~bcpierce/papers/icse24-pbt-in-practice
- 2024-26 LLM work. An agent on Claude Code wrote Hypothesis tests for 100 popular Python packages; manual review found 56% of reports were valid bugs and 32% worth reporting (so 44% were not valid bugs); the top 21 were 86% valid; 5 bugs reported, 3 patches merged. Authors include Hypothesis's maintainer, so not neutral. https://arxiv.org/abs/2510.09907
- LLMs writing properties for 40 Python library methods (three frontier models): a valid and sound property took 2.4 samples on average with the best setup; failure modes are documented. https://arxiv.org/pdf/2307.04346
- On 16 HumanEval problems, Claude-written PBT and example tests each found 68.75% of edge-case bugs, and 81.25% combined (tiny sample). https://arxiv.org/abs/2510.25297v1
- Against: no study I found measures PBT against real defects in trading or numerical-finance code; the Etna comparison platform reports no effect sizes in its abstract. https://arxiv.org/abs/2603.27002
- Fit: CRASH and DATA edge values (NaN, zero, negatives, gaps, identical inputs), CONTRACT bounds, and TEST-GAP, because a property removes the hand-computed expected number. Hypothesis is already installed.

## 3. Static typing and static analysis
- 400 real JavaScript bugs: Flow and TypeScript each detected 15% (95% interval 11.5%-18.5%), an estimate the authors call conservative because the bugs had already passed review and testing. https://blog.acolyer.org/2017/09/19/to-type-or-not-to-type-quantifying-detectable-bugs-in-javascript
- Python: 210 GitHub projects, 15% of defects could have been prevented by mypy (also a lower bound). https://swag.uwaterloo.ca/publications/an-empirical-study-of-type-related-defects-in-python-projects.html
- Python, 40 type-related bugs in 10 projects: mypy, pyright and pytype found 14 (35%) without added annotations and 29 (72%) after annotating. https://conf.researchr.org/details/icpc-2023/icpc-2023-research/8/How-Well-Static-Type-Checkers-Work-with-Gradual-Typing-A-Case-Study-on-Python (counts are from a search summary)
- A 2024 study reports 4.95% of real bugs detectable without annotations, about 15% (pytype) and 18% (mypy) with them. https://arxiv.org/pdf/2411.15368
- Against: three Java bug checkers found about 4.5% of 594 real bugs. https://github.com/sola-da/StaticBugCheckers (the 4.5% as quoted in https://arxiv.org/pdf/1905.13334; I did not open the ASE 2018 paper)
- Caveat for this repo: most records here are dicts and DataFrames; the types only help where they are declared (TypedDict, dataclass, annotated returns). I found no study of typed versus untyped pandas code.
- Fit: CONTRACT (missing field, wrong shape), CRASH (None, KeyError), PLATFORM (tv-core E24 was caught by running mypy for both OSes). It would not have caught the always-truthy dict in tv-forge E1: dict has `__len__`, so the truthy-bool check does not fire (my reading, not tested).

## 4. Symbolic and concolic tools for Python
- CrossHair's own docs: absence of a counterexample proves nothing; C-implemented code gets concretised; only deterministic code is analysable; it runs your code with imperfect sandboxing. https://crosshair.readthedocs.io/en/latest/limitations.html
- The Hypothesis backend is at version 0.0.x; its changelog has fixes for spurious errors from imprecise symbolic floats and solver time-outs. https://github.com/pschanely/hypothesis-crosshair
- Search-based generation (Pynguin) beats random generation for Python coverage, and missing type information is its main limit; I found no real-fault detection numbers. https://arxiv.org/abs/2111.05003v2
- I found no peer-reviewed defect-catch rate for CrossHair or any Python concolic tool. Evidence is: none. NumPy and pandas are C extensions, which is where most of this repo's numeric code lives (CrossHair issue discussion, inferred): https://github.com/pschanely/CrossHair/issues/2
- Fit: small pure integer and string functions only (gate arithmetic, id parsing). Low priority.

## 5. Defect prediction and code metrics
- Process metrics beat code metrics: 85 releases of 12 projects; code metrics change little between releases. https://neverworkintheory.org/2013/07/07/how-and-why-process-metrics-are-better.html
- Relative code churn separated fault-prone binaries in Windows Server 2003 SP1 with 89% accuracy, absolute churn was poor; one commercial system. https://www.st.cs.uni-saarland.de/edu/recommendation-systems/papers/ICSE05Churn.pdf
- Folklore: after controlling for class size, studied object-oriented metrics no longer related to fault-proneness (El Emam, 2001). https://neverworkintheory.org/2011/07/07/the-confounding-effect-of-class-size-on-the-validity-of-object-oriented-metrics.html
- Cyclomatic complexity is not redundant with lines of code in 17.6M Java methods, but the linear link is only moderate. Not evidence that it predicts bugs. https://homepages.cwi.nl/~jurgenv/papers/JSEP-2015.pdf
- None of 121 metrics (including complexity) captured human understandability, 324 evaluations (conference version). https://www.cs.wm.edu/~denys/pubs/ASE'17-Readability.pdf
- Review of 208 studies: simple models (Naive Bayes, logistic regression) did as well as complex ones; how the model is built matters most. https://uhra.herts.ac.uk/handle/2299/9615
- Against use: Google deployed a predictor and saw no change in developer behaviour; flags need to be actionable. https://research.google/pubs/pub41145/
- Fit: not a bug catcher, a budget allocator. Use churn plus past errata to choose where mutation and property effort goes. Do not adopt complexity thresholds.

## 6. Contracts and assertions
- 21 projects (Eiffel, C#, Java), over 260M lines: more than 33% of program elements carry contracts in most projects and the share is stable; the abstract says nothing on defects. https://arxiv.org/abs/1211.4775
- Methods with asserts had significantly fewer defects in C and C++ (effect small). https://www.cs.ucdavis.edu/~filkov/papers/assert-main.pdf (summary from search)
- Java replication, 185 projects: small but significant. https://www.slideshare.net/pavneetkochhar/revisiting-assert-use-in-github-projects Two industrial Java systems: limited support. https://researchprofiles.herts.ac.uk/en/publications/assert-use-and-defectiveness-in-industrial-code/
- No study I found measures icontract, deal or pandera defect-catch rates; their claims are vendor or maintainer claims. Evidence: weak.
- Fit: CONTRACT and TRUST at module boundaries as plain `raise` checks (already the house style), checked by properties.

## 7. Metamorphic and leakage checks (for LOOKAHEAD, TIME, DATA)
- A survey of metamorphic testing covers applications and empirical practice; I found no defect-catch rate. https://hdl.handle.net/11441%2F38271 Evidence: weak on effect size, strong on being the standard answer when no oracle exists.
- Static leakage detection flagged leakage in about 30% of over 100,000 notebooks (ML train/test leakage, not time lookahead; analogy only; figure from a search summary). https://arxiv.org/pdf/2209.03345
- Fit: "result at bar t is unchanged when bars after t are deleted or scrambled" and "result is unchanged by inserting a gap" can be checked with Hypothesis-generated series and need no hand-computed expectation.

## 8. Concurrency
- 105 real bugs in MySQL, Apache, Mozilla and OpenOffice: 74 non-deadlock, most atomicity or order violations; about 92% triggered by ordering at most 4 memory accesses. https://www.cs.columbia.edu/~junfeng/08fa-e6998/sched/readings/concurrency-bugs.pdf (figures from a search summary; C and C++, not Python)
- Fit: tv-forge E42 and E43 are exactly check-then-act atomicity bugs, which small two-thread tests target.

## 9. AI-written code
- Tests were too weak: adding about 80x more tests cut pass@k by up to 19.3-28.9% across 26 models in the final version (earlier versions 13.6-15.3%). https://arxiv.org/abs/2305.01210v3
- SWE-bench: 7.8% of patches counted correct failed the developers' full test suite; differential testing found more; 82.7% of suspicious patches were not caught by running all developer tests (secondary summary). https://arxiv.org/html/2503.15223v2
- Bug taxonomy from 333 bugs in code from three older models on 230 Python functions: 10 categories; misinterpretation of the task is most common (about 21%, secondary figure). https://arxiv.org/abs/2403.08937
- AI-written tests copy the code's behaviour: on 287 buggy student programs, 59.6% (CodiumAI) and 68.1% (CoverUp) of produced suites passed on the buggy code and failed on the correct one; Copilot 4.2%. Small, student code. https://arxiv.org/html/2412.14137v1 See also https://arxiv.org/html/2410.21136v1
- Observational, quality drift: after adopting Cursor, static-analysis warnings rose about 30% and complexity about 40% against matched controls (SonarQube, open-source projects). https://arxiv.org/abs/2511.04427v2
- Vendor only: 470 pull requests, 10.83 issues per AI PR versus 6.45 human; the vendor sells AI review and could not confirm authorship labels. https://coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report
- Implication: checks must not share the author's blind spots. Mutation testing, properties and metamorphic relations are independent of the writer's beliefs; AI-written example tests are not. The project's red-first rule already counters this.

## Map: technique to errata class (plausible, not measured here)
- TEST-GAP 62: mutation (vacuous tests), properties and metamorphic relations (wrong expectations). TRUST 51: mutation, negative tests, typed boundaries. CONTRACT 45: types (TypedDict), properties, contract tests against the real provider. DATA 30 and CRASH 17: properties on edge values. PLATFORM 23: two-OS CI and mypy per platform (already done). DOC 21: no technique here. CONCURRENCY 13: two-thread tests. TIME 9, LOOKAHEAD 6: metamorphic truncation tests. SCOPE 7, MISSING 6: none found.

## (a) Five highest-value actions, ranked (costs are estimates)
1. Run the existing mutation harness only on changed lines of tv-core and tv-forge trust code, and record survivors. RAM: one pytest child, about 0.5 GB. Time: mutants on the diff times one project's test time; minutes per change.
2. Add Hypothesis properties and metamorphic relations (truncate-the-future, insert-a-gap, NaN/zero/negative, round-trip) for functions that already had CRASH, DATA, TIME or LOOKAHEAD errata. RAM under 0.3 GB. Time: about 1 s per property at 100 examples; an hour to write each.
3. Tighten typing at record boundaries: TypedDict or dataclass for chain entries and results, mypy error codes truthy-bool, possibly-undefined, redundant-expr, and a ruff bugbear set. RAM: one mypy run, under 1 GB, one project at a time. Time: a few minutes per project; one-off triage of new errors.
4. Two-thread barrier tests for every read-then-append path under `append_if`, plus a grep for append after read outside a lock. RAM under 0.2 GB. Time: seconds per test, 1-2 hours to write for the known sites.
5. Build a churn-plus-errata hotspot map from git log and the errata files to decide where actions 1 and 2 are spent. RAM near zero. Time: about 30 minutes once, seconds to refresh.
Not recommended now: CrossHair (no evidence, numeric libraries), cyclomatic-complexity gates (folklore), coverage targets (weak predictor).

## (b) One small experiment per action, and the result that kills it
1. Take 20 fixed TRUST, CONTRACT or CRASH errata with fix commits. In a scratch worktree, check whether the harness generates a mutant of the fixed line that reproduces the old bug and whether the test suite at the old commit lets it survive. Not worth doing if fewer than 7 of 20 (35%, about half of the 73% in the Java study) are reproduced, or if triage costs more than 10 irrelevant survivors per relevant one.
2. For 10 functions with CRASH or DATA errata, check out the pre-fix commit in a scratch worktree, have a session write one property each (15-minute cap, 100 examples). Not worth doing if fewer than 3 of 10 properties fail on the pre-fix code and pass on the fix, or if over half of failing properties are invalid (the agentic study had 44% invalid).
3. Run mypy with the extra codes on the pre-fix file for 20 CONTRACT or CRASH fix commits and count flags on the buggy line itself. Not worth doing if fewer than 3 of 20 (15%, the Python figure above) are flagged, or if the run adds more than 200 unrelated errors.
4. Re-run tv-forge E42 and E43 at their pre-fix commits with a two-thread barrier test, 200 iterations, `sys.setswitchinterval(1e-6)`, 5 repeats. Not worth doing if it fails to reproduce either known bug in any of the 5 repeats.
5. Rank files by relative churn over 90 days and count errata that name each file. Not worth doing if the top 10% of files by churn hold under 25% of errata-linked files, or if the rank correlation falls below 0.2 after adjusting for file size (El Emam's size confound).
