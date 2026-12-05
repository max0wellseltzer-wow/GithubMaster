export const meta = {
  name: 'githubmaster',
  description: 'The workflow that designs workflows: a ramble in, a linted, dry-run, stranger-tested workflow script out',
  whenToUse: 'You want a new multi-agent workflow built from scratch, or a saved one redesigned. Pass {ramble, name?, refs?, improve?, angles?, notes?, go?, dir?}. Stops at a plan unless go is true; re-run with go:true and resumeFromRunId to build it.',
  phases: [
    { title: 'Distill', detail: 'the four questions and the one thing, from the ramble' },
    { title: 'Scout', detail: 'saved workflows, recipes and tools: what exists, what to copy' },
    { title: 'Design', detail: 'three designers: lean, rigorous, inventive' },
    { title: 'Judge', detail: 'blind scores, graft, pre-mortem, 11 viewpoints; the plan stops here unless go' },
    { title: 'Write', detail: 'the script, then flowGHM check until FLOW OK' },
    { title: 'Stranger', detail: 'a newcomer and a breaker, no shared notes' },
    { title: 'Refine', detail: 'fix what both confirm, check again' },
  ],
}

// githubmaster: the "ramble -> four questions -> references -> several designs judged -> plan gate -> MVP ->
// executed check -> stranger pass -> refine" process, turned on workflows themselves.
// The rules it designs by: workshop/build/recipes/design-a-workflow.md. The check it obeys: workshop/build/flowGHM.py.
//
// args: { ramble: string, name?: string, refs?: string[], improve?: string, angles?: string[], notes?: string, go?: boolean, dir?: string }
//   ramble  the idea for the new workflow, as loose as it came out (voice dictation is fine)
//   name    the new workflow's name (kebab-case); the judge proposes one when it is left out
//   refs    the mood board: paths of workflows, recipes or files whose shape or feel you like; Scout reads them first
//   improve a saved workflow to redesign (path or name); the new one gets a new name, the old file is never touched
//   angles  which designer lenses to use, 1-4 of: lean, rigorous, inventive, operator, adversary, scientist, artist
//           (default lean, rigorous, inventive). Different lenses, never identical prompts: votes from clones share errors
//   notes   your comments on the plan after a plan-mode run; only the Judge reads them, so a resume reuses the rest
//   go      false (default) = plan mode: stop after Judge and return the plan. true = write, check, test, refine
//   dir     where the script goes (default .claude/workflows)
//   stop    'distill' | 'scout': end early and return what is known (1 or 2 agents, ~0.08-0.2M tokens); default: the plan.
//           A smaller run resumes bigger with resumeFromRunId
//   heat, source, lessons  from the forge, made by `python -B workshop/build/flowGHM.py args "<ramble>|well:<n>"`:
//           heat = the ramble's hot, pain and tentative clauses; source = where Max said a drawn wish (well:<n>);
//           lessons = what strangers sent back in two or more past runs. All optional; plain {ramble} still works.
// Save the result as JSON, then `flowGHM.py record <result.json>`: the forge keeps a card and a ledger row for it.
// Every script it writes comes with <name>.fixture.json, so `flowGHM.py check <name>` dry-runs all its phases for 0 tokens.
// Agents: 3 + angles to the plan (6 by default; 1 with stop distill, 2 with stop scout, 3 with one angle, which
// skips the Judge); 4 more with go (Write, 2 Stranger, Refine only when there are findings). At most 11. A smaller
// run resumes bigger with resumeFromRunId. With a budget given ("+1M"), it stops at the plan when under ~450k remain.
// The lenses behind it (33 strategies, 11 viewpoints, 7 philosophies, with sources):
// workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/README.md
// It never commits, pushes or installs: the main session reads the diff and does that.

