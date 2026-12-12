---
name: Adversarial PR review
purpose: audit
when: When a branch or PR is ready and you want its real defects found by lens-specific finders, then each finding attacked by three skeptics before you trust it.
source: saved_prompts/originals/workflows/review-pr110-wf_2c3c4e23-07f.js#COMMON, FINDERS (engine, stats, integration, claims), LENSES, the verify prompt in pipeline()
blanks: BRANCH, REPO_NAME, REPO_PATH, BASE_BRANCH, INSTALLED_TOOLS, TEST_COMMAND, SCRATCH_DIR, ENGINE_FILES, PARALLEL_LOOP_KIND, STATS_FILES, CITED_METHODS, INTEGRATION_FILES, CLAIM_DOCS, NEW_SKILL_COUNT, NEW_SKILLS, RUN_RECORDS_DIR, FINDING_FILE, FINDING_LINE, FINDING_TITLE, FINDING_SCENARIO, FINDING_EVIDENCE, VERIFY_LENS, PR_NUMBER, PR_SCOPE
---
# Adversarial PR review

Four finder agents each review a branch's diff through one lens and report only defects they can show, then three skeptic agents per finding try to refute it, and only findings that at least two skeptics fail to refute survive. Fill each {{BLANK}} before sending; the workflow fills the FINDING_* blanks and VERIFY_LENS for each finding.

~~~~text
=== COMMON (opens every prompt below) ===
You are reviewing branch {{BRANCH}} of the {{REPO_NAME}} repo at {{REPO_PATH}} (git diff {{BASE_BRANCH}}...HEAD shows it). Python is available: run code to CONFIRM anything you suspect ({{INSTALLED_TOOLS}} are installed; tests: {{TEST_COMMAND}}). Do NOT edit or commit any file; write scratch scripts only under {{SCRATCH_DIR}}. Report only REAL defects: a concrete input or situation that gives a wrong number, a crash, a leak of future information, a wrong statistical result, or a claim in a doc that the code contradicts. Each finding must name file and line, the failure scenario, and the evidence you ran. Prefer a few verified findings over many guesses; return an empty list if you find nothing real.

=== FINDER 1: engine ===
[COMMON]

LENS: the backtest engine's arithmetic and causality. Files: {{ENGINE_FILES}}. Look for: off-by-one in timing (a position or fill using a bar it could not know), wrong grid column mapping, NaN mishandling, numerical errors, cost charged wrongly, stops/targets mis-filled, parallel race conditions in {{PARALLEL_LOOP_KIND}}.

=== FINDER 2: stats ===
[COMMON]

LENS: the statistics. Files: {{STATS_FILES}}. Look for formulas that are wrong versus the cited method ({{CITED_METHODS}}), wrong annualisation, wrong sample sizes, biased estimators, a null that does not destroy what it claims, p-values computed one-sided when they should not be, or the opposite.

=== FINDER 3: integration ===
[COMMON]

LENS: integration and the root repo. Files: {{INTEGRATION_FILES}}. Look for wrong results, crashes on realistic input, security holes in the parser, and any change to a root file that alters behaviour it claimed not to alter.

=== FINDER 4: claims ===
[COMMON]

LENS: do the written claims match the code and the records? Read {{CLAIM_DOCS}}, the {{NEW_SKILL_COUNT}} new skill-library SKILL.md files ({{NEW_SKILLS}}) and their scripts, and the records in {{RUN_RECORDS_DIR}}. For each number or factual claim you can check cheaply (re-run the command it cites, read the record, run a selftest), check it. Report claims that are false or that the cited record does not support. Ignore wording and style.

=== VERIFY (sent three times per finding, once per VERIFY LENS) ===
[COMMON]

A reviewer claims this defect in {{FINDING_FILE}}:{{FINDING_LINE}}:
TITLE: {{FINDING_TITLE}}
SCENARIO: {{FINDING_SCENARIO}}
EVIDENCE: {{FINDING_EVIDENCE}}

