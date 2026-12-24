export const meta = {
  name: 'ramble-forge',
  description: 'A spoken ramble to one proven GithubMaster piece, the house way: distill, scout, bet+plan gate, build in a worktree, stranger deck, refine and settle',
  whenToUse: 'A loose idea for a guard, check, tool or kit piece. Build args with `python -B workshop/build/forge/forgeGHM.py args "<ramble>" --profile <p>`; record the result with `forgeGHM.py record`.',
  phases: [
    { title: 'Distill', detail: 'four questions, the one thing, open questions for Max (or a blend of two ideas)' },
    { title: 'Scout', detail: 'find-before-build, triangulate, reference pieces as the design system' },
    { title: 'Plan', detail: 'the bet and the MVP plan; the default stop' },
    { title: 'Build', detail: 'makeGHM.py piece in a worktree, then its selftest' },
    { title: 'Stranger', detail: 'the stranger deck walks it, each blind to the others' },
    { title: 'Refine', detail: 'fix what blocks, settle the bet, draft a recipe' },
  ],
}

// ramble-forge: ramble -> references -> plan review -> MVP -> stranger pass -> ship -> repeatable,
// bent onto GithubMaster's own systems. Each phase runs a house recipe instead of inventing one:
//   Distill  recipes/grill-and-quote.md   (unknowns become questions for Max, never guesses)
//   Scout    recipes/find-before-build.md + the /triangulate relations (where does it sit beside what exists)
//   Plan     /bet-first                   (Failed/Why/Change/Moves/Risks before any edit) + `makeGHM.py steps piece`
//   Build    `makeGHM.py piece ...`       (the house scaffold) in a git worktree, as the main-folder guard asks
//   Refine   settle the bet the evolveGHM way; the process that worked becomes a recipes/ page draft (zero
//            bytes at session start, unlike a skill)
// Args come from `workshop/build/forge/forgeGHM.py args` (profiles and the stranger deck: workshop/build/forge/deck.json),
// and `forgeGHM.py record` keeps the returned object as a card in workshop/build/forge/cards/.
// or by hand: { ramble, blend?: [a, b], stop_after?, notes?, strangers?: [{key, prompt}], effort?: {phase: level}, recipe? }
// The workflow never pushes, merges or installs. Build and Refine commit on the worktree branch only.

const ORDER = ['distill', 'scout', 'plan', 'build', 'stranger', 'refine']
const A = typeof args === 'string' ? { ramble: args } : (args || {})
if (A.go) A.stop_after = A.stop_after || 'refine'           // v1 alias
const STOP = A.stop_after || 'plan'
if (!ORDER.includes(STOP)) throw new Error(`stop_after must be one of ${ORDER.join(', ')}`)
const reaches = p => ORDER.indexOf(p) <= ORDER.indexOf(STOP)
const blend = Array.isArray(A.blend) && A.blend.length === 2 ? A.blend : null
if (!A.ramble && !blend) throw new Error('ramble-forge needs args.ramble (the idea, in your own words) or args.blend: [a, b]')
const E = Object.assign({ distill: 'medium', scout: 'medium', plan: 'high', build: 'high', stranger: 'medium', refine: 'high', recipe: 'medium' }, A.effort || {})
const DEFAULT_DECK = [
  { key: 'newcomer', prompt: 'You know nothing about this work. Walk it from README.md to running it. Is it obvious what it does, why you would want it, and the one action to take?' },
  { key: 'cost', prompt: 'Audit it for claude-usage: bytes added to every session start, hook output per call, skill-listing weight, extra model calls. Rerun its check once to try to break the claim that it works.' },
]
const DECK = Array.isArray(A.strangers) && A.strangers.length ? A.strangers : DEFAULT_DECK