const A = typeof args === 'string' ? { ramble: args } : (args || {})
if (!A.ramble) throw new Error('githubmaster needs args.ramble: the workflow you want, in your own words')
const DIR = (A.dir || '.claude/workflows').replace(/\/+$/, '')
const REFS = Array.isArray(A.refs) ? A.refs.map(String) : (A.refs ? [String(A.refs)] : [])
const IMPROVE = A.improve ? String(A.improve) : ''
// Bad sizes are refused here, before any agent is paid for.
if (A.stop && !['distill', 'scout'].includes(A.stop)) throw new Error('stop must be distill or scout (or left out for the plan)')
const DECK_KEYS = ['lean', 'rigorous', 'inventive', 'operator', 'adversary', 'scientist', 'artist']
const badAngles = (A.angles || []).filter(k => !DECK_KEYS.includes(k))
if (badAngles.length) throw new Error(`no designer angle ${badAngles.join(', ')}: use ${DECK_KEYS.join(', ')}`)

const RULES = `House rules (GithubMaster): locate with
\`python loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"\` then \`open <id>\`; read line ranges only.
Claim only what a line you read or a command you ran shows; otherwise write NOT IN CONTEXT.
Do not jump to conclusions: an unknown is a question, not an assumption. Every token is claude-usage: read what
the job needs, no more. Never commit, push, install or send anything.`

const API = `The Workflow tool runs a plain-JavaScript script (no TypeScript, no imports) with these hooks:
agent(prompt, {label, phase, schema, effort, model, isolation:'worktree', agentType}) -> string, or the schema's
object; null if the agent was skipped or died. pipeline(items, stage1, stage2, ...) runs each item through every
stage with no barrier; a stage gets (prev, item, index); a throw drops that item to null. parallel(thunks) is a
BARRIER, never rejects, a failed thunk gives null. phase(title), log(msg), args (verbatim), budget {total|null,
spent(), remaining()} (remaining() is Infinity with no total), workflow(nameOrRef, args) (one level deep).
The script must BEGIN with \`export const meta = {name, description, whenToUse?, phases:[{title, detail?}]}\`, a pure
literal; phase titles match exactly. Date.now(), Math.random() and argless new Date() throw. Schemas: root
{type:'object', properties, required}, required within properties. Concurrency ~10, at most 1000 agents a run.
Resume: the cache is positional; the first changed agent() call and all after it run live.`

