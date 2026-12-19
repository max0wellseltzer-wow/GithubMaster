export const meta = {
  name: 'design-hybrids-lean',
  description: 'Seven proposers invent hybrids and larger structures from the block cards; merged; each checked once against the real repos (already built, wiring, worth)',
  phases: [
    { title: 'Propose', detail: 'seven angles, two proposals each, in the house hybrid grammar' },
    { title: 'Merge', detail: 'dedupe across all proposals' },
    { title: 'Verify', detail: 'one inspector per hybrid: already built? wiring real? worth it?' },
  ],
}

const S = '/tmp/claude-0/s/384849942045/scratchpad'
const GROUND = keys => `Ground truth, read in this order (token thrift matters: read what is named, in line ranges, no more):
1. ${S}/house-hybrid-and-joints.txt (40 KB, all of it): Max's OWN rule for what a hybrid is (never an average or a copy: the GOAL of one parent and the HARDEST LIMIT of the other; kept only while expressed; a failed cross stays on file), every joint that ALREADY exists between his repos (do not re-propose those), and the pairs with no joint.
2. ${S}/digest.md has one "## <key>:" section per block (grep -n '^## ' to see the 21 keys and line numbers). Read these sections for your angle: ${keys}. Skim the HYBRID SEEDS lines of the others only (grep -n -A12 'HYBRID SEEDS').
3. For each block you wire to: its full card ${S}/cards/<key>.json (exact commands, paths, JSON shapes), then the real file under /home/user/<repo> to confirm the one interface you use. Never open GithubMaster/workshop/archived/.
Read-only: change nothing, commit nothing, install nothing.
Skills: Max licensed his skill library. Read /home/user/brain/skill-library/cross-breed/SKILL.md and take each cross's operator from it. Find others with \`python3 /home/user/brain/skill-library/librarian/find.py WORDS\` and read and follow the SKILL.md it prints when it fits your angle. Name each skill you really used.`

const PROPOSAL = {
  type: 'object',
  properties: {
    title: { type: 'string', description: 'house grammar: "<child name> = <parent A> x <parent B>[ x <parent C>...] [<operator>]"' },
    kind: { type: 'string', enum: ['cross', 'structure', 'successor'] },
    parents: { type: 'array', items: { type: 'string' } },
    operator: { type: 'string' },
    goal_taken_from: { type: 'string' },
    hardest_limit_taken_from: { type: 'string' },
    clash: { type: 'array', items: { type: 'string' }, description: 'invariants the parents disagree on, and how the child settles each' },
    what_it_does: { type: 'string', description: 'what a session or Max can do after it exists that they cannot today, with the command they would type' },
    data_flow: { type: 'array', items: { type: 'string' }, description: 'each hop: exact existing interface (command/file/function, with path) -> what crosses -> exact receiving interface' },
    new_code: { type: 'array', items: { type: 'string' }, description: 'each new or changed file with repo path and rough size; smallest slice first' },
    vigor_metric: { type: 'string', description: 'one higher-is-better number measurable today for parent A alone, parent B alone and the child, with the command' },
    expression_site: { type: 'string', description: 'where it would do real work first' },
    why_not_average_or_copy: { type: 'string' },
    risks: { type: 'array', items: { type: 'string' } },
    skills_used: { type: 'array', items: { type: 'string' } },
  },
  required: ['title', 'kind', 'parents', 'operator', 'goal_taken_from', 'hardest_limit_taken_from', 'clash', 'what_it_does', 'data_flow', 'new_code', 'vigor_metric', 'expression_site', 'why_not_average_or_copy', 'risks', 'skills_used'],
}
const PROPOSALS = { type: 'object', properties: { proposals: { type: 'array', items: PROPOSAL } }, required: ['proposals'] }

