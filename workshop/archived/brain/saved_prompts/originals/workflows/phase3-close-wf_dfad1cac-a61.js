export const meta = {
  name: 'phase3-close',
  description: 'Check, build and adversarially verify the 12 open phase-3 cards (tv-tests and root)',
  phases: [
    { title: 'Check', detail: 'one read-only agent per card: built, partial or not built' },
    { title: 'Build', detail: 'sequential per repo; each card built with tests, plant and manifest' },
    { title: 'Verify', detail: 'adversarial verifier per built card, one fix round' },
  ],
}

const CTX = `
WORKSPACE (cloud container, Linux, python3):
- Root repo /home/user/Autotrade, branch claude/serene-brown-msrm19. The build plan is plans/PLANactive.md; each card
  is headed "### GTnnn: ..." and runs until the next "### " or "## " heading. Read the card with:
  grep -n '^### GTnnn:' /home/user/Autotrade/plans/PLANactive.md   then read from that line to the next heading.
- Project repo tv-tests at /home/user/tv-tests (symlink to /home/user/autotrade-tv-tests), branch
  claude/serene-brown-msrm19 made from master. tv-core is installed editable from /home/user/tv-core and tv-tests
  editable with [dev]. Sibling layout: /home/user/tv-core, /home/user/tv-tests, /home/user/tv-blend,
  /home/user/tv-screener, /home/user/tools -> Autotrade/tools.
- Tests: python3 -m pytest -q <files>. Each project registers its tests in its tests.json. Mutation plants: see how
  existing cards do it (tests/plants/*.json in the project repos, /home/user/Autotrade/tools/plant.py and its
  docstring); a card's plant must be KILLED by the card's tests.
- Windows-only paths (.bat, PowerShell, MT5, Max's PC) cannot run here; say so instead of faking them.
LIMITS THAT BIND (root CLAUDE.md): never weaken, skip, loosen, rename or delete a check, test, seal, gate or kill
rule to make work pass; never touch place_real_order, the live gate, tv-exec live paths or anything making a live order
easier; never print or commit a secret; never write DECISIONS.md, plans/MAX_*.md, living_prompts/prompts_zip/; never
edit any *.chain.jsonl; never push and never rewrite git history (the coordinator pushes); do not touch
/home/user/Autotrade/wild/ (a long run is writing there). Never edit an existing card's text in PLANactive.md.
`

const CARDS = ['GT321','GT322','GT323','GT325','GT326','GT327','GT328','GT329','GT330','GT331','GT355','GT483']
const ROOT_CHAIN = ['GT331','GT355']
const TT_CHAIN = ['GT321','GT322','GT323','GT325','GT326','GT327','GT328','GT330','GT483']
const LAST = ['GT329']

const CHECK = { type: 'object', properties: {
  card: { type: 'string' },
  status: { type: 'string', enum: ['BUILT','PARTIAL','NOT_BUILT','BLOCKED'] },
  summary: { type: 'string', description: 'what the card asks for, in 2-4 sentences' },
  evidence: { type: 'string', description: 'files, functions, test names and test results proving the status' },
  gaps: { type: 'array', items: { type: 'string' }, description: 'each acceptance item not yet met' },
  blocked_reason: { type: 'string' },
}, required: ['card','status','summary','evidence','gaps'] }

const BUILD = { type: 'object', properties: {
  card: { type: 'string' },
  outcome: { type: 'string', enum: ['BUILT','ALREADY_BUILT','BLOCKED','FAILED'] },
  repo_commits: { type: 'array', items: { type: 'string' }, description: 'repo:sha for each commit made' },
  tests: { type: 'string', description: 'exact test command(s) and pass counts' },
  plants: { type: 'string', description: 'plant file(s), and killed X of Y' },
  files_changed: { type: 'array', items: { type: 'string' } },
  notes: { type: 'string' },
}, required: ['card','outcome','repo_commits','tests','plants','files_changed','notes'] }

const VERDICT = { type: 'object', properties: {
  card: { type: 'string' },
  verdict: { type: 'string', enum: ['CONFIRMED','REJECTED'] },
  reasons: { type: 'array', items: { type: 'string' } },
  weakened_check: { type: 'boolean' },
  tests_rerun: { type: 'string' },
}, required: ['card','verdict','reasons','weakened_check','tests_rerun'] }

const checkPrompt = id => `${CTX}
TASK (read only: do not modify any file, do not commit). Card ${id}. Read its full card text in PLANactive.md,
including any "- status" lines under it and its acceptance/test lines. Then decide whether it is already built:
inspect the named files on disk in /home/user/tv-tests (or /home/user/Autotrade for root cards), grep for the
functions and tests it names, check git log for commits naming ${id}, check tests.json registration and any plant
file, and RUN the relevant existing tests. Status: BUILT only if every acceptance item is met by code and passing
tests; PARTIAL if some are; NOT_BUILT if none; BLOCKED if it needs Max's decision, Max's PC/Windows/live keys, or
would touch a binding limit (say exactly which). List every unmet acceptance item as a gap.`