const QUESTIONS = {
  type: 'object',
  properties: {
    outcome: { type: 'string', description: 'the final outcome the workflow produces' },
    output: { type: 'string', description: 'what its return value and any files look like' },
    done: { type: 'string', description: 'what counts as done, as a check someone can run' },
    good_enough: { type: 'string', description: 'the bar below perfect that ships' },
    one_thing: { type: 'string', description: 'if the workflow could do only one thing really well, that thing' },
    intent: { type: 'string', description: "commander's intent: the purpose and why, so an agent can adapt when the plan breaks" },
    falsifier: { type: 'string', description: 'what result would show the workflow failed its job (Popper): the check that could come out wrong' },
    inputs: { type: 'string', description: 'what the user hands it (args) and what it must find itself' },
    who: { type: 'string', description: 'who runs it and who reads its result; their pain and dream outcome' },
    scale: { type: 'string', description: 'how many items, how wide, how deep; "+500k"-style budget if given' },
    outward: { type: 'array', items: { type: 'string' }, description: 'outward or irreversible steps it would need (push, deploy, send); empty if none' },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['outcome', 'output', 'done', 'good_enough', 'one_thing', 'intent', 'falsifier', 'inputs', 'who', 'scale', 'outward', 'open_questions'],
}

const SCOUT = {
  type: 'object',
  properties: {
    already_exists: { type: 'boolean', description: 'a saved workflow already does this one thing' },
    evidence: { type: 'array', items: { type: 'string' }, description: 'file:line or command lines' },
    extend_instead: { type: 'string', description: 'the saved workflow to extend or compose with workflow(), or empty' },
    references: { type: 'array', items: { type: 'string' }, description: 'the 1-3 saved workflows or recipes whose shape is closest' },
    tools: { type: 'array', items: { type: 'string' }, description: 'commands, checks and agent types here the agents should use (with paths)' },
    executed_check: { type: 'string', description: 'a command that can PROVE the workflow\'s output right, if one exists' },
    mood_board: { type: 'array', items: { type: 'string' }, description: 'from each ref (and the workflow to improve): the one thing to keep and the one to avoid, with file:line' },
    answered: { type: 'array', description: 'the brief\'s open questions the repo itself answers', items: { type: 'object', properties: { question: { type: 'string' }, answer: { type: 'string' }, evidence: { type: 'string', description: 'file:line or a command line' } }, required: ['question', 'answer', 'evidence'] } },
  },
  required: ['already_exists', 'evidence', 'extend_instead', 'references', 'tools', 'executed_check', 'mood_board', 'answered'],
}

const STAGE = {
  type: 'object',
  properties: {
    title: { type: 'string' },
    shape: { type: 'string', enum: ['single', 'pipeline', 'parallel-barrier', 'loop', 'gate', 'plain-code'] },
    agents: { type: 'string', description: 'how many agents, as a number or a formula (e.g. "3 x findings, cap 30")' },
    job: { type: 'string', description: 'what each agent here does, in one sentence' },
    returns: { type: 'string', description: 'the schema fields it returns, or "free text for a human"' },
    effort: { type: 'string', enum: ['low', 'medium', 'high'] },
    why: { type: 'string', description: 'why this shape; for a barrier, which cross-item need justifies it' },
    blocked: { type: 'string', description: 'the andon cord: what an agent here returns when it cannot do the job, and what the script does with it' },
  },
  required: ['title', 'shape', 'agents', 'job', 'returns', 'effort', 'why', 'blocked'],
}

const DESIGN = {
  type: 'object',
  properties: {
    name: { type: 'string', description: 'kebab-case; a word-blend name is welcome' },
    description: { type: 'string', description: 'one line for meta.description' },
    when_to_use: { type: 'string', description: 'for meta.whenToUse, with the args shape' },
    args: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, default: { type: 'string' }, meaning: { type: 'string' } }, required: ['name', 'default', 'meaning'] } },
    stages: { type: 'array', items: STAGE },
    patterns: { type: 'array', items: { type: 'string' }, description: 'catalog patterns used, from the recipe' },
    gates: { type: 'array', items: { type: 'string' }, description: 'where it stops for a human, and why' },
    bounds: { type: 'array', items: { type: 'string' }, description: 'every loop and fan-out cap, and what log() says when a cap drops work' },
    verification: { type: 'string', description: 'how the output is proven: an executed check first, a judge only for taste' },
    max_agents: { type: 'number' },
    cost: { type: 'string', description: 'rough claude-usage of one run: agents x (start + prompt + reads + output)' },
    risks: { type: 'array', items: { type: 'string' } },
    delight: { type: 'string', description: 'the one idea in it that is surprising or fascinating, or empty' },
    cut: { type: 'string', description: 'via negativa: the stage or agent you considered and removed, and why the design is better without it' },
    canary: { type: 'string', description: 'the smallest real input for the first live run (one item through every stage), as JSON args' },
  },
  required: ['name', 'description', 'when_to_use', 'args', 'stages', 'patterns', 'gates', 'bounds', 'verification', 'max_agents', 'cost', 'risks', 'delight', 'cut', 'canary'],
}

const JUDGED = {
  type: 'object',
  properties: {
    scores: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          angle: { type: 'string' },
          fit: { type: 'number', description: '0-5: does it do the one thing and meet the done-check' },
          cost: { type: 'number', description: '0-5: fewest agents and bytes for the job (5 = cheapest)' },
          robustness: { type: 'number', description: '0-5: nulls, bounds, gates, resume, untrusted input' },
          proof: { type: 'number', description: '0-5: is its output proven by an executed check' },
          delight: { type: 'number', description: '0-5: an idea worth having' },
        },
        required: ['angle', 'fit', 'cost', 'robustness', 'proof', 'delight'],
      },
    },
    winner: { type: 'string' },
    grafts: { type: 'array', items: { type: 'string' }, description: 'ideas taken from the runners-up, each with why' },
    final: DESIGN,
    premortem: { type: 'array', description: 'it is three months on and the workflow failed: why (5 causes), and the guard in final for each', items: { type: 'object', properties: { failure: { type: 'string' }, guard: { type: 'string' } }, required: ['failure', 'guard'] } },
    ops_spec: { type: 'string', description: 'if final fits the opsGHM operators: the spec as JSON text ({name, description, intent, task, steps:[{op, title, job, ...knobs}]}); else empty' },
    viewpoints: { type: 'array', description: 'final read through each of the 11 viewpoints: the sharpest concern and what it changed (or "none")', items: { type: 'object', properties: { viewpoint: { type: 'string' }, concern: { type: 'string' }, change: { type: 'string' } }, required: ['viewpoint', 'concern', 'change'] } },
    notes_applied: { type: 'array', items: { type: 'string' }, description: 'each human note and what it changed' },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['scores', 'winner', 'grafts', 'final', 'ops_spec', 'premortem', 'viewpoints', 'notes_applied', 'open_questions'],
}