Your job is to REFUTE it through this lens: {{VERIFY_LENS}}. Read the code and run what you need. Set refuted=true if the claim is wrong, does not reproduce, or describes intended documented behaviour; default to refuted=true if you are uncertain. Say what you ran.

=== VERIFY LENSES ===
does it reproduce when you run it
is it actually wrong versus the intended semantics documented in the file
does it matter: would a realistic use give a wrong result or crash

HOW IT RAN: as workflow review-pr{{PR_NUMBER}} ("Adversarial correctness review of PR #{{PR_NUMBER}} ({{PR_SCOPE}}) with 3-skeptic verification"): each finder prompt went to its own agent (phase Find) returning findings as file, line, title, scenario, evidence, severity (high/medium/low), suggested_fix; each finding then went to three agents, one per VERIFY LENS (phase Verify), each returning refuted, reason, ran; a finding survived when at least two of the three did not refute it, and the run returned the confirmed findings plus the refuted ones with the skeptics' reasons.
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| BRANCH | the branch under review | claude/serene-brown-msrm19 |
| REPO_NAME | the repo's name | Autotrade |
| REPO_PATH | the repo's local path | /home/user/Autotrade |
| BASE_BRANCH | the branch the diff is taken against | origin/main |
| INSTALLED_TOOLS | the tools the reviewers can run | python3, numpy, numba and pytest |
| TEST_COMMAND | the command that runs the relevant tests | cd /home/user/Autotrade && python3 -m pytest -q -p no:cacheprovider wild/tests |
| SCRATCH_DIR | the only folder reviewers may write scratch scripts to | the session scratchpad's review/ folder |
| ENGINE_FILES | the engine files and functions for finder 1 | wild/kernels.py (rolling_mean, rolling_std, ewm, shift, simulate, drawdown, gather_*...), wild/expr.py (Grid, Context, indicator definitions), wild/backtest.py (returns, metrics, run, Weights timing, costs, deflated_sharpe) |
| PARALLEL_LOOP_KIND | the parallel loops to check for races | numba prange loops |
| STATS_FILES | the statistics files and functions for finder 2 | wild/rigor.py (probe, pbo, reality_check, dsr, sprt...), wild/power.py, wild/fire.py, wild/observatory.py, wild/evo.py, wild/universe.py |
| CITED_METHODS | the published methods the code claims to follow | Bailey-Lopez de Prado DSR, CSCV PBO, White's Reality Check, Wald SPRT, Wilson interval, participation ratio, IAAFT |
| INTEGRATION_FILES | the integration and root-repo files for finder 3 | wild/integrate.py, wild/score.py, wild/discover.py, wild/data.py, plans/plans_in_use.py (mined() must be behaviour-identical), tools/twins.py, wild/parse.py (could any input escape the AST whitelist?) |
| CLAIM_DOCS | the docs, plan sections and handoffs whose claims finder 4 checks | ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md, wild/README.md, brain/ideas/2026-11-07_power-not-rules.md, the 2026-11-07 wild-power-observatory handoff, plans/PLANactive.md sections 50 and 51 |
| NEW_SKILL_COUNT | how many new skills the branch adds | three |
| NEW_SKILLS | the new skills' names | effective-trials, correlated-null, power-before-verdict |
| RUN_RECORDS_DIR | the folder of run records the claims cite | wild/runs/2026-11-07/ |
| FINDING_FILE | the claimed defect's file (filled by the workflow) | from each finder's output |
| FINDING_LINE | the claimed defect's line (filled by the workflow) | from each finder's output |
| FINDING_TITLE | the claimed defect's title (filled by the workflow) | from each finder's output |
| FINDING_SCENARIO | the claimed failure scenario (filled by the workflow) | from each finder's output |
| FINDING_EVIDENCE | what the finder ran (filled by the workflow) | from each finder's output |
| VERIFY_LENS | one line from VERIFY LENSES (filled by the workflow) | each of the three lines in turn |
| PR_NUMBER | the PR under review | 110 |
| PR_SCOPE | a few words on what the PR touches | wild/, rigor, plan tools, skills |
