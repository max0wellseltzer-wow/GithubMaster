export const meta = {
  name: 'ramble-forge',
  description: 'Turn a spoken ramble into one shipped GithubMaster piece: distill, scout, plan gate, MVP build, stranger pass, refine',
  whenToUse: 'You have a loose idea for a guard, check or tool and want it built once, small, and proven. Pass {ramble, go?, skill?}.',
  phases: [
    { title: 'Distill', detail: 'the four questions and the one thing, from the ramble' },
    { title: 'Scout', detail: 'is it built already; which pieces are the references' },
    { title: 'Plan', detail: 'a text game plan; stops here unless go is true' },
    { title: 'Build', detail: 'the MVP only' },
    { title: 'Stranger', detail: 'a newcomer and a cost skeptic walk it' },
    { title: 'Refine', detail: 'fix what both confirm, then prove it' },
  ],
}

// ramble-forge: the "ramble -> references -> plan -> MVP -> stranger pass -> ship -> skill"
// process, bent to GithubMaster's own rules: nothing built twice, a piece adds ONE thing,
// the bench/doctor prove it, and every token is claude-usage.
//
// args: { ramble: string, go?: boolean, skill?: boolean }
//   ramble  the idea, as loose as it came out (voice dictation is fine)
//   go      false (default) = plan mode: stop after Plan and return the plan for review.
//           true = build. Re-run with go:true and resumeFromRunId to reuse Distill/Scout/Plan.
//   skill   true = after Refine, write the process that worked as a skill draft (not installed).
// The workflow never commits, pushes or installs; the main session does that after review.
// At most 8 agents per run (6 without skill and with no findings).

const A = typeof args === 'string' ? { ramble: args } : (args || {})
if (!A.ramble) throw new Error('ramble-forge needs args.ramble: the idea, in your own words')

const RULES = `House rules (GithubMaster): locate with
\`python loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"\` then \`open <id>\`; read line ranges only.
A piece adds ONE thing (a guard, a check or a tool). Nothing is built twice: extend what exists.
Claim only what a line you read or a command you ran shows; otherwise write NOT IN CONTEXT.
Do not jump to conclusions: an unknown is a question, not an assumption.`