const ANGLES = [
  { key: 'return-paths', keys: 'existing-cross-links, deck-core, ember, assay, skill-maestro-and-library, gap-3, gap-5',
    p: `RETURN PATHS AND ONE EVIDENCE SPINE. Joints today are one-directional (Deck reaches out, GithubMaster installs in); ember, assay and skill-maestro are islands; seven tools keep separate receipts (GHM usage.txt, Deck usage.txt and book.chain.jsonl, forge results.jsonl, ember runs.jsonl, autotrade.2 chains, maestro ledger, assay breaks.tsv). Propose crosses where an island's ledger or verdict flows BACK and changes what the hub does next, or where one tool's proof machinery (prereg book, noise floor, plants, falsification, assay laws, autotrade checks) judges another tool's claims.` },
  { key: 'organism', keys: 'gap-4, deck-core, deck-lace-x-andon, ember, skill-maestro-and-library, assay, gap-5, ghm-loadout',
    p: `LARGER FUNCTIONAL STRUCTURES. Not pairs: a structure of 4 or more blocks with a named anatomy, each block one organ, the whole doing one job no part can (for example: a loose wish goes in; a proven, recorded, learned-from change comes out). Give the full loop hop by hop with real interfaces and the smallest slice that runs end to end without an API key. Building material: GHM's six workflow scripts and idea forge (gap-4), Deck flows/strings/triggers/sys, ember's ladder, maestro, assay, the brace book.` },
  { key: 'mechanical-breeder', keys: 'gap-1, gap-2, existing-cross-links, forge, ember, assay, deck-core',
    p: `MECHANICAL BREEDING. Do not invent by taste: RUN the breeding tools and let them propose. Run \`python3 /home/user/brain/skill-library/cross-breed/skill_soup.py\` over the block names; breed_plan.choose_operator for the kind; write each repo as a {name, provides, requires, invariants} dict (from the cards) and run chimera.chimerize on pairs and triples (python3 -c with sys.path on /home/user/brain/skill-library/chimera) to find the viable ones and their clashes. Read brain/brain/structures (gap-2) for generators you can re-aim at the tools. Report the two best children the tools produced, quoting the tool output that named them.` },
  { key: 'opposite-souls', keys: 'forge, ember, ghm-loadout, deck-lace-x-andon, assay, autotrade2',
    p: `OPPOSITE SOULS. Forge and GithubMaster say NO (refuse, trim, guard); Ember says YES-AND (offers, garden, never blocks); Deck does bookkeeping by code; Assay learns laws from history; autotrade.2 falsifies first. Cross the tools whose souls CLASH hardest and make the clash the engine (the goal of the YES tool under the hardest limit of the NO tool, or the reverse).` },
  { key: 'successor', keys: 'gap-1, brain-children-ideas, brain-memory, deck-lab, ember, gap-4, skill-maestro-and-library',
    p: `PROTOTYPE FOR SOMETHING BETTER. Max said: use things "as inspiration and as a prototype for something better". Pick a block whose own notes say where it is weak (the hybrid record checks shape not truth, allows no repo x repo cross, and is overdue STERILE by its own rule; three unbridged "fractal" things; three separate skill finders; ember's garden vs deck-lab's 224-idea ledger vs GHM's idea forge; nine child brains with one receipt each; the killed primordial soup) and design its successor by giving it another block's strongest organ.` },
  { key: 'texts-and-library', keys: 'slop-protocols, slop-piles, gap-6, gap-2, skill-maestro-and-library, ember',
    p: `TEXTS AND THE LIBRARY AS BUILDING MATERIAL. (a) Prompts, protocols and harnesses lying around: SLOPprotocols cross-bench protocol, missions and hooklab; brain/saved_prompts/templates; protocols/harnesses; SLOPOG's state-packet system and cross-pollination network; the 7 self-improving harnesses in brain/harnesses. Propose a hybrid where such a TEXT becomes a running stage (a Deck flow, a ghm chain, an ember piece, a forge check). (b) The 4,736-skill library as a genome: run the librarian at least 15 times with unusual words (ecology, immune, swarm, tournament, markets, music, law) and read at least 6 SKILL.md you did not know; propose a hybrid where the library is bred, raced, pruned or composed by the other tools, or where a strange skill's algorithm becomes a new organ of Deck/Forge/Ember/Assay. One proposal of each sort.` },
  { key: 'max-first', keys: 'deck-core, ghm-loadout, ghm-workshop-apps, gap-6, brain-memory',
    p: `MAX FIRST. Max is a beginner at the terminal who decides by menu, hates being the one who remembers what is left, and pays per token (a weekly limit just stopped this very session for two days). Read the Max-facing skills via the librarian (decision-menu, max-inbox, open-steps-sweep, finish-everything, leave-ready), Deck's Max side (board, queue, approve, momentum), GHM's buttons/compile/console/serve and obsidian.inbox. Propose hybrids that remove the most of MAX'S repeated work or waiting per week, or the most tokens per week; each must name the weekly act or cost it removes.` },
]