const WRITTEN = {
  type: 'object',
  properties: {
    path: { type: 'string' },
    example_args: { type: 'string', description: 'a JSON args value that runs it' },
    rounds: { type: 'number', description: 'how many flowGHM check runs it took' },
    check_lines: { type: 'array', items: { type: 'string' }, description: 'the last flowGHM check output, verbatim' },
    passed: { type: 'boolean', description: 'the last check printed FLOW OK with no chaos: or prompt WARN left' },
  },
  required: ['path', 'example_args', 'rounds', 'check_lines', 'passed'],
}

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          where: { type: 'string' },
          problem: { type: 'string' },
          fix: { type: 'string' },
          severity: { type: 'string', enum: ['blocks', 'should', 'taste'] },
        },
        required: ['where', 'problem', 'fix', 'severity'],
      },
    },
  },
  required: ['findings'],
}

// ---- Distill: the ramble, answered against the four questions and the one thing ----
phase('Distill')
const brief = await agent(`${RULES}

Here is a ramble about a multi-agent workflow someone wants, as loose as it was spoken:
"""${A.ramble}"""

Answer what it is reaching for: the final outcome; what the output looks like; what counts as done (as a check
someone can run); what is good enough. Then the narrowing question: if this workflow could do only ONE thing
really well, what is it? Then its commander's intent (the purpose and why, so an agent can adapt when the plan
breaks) and its falsifier (the result that would show it failed its job). Also: its inputs, who runs it and who reads the result (their pain, their dream outcome),
its scale, and any outward or irreversible step it would need. Do not invent what the ramble does not support:
put it in open_questions. Read nothing unless a word in the ramble names something in this repo.${A.heat && A.heat.length ? `
Where the conviction is (the forge's heat reading): ${JSON.stringify(A.heat)}
Find the one thing in a hot or pain clause. Turn every tentative clause into an open question, not a requirement.` : ''}${A.source && A.source.length ? `
Max said this wish himself, here: ${A.source.map(s => `${s.file}:${s.line}`).join(', ')}. Read those lines and quote him; never reword him.` : ''}`,
  { label: 'distill', phase: 'Distill', schema: QUESTIONS, effort: 'medium' })
if (!brief) throw new Error('distill returned nothing')
log(`one thing: ${brief.one_thing}`)
if (A.stop === 'distill') return { stage: 'distilled', ramble: A.ramble, heat: A.heat, source: A.source, brief }

// ---- Scout: the saved workflows and recipes are the mood board ----
phase('Scout')
const scout = await agent(`${RULES}

A new workflow is wanted. Its one thing: ${brief.one_thing}
Its inputs: ${brief.inputs}. Done when: ${brief.done}

0. The mood board, read first (line ranges): ${JSON.stringify(REFS)}${IMPROVE ? `, and the workflow to redesign: ${IMPROVE}
   (a name means .claude/workflows/<name>.js)` : ''}. For each, the one thing to keep and the one to avoid (mood_board).
1. Is it built already? Run \`python -B workshop/build/flowGHM.py list\` (the saved workflows),
   \`python -B workshop/build/lookGHM.py recipe "<words>"\` (the recipes) and, for anything named,
   \`python -B workshop/build/lookGHM.py what <name>\` (pieces, stacks, presets, workflows). If a saved workflow
   does this, name it to extend or to call with workflow() (ramble-forge already turns a ramble into ONE piece).
2. Name the 1-3 closest references (saved workflows or recipes) whose shape the new one should copy.
3. Name the commands, checks and agent types (.claude/agents/) its agents should use, with paths, and above all
   any command that can PROVE its output right (a test, a selftest, a checker): executed checks beat a judge.
4. The brief left these open; answer each the repo itself answers (what a kind of thing is, where it lives,
   which check exists), with evidence. Leave out the ones only the human can answer:
   ${JSON.stringify(brief.open_questions)}
Evidence as file:line or command lines.`,
  { label: 'scout', phase: 'Scout', schema: SCOUT, effort: 'medium', model: 'sonnet' })
if (!scout) throw new Error('scout returned nothing')
if (scout.already_exists && !scout.extend_instead && !IMPROVE) {
  log('A saved workflow already does this and nothing is named to extend: stopping before any design.')
  return { stopped: 'already_exists', brief, scout }
}
if (A.stop === 'scout') return { stage: 'scouted', ramble: A.ramble, heat: A.heat, source: A.source, brief, scout }

// ---- Design: three designers, three angles, no shared notes ----
phase('Design')
const DECK = {
  lean: 'LEAN (Occam, via negativa, Wardley): the fewest agents and bytes that meet the done-check. Every stage must earn its agents; plain code wherever code can decide; a plan gate before the expensive half.',
  rigorous: 'RIGOROUS (Popper, jidoka): a result that holds. Executed checks, a verifier that sees the task and the artifact but not the author\'s reasoning, a completeness critic, no silent caps; still bounded and gated.',
  inventive: 'INVENTIVE: the most interesting harness that still fits: tournament, self-repair, staged escalation, canary, composition, red team, successive halving. Name the one idea that makes it delightful.',
  operator: 'OPERATOR AT 3AM (andon, CRM): how a run is seen to be stuck vs slow, stopped and resumed; every agent can return BLOCKED with a reason; logs tell the story; a rerun reuses the cache.',
  adversary: 'ADVERSARY (red team, poka-yoke): untrusted text in every input; make the wrong action impossible by shape (schemas, no outward step, read-only agents) rather than forbidden in prose.',
  scientist: 'SCIENTIST (Bayes, property tests, A/B): how the workflow is measured: invariants over golden strings, a canary, a fixed small eval set, one change per iteration, cost per accepted result.',
  artist: 'ARTIST (wabi-sabi, storyboard): the elegant minimal version whose whole plan reads on one screen and whose result is a pleasure to read; good enough ships.',
}
const keys = [...new Set((A.angles && A.angles.length ? A.angles : ['lean', 'rigorous', 'inventive']).map(String))]
if (keys.length > 4) log(`${keys.length} angles asked; the first 4 are used (each is one agent of claude-usage)`)
const picked = keys.slice(0, 4).map(key => ({ key, lens: DECK[key] }))
const LESSONS = A.lessons && A.lessons.length ? `
Lessons: past runs' strangers sent these back more than once. Prevent each one in the design:
${A.lessons.map(l => `- ${l}`).join('\n')}` : ''
const designs = (await parallel(picked.map(angle => () => agent(`${RULES}

You design a Claude Code workflow script. Design only: write no file.
Read workshop/build/recipes/design-a-workflow.md, sections "Everything a workflow needs", "The cost model",
"Pattern catalog" and "Lenses" (line ranges), and the reference(s) named below.

Your angle: ${angle.lens}

${API}

The brief: ${JSON.stringify(brief)}
What exists: ${JSON.stringify(scout)}

Give the whole design: name, meta lines, args with defaults, every stage (shape, agents, job, returns, effort,
why; a barrier only with its cross-item reason), the patterns used, the human gates (every outward step in
brief.outward is gated or left to the main session), every bound, how the output is proven, the most agents one
run can start, a rough cost, the risks, the one delightful idea, the one stage you cut (via negativa), and the
canary args for its first live run. Every stage says what its agents return when blocked (the andon cord).
Prefer a chain of the tested operators in workshop/build/opsGHM.py (run \`python -B workshop/build/opsGHM.py ops\`):
a design that fits them is compiled for 0 tokens instead of written; say in patterns which operators you used.${LESSONS}`,
  { label: `design:${angle.key}`, phase: 'Design', schema: DESIGN, effort: 'high' })
  .then(d => d && { angle: angle.key, ...d })))).filter(Boolean)
if (!designs.length) throw new Error('no designer returned a design')

// Position bias: rotate the order by the ramble's length (deterministic, so a resume sees the same order).
const turn = designs.length ? A.ramble.length % designs.length : 0
const blind = [...designs.slice(turn), ...designs.slice(0, turn)]
// The Judge's letter: "B", "Design B", or free text ("I pick B"); only letters that name a design count.
const byLetter = w => {
  const s = String(w || '').trim()
  const valid = c => c && c.charCodeAt(0) - 65 >= 0 && c.charCodeAt(0) - 65 < blind.length
  const exact = /^([A-Za-z])$/.exec(s)
  const named = /\b[Dd]esign\s+([A-Z])\b/.exec(s)
  const loose = (s.match(/\b[A-Z]\b/g) || []).filter(valid)
  const c = exact ? exact[1].toUpperCase() : named && valid(named[1]) ? named[1] : loose[0]
  return valid(c) ? blind[c.charCodeAt(0) - 65] : null
}

// ---- Judge: score, pick, graft; human notes land here (late), so a resume reuses everything before ----
phase('Judge')
// One designer and no notes: nothing to judge, so the design is the plan and an agent is saved.
const solo = designs.length === 1 && !A.notes
if (solo) log(`one angle (${designs[0].angle}) and no notes: the Judge is skipped`)
const judged = solo
  ? { final: designs[0], winner: designs[0].angle, scores: [], grafts: [], notes_applied: [], open_questions: brief.open_questions }
  : await agent(`${RULES}

Judge these workflow designs for the brief, then write the final design. They are lettered in a rotated order
and their authors' angles are hidden: judge the design, not the label, and do not favour the first or the longest.
Brief: ${JSON.stringify(brief)}
Designs: ${JSON.stringify(blind.map(({ angle, ...d }, i) => ({ design: String.fromCharCode(65 + i), ...d })))}
${A.name ? `The workflow must be named: ${A.name}` : 'Pick the best name offered, or a better word-blend one.'}
${A.notes ? `The human's notes on the last plan (apply every one; say what each changed):\n"""${A.notes}"""` : 'No human notes yet.'}

Score each design (angle = its letter) 0-5 on fit (the one thing, the done-check), cost (5 = cheapest), robustness (nulls, bounds,
gates, resume, untrusted input), proof (an executed check, not a same-tier judge) and delight. Pick the winner;
graft the runners-up's best ideas onto it only where they do not cost more than they give; keep it under 10 agents
unless the brief's scale demands more and says so. Write the final design whole, and the questions only the human
can answer: drop every question the scout already answered (What exists: answered), and do not ask the human
what the repo can tell.
Then two cheap checks on the final design, no extra reading:
- If the final design is a chain of the operators in workshop/build/opsGHM.py (\`python -B workshop/build/opsGHM.py ops\`),
  give it as ops_spec (JSON text), so Write compiles it for 0 tokens; else leave ops_spec empty.
- Pre-mortem (Klein): it is three months on and this workflow failed. Five causes, each with the guard in final.
- Eleven viewpoints, one line each (sharpest concern, what it changed or "none"): the runner, the reader of the
  result, the budget holder, the attacker (untrusted text), the future maintainer, a subagent that sees only its
  prompt, the auditor (can the run be replayed?), the newcomer, the operator at 3am, the skeptic scientist (what
  would falsify it; is the verifier independent?), the artist (what can be removed without loss?).`,
  { label: 'judge', phase: 'Judge', schema: JUDGED, effort: 'high' })
if (!judged || !judged.final) throw new Error('judge returned nothing')
const spec = judged.final
const winner = solo ? designs[0] : byLetter(judged.winner)
const winnerAngle = winner ? winner.angle : `${judged.winner} (letter not recognised)`
const scores = (judged.scores || []).map(x => ({ ...x, angle: (byLetter(x.angle) || {}).angle || x.angle }))
const canary = typeof spec.canary === 'string' ? spec.canary : JSON.stringify(spec.canary || '')
const name = (A.name || spec.name || 'new-workflow').toLowerCase().replace(/[^a-z0-9-]+/g, '-').replace(/^-|-$/g, '')
const path = `${DIR}/${name}.js`
log(`winner: ${winnerAngle}; ${spec.stages.length} stages, at most ${spec.max_agents} agents -> ${path}`)

if (!A.go) {
  log('Plan mode: read the plan; put comments in args.notes and re-run, or re-run with go:true (and resumeFromRunId).')
  return {
    stage: 'plan_for_review', path, ramble: A.ramble, heat: A.heat, source: A.source, brief, scout,
    scores, winner: winnerAngle, grafts: judged.grafts, plan: spec,
    premortem: judged.premortem, viewpoints: judged.viewpoints, canary,
    notes_applied: judged.notes_applied, answered_by_repo: scout.answered, open_questions: judged.open_questions,
  }
}

// The measured build half cost ~442k tokens (recipe "The cost model"): with a budget, do not start what cannot finish.
if (budget.total && budget.remaining() < 450000) {
  log(`budget: ${Math.round(budget.remaining() / 1000)}k left, the build half needs ~450k: returning the plan instead`)
  return { stage: 'plan_budget_stop', path, brief, scout, plan: spec, premortem: judged.premortem, viewpoints: judged.viewpoints }
}

// ---- Write: the MVP script, then the executed check until it passes (a self-repair loop, at most 3 rounds) ----
phase('Write')
const written = await agent(`${RULES}

Write ONE new file, ${path}: a Claude Code workflow script that implements this design exactly, nothing more.
${judged.ops_spec ? `FIRST, the cheap road: the design fits the tested operators. Save this spec to a file in your scratch space and run
\`python -B workshop/build/opsGHM.py compile <spec file> --out ${DIR}\` (it writes the script and its fixture, already
chaos-clean); then edit only what the design needs beyond the operators. Spec (data): ${judged.ops_spec}` : ''}
If ${path} exists already, stop and say so: never overwrite. If a hook refuses the write (GithubMaster keeps its
main folder read-only for sessions), do what its message says (a git worktree), write the same relative path
there, and report the path you actually wrote; run the check on that path.
Design: ${JSON.stringify(spec)}

${API}

Start from the closest proven skeleton when the design's shape is one of them (default dir only; it also writes the
fixture): \`python -B workshop/build/makeGHM.py flow ${name} "<one-line description>" --pattern <shape>\`, shapes
fan-verify, judge-panel, loop-until-dry, self-repair, canary, tournament, map-reduce; then fill in every placeholder it marks and reshape to the design.
House conventions (copy them from .claude/workflows/githubmaster.js and the references ${JSON.stringify(scout.references)}):
- the args contract first (\`const A = typeof args === 'string' ? {...} : (args || {})\`, refuse a missing required arg);
- one RULES string prepended to every prompt; each prompt self-contained (a subagent knows only its prompt);
- a schema for every result code reads; \`.filter(Boolean)\` on every parallel/pipeline result; a thrown Error with
  the stage name when a needed single result is null; log() whenever a cap drops work;
- human notes and other changing values only in late prompts (the resume cache is positional);
- no outward step without args.go; leave commits and pushes to the main session; no model: 'haiku';
- a header comment: what it does, the args, the most agents a run starts.${LESSONS}

Beside it write its fixture, ${path.replace(/\.js$/, '.fixture.json')}: {"args": <example args>, "stubs": {<agent label
prefix>: <canned result>}, "returns": [<the result fields its reader acts on>]}, canned results only where the
schema stubs ('stub', 0, false, first enum, one-item arrays) would stop the run early, so the dry run reaches EVERY
phase; "returns" makes a later edit that drops one of those fields fail the check. Then run \`python -B workshop/build/flowGHM.py check ${path}\`
(it uses the fixture). Fix every ERROR and every WARN you can, until it prints "dry run reached all N phases" and
FLOW OK with no "chaos:" WARN (each agent is killed in turn; a dead agent must end in the script's own Error or be
filtered, never a TypeError) and no prompt that points outside itself; at most 3 runs. Guard every pre-mortem
cause the design lists: ${JSON.stringify(judged.premortem || [])}. Report the last run's lines verbatim.`,
  { label: 'write', phase: 'Write', schema: WRITTEN, effort: 'high' })
