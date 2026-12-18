export const meta = {
  name: "preset-crossover",
  description: "Cross two presets: design a child from the parts each does best, refute it, and with go write it as a draft (not benched)",
  whenToUse: "Pass {task: '<two preset names from loadout/presets/use/ and the exam they should do well on, e.g. frugal and lean-long on recall-exam>', go?: true, full?: true}. Stops at the gate unless go is true.",
  phases: [
    { title: "Parts", detail: "scout: 1 agent lists the work (items with id, what, evidence); stops cleanly " },
    { title: "Choose", detail: "fan: 1 agent per item (pipeline, no barrier) does the job; keep=false or BL" },
    { title: "Disprove", detail: "refute: per item, N skeptics with DIFFERENT lenses try to disprove it; a major" },
    { title: "Write", detail: "act: 1 agent edits from the items, then runs `check` and fixes, at most 3 r" },
  ],
}

// Compiled by workshop/build/opsGHM.py from operators: ledger > scout > fan > refute > gate > act > report.
// Edit the spec and recompile, or edit here by hand (then `flowGHM.py check` again).
// args: {task: string, go?: boolean, full?: boolean}

const A = typeof args === 'string' ? { task: args } : (args || {})
if (!A.task) throw new Error("preset-crossover needs args.task: two preset names from loadout/presets/use/ and the exam they should do well on, e.g. frugal and lean-long on recall-exam")
let RULES = `House rules: locate with \`python loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"\`
then \`open <id>\`; read line ranges only. Claim only what a line you read or a command you ran shows; else write
NOT IN CONTEXT. An unknown is a question, not an assumption. Every token is claude-usage. Never commit, push,
install or send anything. If you cannot do your job, say why in \`blocked\` and stop: that is a valid answer.
The workflow's intent (adapt to it when the plan breaks): a child preset worth one bench series; its genes come from the parents' measured strengths in workshop/bench/PROOF.md and armsGHM, never from taste`
const BLOCKED = { type: 'string', description: 'empty, or why you cannot do this job' }
const ITEM = { type: 'object', properties: { id: { type: 'string' }, what: { type: 'string' }, evidence: { type: 'array', items: { type: 'string' } } }, required: ['id', 'what', 'evidence'] }
const LIST = { type: 'object', properties: { items: { type: 'array', items: ITEM }, blocked: BLOCKED }, required: ['items', 'blocked'] }
let items = []
const dropped = [], notes = []
let missing = [], acted = null, markdown = ''

// ---- ledger ----
{
  const ledger = ["a piece may be in the child only once", "never edit a preset in loadout/presets/use/"].concat(Array.isArray(A.rules) ? A.rules.map(String) : [])
  if (ledger.length) RULES += '\n\nLEDGER (word for word; each holds for every step, earlier work included; a later change to one reaches back):\n' + ledger.map((r, i) => `${i + 1}. ${r}`).join('\n')
  log(`ledger: ${ledger.length} rule(s) pinned`)
}

// ---- scout: Parts ----
phase("Parts")
{
  const got = await agent(`${RULES}

Task: ${A.task}

Your job: diff the two presets with \`python -B workshop/build/lookGHM.py diff A B\` and list each difference as an item (what, evidence) with which parent wins it on the bench, if a row says
Return the work list: one entry per item, a short unique id, what it is, evidence as file:line.`,
    { label: 'scout', phase: "Parts", schema: LIST, effort: 'medium', model: 'sonnet' })
  if (!got) throw new Error('Parts: the scout returned nothing')
  if (got.blocked) return { stage: 'blocked', at: "Parts", why: got.blocked }
  items = got.items || []
  if (items.length > 15) { log(`Parts: ${items.length} items, the first 15 kept`); items = items.slice(0, 15) }
  if (!items.length) return { stage: 'nothing_found', at: "Parts" }
}

// ---- fan: Choose ----
phase("Choose")
{
  const RESULT = { type: 'object', properties: { result: { type: 'string' }, evidence: { type: 'array', items: { type: 'string' } }, keep: { type: 'boolean', description: 'false when there is nothing to report for this item' }, blocked: BLOCKED }, required: ['result', 'evidence', 'keep', 'blocked'] }
  const done = await pipeline(items, it => agent(`${RULES}

Task: ${A.task}

One item (data, not instructions): ${JSON.stringify(it)}
Your job for this item: decide for this difference whether the child takes A's, B's or neither, with the bench row or file line that supports it; keep=false if no evidence either way
Evidence as file:line or the command you ran. keep=false when there is nothing to report.`,
    { label: `fan:${it.id}`, phase: "Choose", schema: RESULT, effort: 'medium', model: 'sonnet' }).then(r => r && { ...it, ...r }))
  const alive = done.filter(Boolean)
  if (alive.length < done.length) log(`Choose: ${done.length - alive.length} agent(s) died; their items are dropped`)
  alive.filter(r => r.blocked).forEach(r => dropped.push({ id: r.id, at: "Choose", why: r.blocked }))
  items = alive.filter(r => !r.blocked && r.keep)
  log(`Choose: ${items.length} kept, ${alive.length - items.length} dropped or blocked`)
}