phase('Propose')
const raw = (await parallel(ANGLES.map(a => () =>
  agent(`You design hybrids of Max's own tools. He loves making hybrids; he asked Claude to consider which hybrids or larger functional structures are worth building out of what they have made together, using the blocks "as building blocks mostly but also as inspiration and as a prototype for something better".\n\n${GROUND(a.keys)}\n\nYOUR ANGLE (stay in it; six other designers cover other angles and cannot see you):\n${a.p}\n\nReturn exactly TWO proposals, your best two, different from each other. Each must obey Max's hybrid rule, wire only to interfaces you confirmed in real files, name a vigor number measurable today, and be buildable as a first slice in one session in a Linux cloud container with no API key and none of Max's PC state (standard-library Python, the target repo's own conventions). Prefer a bold proposal you can defend over a safe one that only adds a config file.`,
    { label: 'propose:' + a.key, phase: 'Propose', schema: PROPOSALS })
    .then(r => r ? r.proposals.map((p, i) => ({ ...p, angle: a.key, pid: a.key + '-' + (i + 1) })) : null)
))).filter(Boolean).flat()
log(raw.length + ' raw proposals from ' + ANGLES.length + ' angles')
if (!raw.length) return { error: 'no proposals', verified: [] }

phase('Merge')
const MERGED = { type: 'object', properties: { items: { type: 'array', items: { type: 'object', properties: {
  id: { type: 'string', description: 'H1, H2, ...' },
  pids: { type: 'array', items: { type: 'string' } },
  best_pid: { type: 'string', description: 'the raw proposal that states it most fully' },
  grafts: { type: 'string', description: 'what the other merged proposals add that best_pid lacks; empty if single' },
}, required: ['id', 'pids', 'best_pid', 'grafts'] } } }, required: ['items'] }
const brief = raw.map(p => `### ${p.pid}\n${p.title}\nkind: ${p.kind}\ndoes: ${p.what_it_does}\nflow: ${p.data_flow.join(' || ')}`).join('\n\n')
const merged = await agent(`Below are ${raw.length} hybrid proposals from seven designers who could not see each other. Group the ones that are the SAME child (same parents joined at the same interface for the same job) into one item; keep different children apart even when they share a parent. Every pid must appear in exactly one item. Open no files.\n\n${brief}`, { label: 'merge', phase: 'Merge', schema: MERGED, effort: 'low' })
const byPid = Object.fromEntries(raw.map(p => [p.pid, p]))
let items = ((merged && merged.items) || []).filter(it => byPid[it.best_pid]).map(it => ({ ...it, p: byPid[it.best_pid] }))
const covered = new Set(items.flatMap(it => it.pids))
raw.filter(p => !covered.has(p.pid)).forEach(p => items.push({ id: 'H' + (items.length + 1), pids: [p.pid], best_pid: p.pid, grafts: '', p }))
log(items.length + ' distinct hybrids after merge')