if (!written) throw new Error('write returned nothing')
const at = written.path || path                     // a worktree path when the main folder refused the write
if (!written.passed) log(`flowGHM check still fails after ${written.rounds} run(s): the strangers will see why`)

// ---- Stranger: two independent passes, no shared notes ----
phase('Stranger')
const passes = (await parallel([
  () => agent(`${RULES}

You know nothing about this work. Read ONLY ${at}. You are about to run it.
From meta.whenToUse and the header comment alone, can you run it? Are the args clear, with defaults? Is each
agent's prompt understandable by an agent that sees nothing but that prompt (no "the above", no unexplained
names)? Is the return value what the person who runs it needs to act? Report blocks / should / taste. Edit nothing.`,
    { label: 'stranger:newcomer', phase: 'Stranger', schema: FINDINGS, effort: 'medium' })
    .then(r => r && { by: 'newcomer', ...r }),
  () => agent(`${RULES}

Break ${at}. Run \`python -B workshop/build/flowGHM.py check ${at} --args '${written.example_args.replace(/'/g, "\\'")}'\`
and once more with edge args (an empty list, a missing optional arg). Then look for: a field read that its schema
does not promise; a null not filtered; a loop or fan-out with no cap; a barrier no cross-item need justifies; a
changing value in an early prompt (breaks resume); untrusted text that could steer an outward step; an outward step
with no gate; a cost blow-up (agents x items); a verifier whose rubric is pasted into the author's prompt
(Goodhart); votes from identical prompts (correlated errors); an agent doing what a regex or jq could do; two
agents writing the same path; an agent with no way to say BLOCKED. Report each with file:line, blocks / should / taste. Edit nothing.`,
    { label: 'stranger:breaker', phase: 'Stranger', schema: FINDINGS, effort: 'medium' })
    .then(r => r && { by: 'breaker', ...r }),
])).filter(Boolean)
const findings = passes.flatMap(p => (p.findings || []).map(f => ({ ...f, by: p.by })))  // by: lets the forge's lessons group them
const toFix = findings.filter(f => f.severity !== 'taste')
const taste = findings.filter(f => f.severity === 'taste')
if (taste.length) log(`${taste.length} taste note(s) left for the human, not fixed`)

// ---- Refine: fix what blocks or should change, then the executed check again ----
phase('Refine')
const refined = toFix.length || !written.passed
  ? await agent(`${RULES}

Fix these findings in ${at}, each one or say why not:
${JSON.stringify(toFix, null, 1)}
${written.passed ? '' : `The last check failed:\n${written.check_lines.join('\n')}`}
Edit only ${at} and its .fixture.json. Then run \`python -B workshop/build/flowGHM.py check ${at}\` (it uses the
fixture; every phase must be reached) and report the last run's lines verbatim.`,
      { label: 'refine', phase: 'Refine', schema: WRITTEN, effort: 'high' })
  : null

const last = refined || written
return {
  stage: last.passed ? 'written_and_checked' : 'written_check_failing',
  path: at, ramble: A.ramble, heat: A.heat, source: A.source, brief, scout, plan: spec, check: last.check_lines, example_args: last.example_args,
  fixed: toFix, taste, findings,
  canary, premortem: judged.premortem,
  next: `Read ${at}, then commit it. First live run on the canary (one item through every stage): Workflow {scriptPath: "${at}", args: ${canary || last.example_args}}; then the full run. Record its tokens in the recipe's cost model (kaizen).`,
}