const FOUR = {
  type: 'object',
  properties: {
    outcome: { type: 'string', description: 'what the final outcome is' },
    output: { type: 'string', description: 'what the output looks like (file, hook, command, report)' },
    done: { type: 'string', description: 'what counts as done, as a check someone can run' },
    good_enough: { type: 'string', description: 'the bar below perfect that ships' },
    one_thing: { type: 'string', description: 'if it could do only one thing really well, that thing' },
    kind: { type: 'string', enum: ['guard', 'check', 'tool', 'unclear'] },
    who: { type: 'string', description: 'who meets it (Max, a Claude session, a newcomer), their pain and dream outcome' },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['outcome', 'output', 'done', 'good_enough', 'one_thing', 'kind', 'who', 'open_questions'],
}

const SCOUT = {
  type: 'object',
  properties: {
    already_exists: { type: 'boolean' },
    evidence: { type: 'array', items: { type: 'string' }, description: 'file:line or command lines that show it' },
    extend_instead: { type: 'string', description: 'the existing file to extend, or empty' },
    references: { type: 'array', items: { type: 'string' }, description: 'existing pieces whose shape to copy' },
    conventions: { type: 'string', description: 'the design system: folder, naming, selftest, card and README line those references share' },
  },
  required: ['already_exists', 'evidence', 'extend_instead', 'references', 'conventions'],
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

// ---- Distill: the ramble, answered against the four questions ----
phase('Distill')
const brief = await agent(`${RULES}

Here is a ramble, as loose as it was spoken:
"""${A.ramble}"""

Answer the four questions it is reaching for: the final outcome, what the output looks like,
what counts as done, what is good enough. Then the narrowing question: if this could do only ONE
thing really well, what is it? Say which kind of GithubMaster piece that one thing is (guard, check,
tool) and who meets it, with their pain and the outcome they want. Do not invent answers the ramble
does not support: put those in open_questions. Read only what you need to name the kind.`,
  { label: 'distill', phase: 'Distill', schema: FOUR, effort: 'medium' })
if (!brief) throw new Error('distill returned nothing')
log(`one thing: ${brief.one_thing} (${brief.kind})`)

// ---- Scout: built already? + the reference pieces (the repo is the mood board) ----
phase('Scout')
const scout = await agent(`${RULES}

The one thing to build: ${brief.one_thing}
Kind: ${brief.kind}. Output: ${brief.output}.

1. Is it already built, wholly or in part? Search with fractal.py and \`graphify query "<words>" --budget 600\`.
   Show evidence as file:line. If it exists, name the file to extend instead.
2. Pick 2-4 existing pieces of the same kind that are the best references: the ones whose shape a new
   piece should copy. Read them (line ranges) and write down the conventions they share, as a short
   design system: where the files live, naming, the selftest, how the card and README line read,
   how a stack picks it up.`,
  { label: 'scout', phase: 'Scout', schema: SCOUT, effort: 'medium' })
if (!scout) throw new Error('scout returned nothing')
if (scout.already_exists && !scout.extend_instead) {
  log('Already built and nothing to extend: stopping before any plan.')
  return { stopped: 'already_exists', brief, scout }
}

// ---- Plan: a text game plan, reviewed before tokens go into building ----
phase('Plan')
const plan = await agent(`${RULES}

Write the game plan for an MVP, in text only. Edit nothing.
Brief: ${JSON.stringify(brief)}
Scout: ${JSON.stringify(scout)}

The plan says: the files to create or extend (extend ${scout.extend_instead || 'nothing named'}),
following the conventions above; the smallest version that answers "${brief.done}"; what is left out
on purpose and kept for after feedback; the check that proves it (a selftest, pytest -q on named
tests, doctorGHM or the bench); and a rough claude-usage cost: what it adds to every session's
start (bytes in CLAUDE.md, skill listings, hook output) and to each call. Prefer the version that
adds nothing to a session's start. End with the open questions the human must answer, if any.`,
  { label: 'plan', phase: 'Plan', effort: 'high' })
if (!plan) throw new Error('plan returned nothing')

if (!A.go) {
  log('Plan mode: review the plan, add notes to the ramble, then re-run with go:true.')
  return { stage: 'plan_for_review', brief, scout, plan }
}

// ---- Build: the MVP and nothing more ----
phase('Build')
const built = await agent(`${RULES}

Build exactly this plan, nothing more. It is an MVP: no extra options, no second feature.
${plan}

Follow the reference conventions: ${scout.conventions}
Run the plan's check after the last edit and report: the files changed, the check command, its
result lines. Do not commit, push or install anything.`,
  { label: 'build', phase: 'Build', effort: 'high' })

// ---- Stranger: two independent passes, no shared notes ----
phase('Stranger')
const [newcomer, skeptic] = await parallel([
  () => agent(`${RULES}

You know nothing about this work. A piece was just added to this repo (see \`git status\` and
\`git diff\`). Walk it as a newcomer would: from README.md to running it. Is it obvious what it
does and why you would want it? Is the one action you should take clear? Does every line point at
that action? Report what blocks, what should change, what is taste. Edit nothing.`,
    { label: 'stranger:newcomer', phase: 'Stranger', schema: FINDINGS, effort: 'medium' }),
  () => agent(`${RULES}

Audit the uncommitted change (\`git diff\`, \`git status\`) for claude-usage: bytes it adds to every
session's start, hook output per call, skill-listing weight, extra model calls, anything that could
be counted. Also try to break the claim that it works: rerun its check once. Report findings with
file:line. Edit nothing.`,
    { label: 'stranger:cost', phase: 'Stranger', schema: FINDINGS, effort: 'medium' }),
])
const findings = [newcomer, skeptic].filter(Boolean).flatMap(r => r.findings)
const toFix = findings.filter(f => f.severity !== 'taste')
const taste = findings.filter(f => f.severity === 'taste')
if (taste.length) log(`${taste.length} taste notes left for the human, not fixed`)

// ---- Refine: fix what blocks or should change, then prove it again ----
phase('Refine')
const refined = toFix.length
  ? await agent(`${RULES}

Fix these findings on the uncommitted change, each one or say why not:
${JSON.stringify(toFix, null, 1)}

Then run the plan's check again after the last edit. The plan, for its check:
${plan.slice(0, 1500)}
Report each finding as fixed (file:line) or not (why), and the check's result lines.
Do not commit, push or install.`,
      { label: 'refine', phase: 'Refine', effort: 'high' })
  : 'nothing to fix'

// ---- Optional: the process that worked, as a skill draft ----
let skillDraft = null
if (A.skill) {
  skillDraft = await agent(`${RULES}

Write a skill DRAFT (do not install it; write it to the session scratchpad, not .claude/skills)
that repeats what this run did for the next idea: ramble -> four questions + one thing -> scout
(built already? references) -> text plan reviewed before building -> MVP -> newcomer and cost
passes -> refine. Keep its description short: every installed skill's description is paid for in
every session. Return the draft's path and its text.`,
    { label: 'skill-draft', phase: 'Refine', effort: 'medium' })
}

return { stage: 'built_unshipped', brief, scout, plan, built, findings, taste, refined, skillDraft }