const RULES = `House rules (GithubMaster). Locate with
\`python -S -B loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"\`, then \`open <id>\`; read line ranges only.
Look before making: \`python -B workshop/build/lookGHM.py catalog | what <name> | recipe "<words>"\`.
Ask the code graph before reading code: \`graphify explain <name>\`, \`graphify affected "<file.py::function>"\`
(what a change touches, Max's asks in workshop/maps/ASKED.md included), \`graphify query "<words>" --budget 600\`.
A piece adds ONE thing (a guard, a check or a tool). Nothing is built twice: extend what exists.
A new kit group or family is Max's decision: use the groups that exist.
Claim only what a line you read or a command you ran shows; otherwise write NOT IN CONTEXT.
Do not jump to conclusions: an unknown is a question for Max, not an assumption.`

const S = (properties, required) => ({ type: 'object', properties, required: required || Object.keys(properties) })
const str = d => ({ type: 'string', description: d })
const list = d => ({ type: 'array', items: { type: 'string' }, description: d })

const BRIEF = S({
  slug: str('kebab-case name for the idea, 2-4 words; it names the worktree and the vault card'),
  blend_word: str('blend mode only: the coined third word, else empty'),
  outcome: str('the final outcome'),
  output: str('what the output looks like: hook, command, file, report'),
  done: str('what counts as done, as a check someone can run'),
  good_enough: str('the bar below perfect that ships'),
  one_thing: str('if it could do only one thing really well, that thing'),
  kind: { type: 'string', enum: ['guard', 'check', 'kit', 'skill', 'recipe', 'unclear'] },
  who: str('who meets it (Max, a Claude session, a newcomer, another agent), their pain and dream outcome'),
  too_big: { type: 'boolean', description: 'true when it is many pieces: it should be a wayfinder map, not one forge run' },
  open_questions: list('questions only Max can answer, each worded so his reply can be quoted (grill-and-quote)'),
})
const SCOUT = S({
  already_exists: { type: 'boolean' },
  evidence: list('file:line or command lines that show what exists'),
  extend_instead: str('the existing file or piece to extend, or empty'),
  relation: str('the /triangulate relation to its nearest existing thing: opposite, adjacent, perpendicular, parallel or triangulated, and that thing'),
  references: list('2-4 existing pieces whose shape to copy'),
  conventions: str('the design system those references share: folder, naming, docstring, selftest, install.py, stack line'),
  make_path: str('the makeGHM.py piece path to scaffold, e.g. kits/<existing group>/<thing>/<thing>.<variant>, or empty when extending'),
})
const BUILT = S({ worktree: str('the worktree path'), branch: str('its branch'), files: list('files changed'), check: str('the check command'), result: str('the check result lines') })
const FINDINGS = S({
  findings: {
    type: 'array',
    items: S({ where: str('file:line'), problem: str('what is wrong'), fix: str('the fix'), severity: { type: 'string', enum: ['blocks', 'should', 'taste'] } }),
  },
})
const SETTLED = S({ fixed: list('finding -> file:line'), not_fixed: list('finding -> why'), check: str('the check command and its result lines'), verdict: { type: 'string', enum: ['EFFECTIVE', 'PARTLY', 'MIXED', 'HARMFUL', 'NO EFFECT'] } })

const out = { ramble: A.ramble || null, blend, stop_after: STOP, deck: DECK.map(d => d.key),
  heat: A.heat || [], source: A.source || [], lessons: A.lessons || [] }
// The cycle (workshop/build/forge/cycle.py) reads three things by code, at zero tokens, before any agent runs:
const FEEL = out.heat.length ? `The ramble's feeling, read by code (forgeGHM heat). PAIN and HOT clauses carry the conviction:
the one thing must answer one of them. TENTATIVE clauses become open questions or are left out, never the core:
${out.heat.map(h => `- ${h.mark}: ${h.clause}`).join('\n')}` : ''
out.gap = A.gap || ''
const GAP = out.gap ? `workshop/maps/ASKED.md says this ask is already answered in part. Forge ONLY what is still missing:
"${out.gap}"
Extend what answers the rest; never rebuild it.` : ''
const SAID = out.source.length ? `These are Max's own words, said at ${out.source.map(s => `${s.file}:${s.line}`).join(', ')}.
Read those lines for what was around them. Quote him; never reword him.` : ''
out.graph = A.graph || []
const GRAPH = out.graph.length ? `The code graph, read by code (forgeGHM graph): these functions already answer this ask, and these
depend on them. Start from them; extend, do not rebuild:
${out.graph.map(g => `- ${g}`).join('\n')}` : ''
const LEARNED = out.lessons.length ? `Past forge runs were sent back for these. Plan and build so they cannot happen again:
- ${out.lessons.join('\n- ')}` : ''
// The plan's agent alone had the notes, so a later one put back defaults Max had overruled: every agent from the plan on gets them.
const NOTES = A.notes ? `Max's notes on the last plan, which win over anything above:\n"""${A.notes}"""` : ''
const done = stage => (log(`stopped after ${stage} (stop_after=${STOP})`), Object.assign(out, { stage }))