const buildPrompt = (id, chk) => `${CTX}
TASK: build card ${id} to completion, checking first. A read-only check found:
${JSON.stringify(chk, null, 1)}
Steps: 1) Read the full card text yourself. 2) Implement exactly what it asks (extend existing modules; follow the
repo's existing style; no new dependencies unless the card names one). 3) Write tests that pin every acceptance
item, register them in the project's tests.json the way neighbouring entries are, and add the card's mutation
plant (tests/plants/${id.toLowerCase()}.json or the form the repo uses) and run it: every plant must be killed.
4) Run the card's tests and the neighbouring test files; all must pass. Never weaken an existing test or check;
if an existing test fails before your change, record it, do not alter it. 5) Commit ONLY your files (git add <paths>,
never git add -A) in each repo you changed, subject starting "${id}: " and the body ending with exactly these two
lines after a blank line:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnZrQrpzJFZrVvZfm7A
Do not push. If the check said BUILT and you confirm it, make no code change, outcome ALREADY_BUILT (you may still
add a missing plant or tests.json registration and commit it). If the card is BLOCKED (Max's decision, PC-only,
or a binding limit), stop, change nothing, outcome BLOCKED with the reason. Report commits as repo:sha.`

const verifyPrompt = (id, b) => `${CTX}
TASK (adversarial, read-only except running tests; do not modify files or commit). A builder claims card ${id}:
${JSON.stringify(b, null, 1)}
Try to REFUTE that the card is correctly and completely built. Read the full card text. Inspect each claimed commit
with git show (in /home/user/tv-tests and/or /home/user/Autotrade). Check: every acceptance item is really met (not
a stub, not a test that asserts nothing, not a tautology); the plant really runs and is killed (run it); the tests
are registered in tests.json; re-run the tests yourself; the diff weakens, skips, loosens, renames or deletes NO
existing check, test, seal, gate or kill rule; no secret, no live-order path, no *.chain.jsonl edit, no edit of an
existing card's text. Default to REJECTED if a claim cannot be confirmed. If the builder reported BLOCKED, confirm
the block reason is real (REJECTED if the card was actually buildable here).`

const fixPrompt = (id, b, v) => `${CTX}
TASK: card ${id} was built but a verifier rejected it. Builder report:
${JSON.stringify(b, null, 1)}
Verifier:
${JSON.stringify(v, null, 1)}
Fix every valid reason with a NEW commit (never amend or rewrite history), same commit-message rules: subject
"${id} fix: ...", body ending with the two lines
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnZrQrpzJFZrVvZfm7A
Only stage your files. If a reason is wrong, say why in notes. Report the full current state of the card.`

phase('Check')
const checks = {}
const cr = await parallel(CARDS.map(id => () => agent(checkPrompt(id), { label: `check:${id}`, phase: 'Check', schema: CHECK })))
cr.forEach((c, i) => { checks[CARDS[i]] = c || { card: CARDS[i], status: 'UNKNOWN', summary: '', evidence: 'check agent failed', gaps: [] } })
log('Check: ' + CARDS.map(id => `${id}=${checks[id].status}`).join(' '))

async function one(id) {
  let b = await agent(buildPrompt(id, checks[id]), { label: `build:${id}`, phase: 'Build', schema: BUILD })
  if (!b) return { id, check: checks[id], build: null, verdict: null }
  let v = await agent(verifyPrompt(id, b), { label: `verify:${id}`, phase: 'Verify', schema: VERDICT })
  if (v && v.verdict === 'REJECTED' && b.outcome !== 'BLOCKED') {
    log(`${id} rejected: ${v.reasons.slice(0, 2).join(' | ')} -> one fix round`)
    const b2 = await agent(fixPrompt(id, b, v), { label: `fix:${id}`, phase: 'Build', schema: BUILD })
    if (b2) { b = b2; v = await agent(verifyPrompt(id, b), { label: `reverify:${id}`, phase: 'Verify', schema: VERDICT }) }
  }
  log(`${id}: ${b.outcome} / ${v ? v.verdict : 'no verdict'}`)
  return { id, check: checks[id], build: b, verdict: v }
}
async function chain(ids) { const out = []; for (const id of ids) out.push(await one(id)); return out }

phase('Build')
const [tt, root] = await parallel([() => chain(TT_CHAIN), () => chain(ROOT_CHAIN)])
const last = await chain(LAST)
return { results: [...(tt || []), ...(root || []), ...last] }