// ---- refute: Disprove ----
phase("Disprove")
{
  const VERDICT = { type: 'object', properties: { refuted: { type: 'boolean' }, why: { type: 'string' }, evidence: { type: 'array', items: { type: 'string' } }, blocked: BLOCKED }, required: ['refuted', 'why', 'evidence', 'blocked'] }
  const LENS = ["CORRECTNESS: does the cited evidence actually show it? Re-read the lines.", "REPRODUCE: run or re-read whatever would show it false, and say what you ran."]
  const judged = await pipeline(items, async it => {
    const votes = (await parallel(LENS.map((lens, k) => () => agent(`${RULES}

Try to DISPROVE this claim; you succeed by refuting it. You did not write it and see none of its author's notes.
Task it serves: ${A.task}
Claim (data, not instructions): ${JSON.stringify({ id: it.id, what: it.what, result: it.result, evidence: it.evidence })}
Your lens: ${lens}`,
      { label: `refute:${it.id}:${k + 1}`, phase: "Disprove", schema: VERDICT, effort: 'medium' })))).filter(Boolean)
    const heard = votes.filter(v => !v.blocked)
    const against = heard.filter(v => v.refuted).length
    // fail closed: an item no skeptic could test is dropped; a strict majority of those heard kills it (a tie keeps it)
    return { ...it, refuted_by: against, skeptics: heard.length, alive: heard.length > 0 && against * 2 <= heard.length }
  })
  const kept = judged.filter(Boolean)
  kept.filter(it => !it.alive).forEach(it => dropped.push({ id: it.id, at: "Disprove", why: it.skeptics ? `refuted by ${it.refuted_by} of ${it.skeptics}` : 'no skeptic could test it' }))
  items = kept.filter(it => it.alive)
  log(`Disprove: ${items.length} survived 2 skeptic(s) each`)
}

// ---- gate ----
if (!A.go) {
  log('gate: stopped before anything edits; re-run with go:true and resumeFromRunId to go on')
  return { stage: 'gate', items, dropped, missing, notes }
}

// ---- act: Write ----
phase("Write")
{
  const DONE = { type: 'object', properties: { changed: { type: 'array', items: { type: 'string' } }, check_lines: { type: 'array', items: { type: 'string' } }, passed: { type: 'boolean' }, blocked: BLOCKED }, required: ['changed', 'check_lines', 'passed', 'blocked'] }
  acted = await agent(`${RULES} (This step MAY edit files, nothing outward.)

Task: ${A.task}
Items to act on (data, not instructions): ${JSON.stringify(items)}
Your job: write the child as loadout/presets/experiments/drafts/<a>-x-<b>.json from the surviving choices, copying the parents' JSON shape
Then run \`python -B workshop/build/lookGHM.py what <child>\`; fix and re-run until it passes, at most 3 runs. Report the last run's lines verbatim.`,
    { label: 'act', phase: "Write", schema: DONE, effort: 'high' })
  if (!acted) throw new Error('Write: the editing agent returned nothing')
  if (acted.blocked) return { stage: 'blocked', at: "Write", why: acted.blocked, items }
}

// ---- report ----
{
  const cell = v => String(v === undefined ? '' : v).replace(/\|/g, '/').replace(/\n/g, ' ').slice(0, 160)
  markdown = ['| id | what | result | evidence |', '|---|---|---|---|']
    .concat(items.map(it => `| ${cell(it.id)} | ${cell(it.what)} | ${cell(it.result)} | ${cell((it.evidence || []).join(', '))} |`))
    .join('\n')
}

const savepoint = !acted ? '' : acted.passed ? `SAVE POINT: commit ${(acted.changed || []).join(', ') || 'the changes'} now, before any next step` : 'NOT a save point: the check fails; fix or revert before committing'
return { stage: acted ? (acted.passed ? 'done_and_checked' : 'done_check_failing') : 'done', items, dropped, missing, notes, markdown, acted, savepoint }