// ---- Distill ----
phase('Distill')
const source = blend
  ? `Two ideas to blend (word1-word2=word3: a new idea made from the network of meaning both in between and shared by them):
A: """${blend[0]}"""
B: """${blend[1]}"""
Name the third idea in a coined word (blend_word), then treat that third idea as the ramble.`
  : `A ramble, as loose as it was spoken:\n"""${A.ramble}"""`
const feeling = [GAP, FEEL, SAID].filter(Boolean).join('\n\n')
out.brief = await agent(`${RULES}

${source}
${feeling}

Answer the four questions it reaches for: the final outcome, what the output looks like, what counts as done,
what is good enough. Then narrow: if it could do only ONE thing really well, what is it? Name the kind of
GithubMaster thing it is and who meets it, with their pain and dream outcome. If it is really many pieces, set
too_big (it belongs in \`makeGHM.py map\`, recipes/wayfinder-map.md). Anything the words do not support goes in
open_questions, worded so Max's reply can be quoted (recipes/grill-and-quote.md). Read only what you need.`,
  { label: 'distill', phase: 'Distill', schema: BRIEF, effort: E.distill })
if (!out.brief) throw new Error('distill returned nothing')
log(`${out.brief.slug}: ${out.brief.one_thing} (${out.brief.kind})${out.brief.blend_word ? ` = ${out.brief.blend_word}` : ''}`)
if (out.brief.too_big) { log('too big for one piece: chart it with makeGHM.py map instead'); return done('too_big') }
if (!reaches('scout')) return done('distill')

// ---- Scout ----
phase('Scout')
out.scout = await agent(`${RULES}

The one thing: ${out.brief.one_thing}. Kind: ${out.brief.kind}. Output: ${out.brief.output}.

Follow workshop/build/recipes/find-before-build.md: is it built already, wholly or in part? Evidence as file:line.
If it exists, name what to extend. Then place it with the /triangulate relations (.claude/skills/triangulate/SKILL.md):
which existing thing is it opposite, adjacent, perpendicular, parallel to, or a join of? Pick 2-4 reference pieces
of the same kind. The house design system already exists: workshop/build/templates/ and \`makeGHM.py steps piece\`.
Start from it; write down only what the references add to it. Give the makeGHM.py piece path,
inside a kit group or family that exists.
${GRAPH}`,
  { label: 'scout', phase: 'Scout', schema: SCOUT, effort: E.scout, model: 'sonnet' })
if (!out.scout) throw new Error('scout returned nothing')
if (out.scout.already_exists && !out.scout.extend_instead) { log('already built, nothing to extend'); return done('already_exists') }
if (!reaches('plan')) return done('scout')

// ---- Plan: the bet, then the MVP; text only ----
phase('Plan')
out.plan = await agent(`${RULES}

Write the plan for an MVP, in text only. Edit nothing.
Brief: ${JSON.stringify(out.brief)}
Scout: ${JSON.stringify(out.scout)}
${NOTES}

1. The bet, five lines (.claude/skills/bet-first/SKILL.md): Failed, Why, Change, Moves, Risks.
   Risks: for each function the plan changes, \`graphify affected "<file.py::function>"\`; name what it reaches.
2. Files: \`python -B workshop/build/makeGHM.py piece ${out.scout.make_path || '<path>'} "<one sentence>"\`, or the
   file to extend (${out.scout.extend_instead || 'none named'}). The smallest version that meets: "${out.brief.done}".
3. Left out on purpose, kept for after feedback.
4. The checks, from \`python -B workshop/build/makeGHM.py steps piece\`: the selftest, checkupGHM, the bench pair.
5. claude-usage: what it adds to every session start and to each call. Prefer the version that adds nothing at start.
6. Open questions for Max, if any.
${LEARNED}`,
  { label: 'plan', phase: 'Plan', effort: E.plan })