phase('Verify')
const full = it => `${it.id}: ${it.p.title}\nkind: ${it.p.kind}; parents: ${it.p.parents.join(', ')}; operator: ${it.p.operator}\ngoal from: ${it.p.goal_taken_from}\nhardest limit from: ${it.p.hardest_limit_taken_from}\nclash: ${it.p.clash.join(' | ')}\nwhat it does: ${it.p.what_it_does}\ndata flow:\n- ${it.p.data_flow.join('\n- ')}\nnew code:\n- ${it.p.new_code.join('\n- ')}\nvigor metric: ${it.p.vigor_metric}\nexpression site: ${it.p.expression_site}\nwhy not average/copy: ${it.p.why_not_average_or_copy}\nrisks: ${it.p.risks.join(' | ')}\ngrafts from sibling proposals: ${it.grafts}`
const VERDICT = { type: 'object', properties: {
  already_built: { type: 'string', enum: ['no', 'partly', 'yes'] },
  already_built_evidence: { type: 'array', items: { type: 'string' } },
  what_is_left_new: { type: 'string' },
  interfaces_checked: { type: 'array', items: { type: 'object', properties: { claim: { type: 'string' }, verdict: { type: 'string', enum: ['real', 'wrong', 'not-found'] }, evidence: { type: 'string' } }, required: ['claim', 'verdict', 'evidence'] } },
  repo_rules_broken: { type: 'array', items: { type: 'string' } },
  feasibility: { type: 'integer', description: '0-10: a first slice can be built and tested in one session in this Linux container, no API key, no PC state' },
  smallest_slice: { type: 'string', description: 'the smallest end-to-end slice that runs here, with files to add and the test that proves it' },
  corrections: { type: 'string', description: 'what a builder must change in the proposal for it to be true' },
  average_or_copy: { type: 'boolean', description: 'true if it is really an average, a copy, a config file or a wrapper with no new behaviour (MIMICRY)' },
  vigor_measurable: { type: 'boolean' },
  symbiosis: { type: 'string', enum: ['mutualism', 'commensalism', 'parasitism', 'unclear'] },
  value: { type: 'integer', description: '0-10: how much it changes what Max or his sessions can do per week, net of running cost' },
  boldness: { type: 'integer', description: '0-10: a genuinely new functional structure (10) vs glue (2)' },
  strongest_objection: { type: 'string' },
}, required: ['already_built', 'already_built_evidence', 'what_is_left_new', 'interfaces_checked', 'repo_rules_broken', 'feasibility', 'smallest_slice', 'corrections', 'average_or_copy', 'vigor_measurable', 'symbiosis', 'value', 'boldness', 'strongest_objection'] }

const verified = (await pipeline(items, it =>
  agent(`You are the skeptical inspector of ONE proposed hybrid of Max's tools. Default to doubt. Read-only: change nothing. Three jobs, in order:
1. ALREADY BUILT? Read ${S}/house-hybrid-and-joints.txt lines 67-131 (joints that exist), then grep the real repos under /home/user (never GithubMaster/workshop/archived) for the behaviour claimed as new. Say yes or partly if something close exists.
2. WIRING. Open the real file for every interface in the data flow and mark it real / wrong / not-found with file:line; run cheap read-only commands (--help, list, selftest) where they settle it. Read the target repo's laws (forge/LAWS.md, ember/LAWS.md, GithubMaster/CONSTITUTION.md and CLAUDE.md "Sessions cannot edit config/checks.txt", assay native.REJECTED, each CLAUDE.md) and name any rule the build would break. State the smallest end-to-end slice buildable and testable here today.
3. WORTH, by Max's own hybrid rule (${S}/house-hybrid-and-joints.txt lines 1-23: never an average or copy; KEEP only if the child beats BOTH parents on a number; MIMICRY = looks like a hybrid, behaves like one parent): is it a wrapper? can the vigor number really be measured for both parents and the child? who gains? what does Max, who pays per token and decides by menu, get per week?

${full(it)}`, { label: 'verify:' + it.id, phase: 'Verify', schema: VERDICT })
    .then(v => ({ id: it.id, pids: it.pids, grafts: it.grafts, proposal: it.p, verdict: v })))).filter(Boolean)
log(verified.length + '/' + items.length + ' verified')
return { verified, rawCount: raw.length, unmerged: raw.filter(p => !verified.find(v => v.pids.includes(p.pid))).map(p => p.pid) }
