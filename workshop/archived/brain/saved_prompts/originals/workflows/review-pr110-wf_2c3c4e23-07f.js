export const meta = {
  name: 'review-pr110',
  description: 'Adversarial correctness review of PR #110 (wild/, rigor, plan tools, skills) with 3-skeptic verification',
  phases: [
    { title: 'Find', detail: 'four finders, each a different lens over the branch diff' },
    { title: 'Verify', detail: 'three skeptics per finding try to refute it' },
  ],
}

const REPO = '/home/user/Autotrade'
const COMMON = `You are reviewing branch claude/serene-brown-msrm19 of the Autotrade repo at ${REPO} (git diff origin/main...HEAD shows it). Python is available: run code to CONFIRM anything you suspect (python3, numpy, numba and pytest are installed; tests: cd ${REPO} && python3 -m pytest -q -p no:cacheprovider wild/tests). Do NOT edit or commit any file; write scratch scripts only under /tmp/claude-0/-home-user/46ca379e-8e1f-5bf7-9048-12dd33b7656b/scratchpad/review/. Report only REAL defects: a concrete input or situation that gives a wrong number, a crash, a leak of future information, a wrong statistical result, or a claim in a doc that the code contradicts. Each finding must name file and line, the failure scenario, and the evidence you ran. Prefer a few verified findings over many guesses; return an empty list if you find nothing real.`

const FINDERS = [
  { key: 'engine', prompt: `${COMMON}\n\nLENS: the backtest engine's arithmetic and causality. Files: wild/kernels.py (rolling_mean/_pine_sum_step, rolling_std, ewm, rolling_extreme, shift, simulate/_simulate, drawdown, col_stats, gather_arith, gather_logic), wild/expr.py (Grid.sub/remap, Context.value/full/aligned, _windowed, _binary, named, every indicator definition), wild/backtest.py (returns, metrics, run, Weights timing, cost handling, deflated_sharpe). Look for: off-by-one in timing (a position or fill using a bar it could not know), wrong grid column mapping, NaN mishandling, numerical errors, cost charged wrongly, stops/targets mis-filled, parallel race conditions in numba prange loops.` },
  { key: 'stats', prompt: `${COMMON}\n\nLENS: the statistics. Files: wild/rigor.py (probe, pbo, reality_check, dsr, break_even_trials, forward_plan, sprt, certify_timing_null), wild/power.py, wild/fire.py (timing_null FFT, iaaft, surrogate_null, ruin bootstrap, gate thresholds), wild/observatory.py (pooled_returns, pooled_matrix, judge: DSR inputs, effective trials, p-values, MDE), wild/evo.py (_fold_sharpes, fitness, MultiArena median, _champion_dsr), wild/universe.py (shuffled_universe, null_universe). Look for formulas that are wrong versus the cited method (Bailey-Lopez de Prado DSR, CSCV PBO, White's Reality Check, Wald SPRT, Wilson interval, participation ratio, IAAFT), wrong annualisation, wrong sample sizes, biased estimators, a null that does not destroy what it claims, p-values computed one-sided when they should not be, or the opposite.` },
  { key: 'integration', prompt: `${COMMON}\n\nLENS: integration and the root repo. Files: wild/integrate.py (to_door position shift, J1/J2 alignment logic, j3, j4 chain use, j5, invariants I1-I3), wild/score.py (forward-only filtering, SPRT inputs, the 52-week test, record append-only), wild/discover.py (single, reference_trades, verify, novelty, landscape), wild/data.py (CSV/MetaTrader/Kraken parsing, the dropped forming bar, timestamps), plans/plans_in_use.py (the mined() change must be behaviour-identical), tools/twins.py (text twins, globals following, behaviour verdicts, gauge), wild/parse.py (could any input escape the AST whitelist and execute code?). Look for wrong results, crashes on realistic input, security holes in the parser, and any change to a root file that alters behaviour it claimed not to alter.` },
  { key: 'claims', prompt: `${COMMON}\n\nLENS: do the written claims match the code and the records? Read ideas/SESSION_IMPROVEMENTS_LEDGER_2026-11-07.md, wild/README.md, brain/ideas/2026-11-07_power-not-rules.md, brain/handoffs/2026-11-07_0805_c853c4f4_wild-power-observatory.md, plans/PLANactive.md sections 50 and 51 (grep '^## 50\\.' and '^## 51\\.'), the three new skill-library SKILL.md files (effective-trials, correlated-null, power-before-verdict) and their scripts, and the records in wild/runs/2026-11-07/. For each number or factual claim you can check cheaply (re-run the command it cites, read the record, run a selftest), check it. Report claims that are false or that the cited record does not support. Ignore wording and style.` },
]

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          file: { type: 'string' }, line: { type: 'integer' }, title: { type: 'string' },
          scenario: { type: 'string' }, evidence: { type: 'string' }, severity: { type: 'string', enum: ['high', 'medium', 'low'] },
          suggested_fix: { type: 'string' },
        },
        required: ['file', 'line', 'title', 'scenario', 'evidence', 'severity', 'suggested_fix'],
      },
    },
  },
  required: ['findings'],
}
const VERDICT = {
  type: 'object',
  properties: { refuted: { type: 'boolean' }, reason: { type: 'string' }, ran: { type: 'string' } },
  required: ['refuted', 'reason', 'ran'],
}

const LENSES = ['does it reproduce when you run it', 'is it actually wrong versus the intended semantics documented in the file', 'does it matter: would a realistic use give a wrong result or crash']

const results = await pipeline(
  FINDERS,
  f => agent(f.prompt, { label: `find:${f.key}`, phase: 'Find', schema: FINDINGS }),
  (r, f) => parallel((r && r.findings ? r.findings : []).map(fd => () =>
    parallel(LENSES.map((lens, i) => () => agent(
      `${COMMON}\n\nA reviewer claims this defect in ${fd.file}:${fd.line}:\nTITLE: ${fd.title}\nSCENARIO: ${fd.scenario}\nEVIDENCE: ${fd.evidence}\n\nYour job is to REFUTE it through this lens: ${lens}. Read the code and run what you need. Set refuted=true if the claim is wrong, does not reproduce, or describes intended documented behaviour; default to refuted=true if you are uncertain. Say what you ran.`,
      { label: `verify:${f.key}:${fd.title.slice(0, 30)}:${i}`, phase: 'Verify', schema: VERDICT })))
      .then(vs => ({ ...fd, lens: f.key, votes: vs.filter(Boolean), survives: vs.filter(Boolean).filter(v => !v.refuted).length >= 2 }))
  ))
)
const all = results.filter(Boolean).flat().filter(Boolean)
log(`${all.length} findings, ${all.filter(x => x.survives).length} survived adversarial verification`)
return { confirmed: all.filter(x => x.survives), refuted: all.filter(x => !x.survives).map(x => ({ file: x.file, line: x.line, title: x.title, why: x.votes.map(v => v.reason).join(' | ') })) }