if (!out.plan) throw new Error('plan returned nothing')
if (!reaches('build')) return done('plan')

// ---- Build: in a worktree, as the main-folder guard asks ----
phase('Build')
const WT = `.claude/worktrees/forge-${out.brief.slug}`
out.built = await agent(`${RULES}

Build exactly this plan, nothing more: an MVP, no extra options, no second feature.
${out.plan}
${NOTES}

Work in a worktree: from the repo root run \`git worktree add ${WT} -b forge-${out.brief.slug}\` (reuse it if it
exists) and make every edit there. Scaffold with makeGHM.py as the plan says; follow these conventions:
${out.scout.conventions}
${LEARNED}
After the last edit run the plan's checks, then commit on the worktree branch. Do not push, merge or install.`,
  { label: 'build', phase: 'Build', schema: BUILT, effort: E.build })
if (!out.built) throw new Error('build returned nothing')
if (!reaches('stranger')) return done('build')

// ---- Stranger: the deck, each blind to the others ----
phase('Stranger')
const where = `the work is in the worktree ${out.built.worktree} on branch ${out.built.branch}: read it with \`git -C ${out.built.worktree} diff HEAD~1\` and its files`
const reviews = await parallel(DECK.map(d => () =>
  agent(`${RULES}\n\nYou are the "${d.key}" stranger. ${d.prompt}\nWhat to walk: ${where}.\n${NOTES}\nReport what blocks, what should change, what is only taste, each with file:line. Edit nothing.`,
    { label: `stranger:${d.key}`, phase: 'Stranger', schema: FINDINGS, effort: E.stranger })
    .then(r => r && r.findings.map(f => Object.assign({ by: d.key }, f)))))
out.findings = reviews.filter(Boolean).flat()
out.taste = out.findings.filter(f => f.severity === 'taste')
const toFix = out.findings.filter(f => f.severity !== 'taste')
log(`${out.findings.length} findings: ${toFix.length} to fix, ${out.taste.length} taste notes left for Max`)
if (!reaches('refine')) return done('stranger')

// ---- Refine: fix, rerun, settle the bet ----
phase('Refine')
out.settled = await agent(`${RULES}

In the worktree ${out.built.worktree}, fix these findings, each one or say why not:
${JSON.stringify(toFix, null, 1)}
Then rerun the checks after the last edit and commit on ${out.built.branch}. Settle the plan's bet in one word the
evolveGHM way: EFFECTIVE (Moves flipped, Risks held), PARTLY, MIXED, HARMFUL or NO EFFECT. The plan, for its bet and checks:
${out.plan.slice(0, 2500)}
${NOTES}`,
  { label: 'refine', phase: 'Refine', schema: SETTLED, effort: E.refine })

if (A.recipe) {
  out.recipe = await agent(`${RULES}

Draft a recipe page in the format of workshop/build/recipes/*.md (first line "# Recipe: ...", then a "**Use it:**" line,
"**Why:**", "## Steps", "## Real example") for the way of working this run showed, if it differs from
workshop/build/recipes/ramble-forge.md; if it does not, say so in one line. Return the text only; write no file.
What happened: ${JSON.stringify({ brief: out.brief, relation: out.scout.relation, verdict: out.settled && out.settled.verdict, findings: out.findings.length })}`,
    { label: 'recipe-draft', phase: 'Refine', effort: E.recipe })
}
if (budget.total) log(`spent ${budget.spent()} of ${budget.total} output tokens`)
return done('refine')
