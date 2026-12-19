export const meta = {
  name: 'map-building-blocks',
  description: 'Read every repo Max and Claude have built and return one structured card per building block, plus existing cross-links and hybridization skills',
  phases: [
    { title: 'Read blocks', detail: 'one reader per building block, structured card out' },
    { title: 'Gaps', detail: 'completeness critic over the cards, then fill what it names' },
  ],
}

const CARD = {
  type: 'object',
  properties: {
    name: { type: 'string' },
    one_line: { type: 'string', description: 'what it is, in one plain sentence' },
    soul: { type: 'string', description: 'its core stance or design principle, one sentence' },
    capabilities: { type: 'array', items: { type: 'string' }, description: 'each distinct thing it can do, concrete, with the command or file that does it' },
    interfaces: { type: 'array', items: { type: 'object', properties: {
      how: { type: 'string', description: 'exact command, function, hook event, file path or MCP tool' },
      takes: { type: 'string' }, gives: { type: 'string' } }, required: ['how', 'takes', 'gives'] } },
    data_it_writes: { type: 'array', items: { type: 'string' }, description: 'files/logs/ledgers it produces, with path and shape' },
    data_it_could_use: { type: 'array', items: { type: 'string' }, description: 'signals it lacks today that another tool might supply' },
    measured_evidence: { type: 'array', items: { type: 'string' }, description: 'numbers it has proven, with the file that holds them' },
    gaps_or_owed: { type: 'array', items: { type: 'string' }, description: 'what its own notes/handoffs/roadmap say is missing, weak or owed' },
    links_to_other_blocks: { type: 'array', items: { type: 'string' }, description: 'where it ALREADY calls, imports, reads or mentions another of Max\'s repos (file:line)' },
    hybrid_seeds: { type: 'array', items: { type: 'string' }, description: 'places you noticed where this block would join naturally with another, and why' },
    key_files: { type: 'array', items: { type: 'string' } },
    not_read: { type: 'array', items: { type: 'string' }, description: 'what you did not open, so nobody assumes it was covered' },
  },
  required: ['name', 'one_line', 'capabilities', 'interfaces', 'data_it_writes', 'gaps_or_owed', 'links_to_other_blocks', 'hybrid_seeds', 'key_files', 'not_read'],
}

const COMMON = `You are mapping ONE building block for a later design step that will invent hybrids of Max's tools
(the repos under /home/user: deck, deck-lab, assay, ember, forge, skill-maestro, GithubMaster, brain, autotrade.2,
SLOPprotocols, SLOPOG, SLOPGITREPOS_andOtherpeoplesFormats). Read-only: change nothing, commit nothing, install nothing.
Find before you open: use grep/find, READMEs, and (from /home/user/deck) \`python -m deck x find WORDS --in DIR\`,
\`python -m deck x outline FILE\`, \`python -m deck x map DIR\`. Read line ranges, never a big file whole. Never open
GithubMaster/workshop/archived/. Report only what a line you read or a command you ran shows; put anything you did not
open under not_read. Interfaces must be exact (real command names, real file paths, real JSON/TSV shapes) because a
builder will wire to them without re-reading. Be dense and concrete: 8-20 capabilities, 6-15 interfaces.
Your block: `

const BLOCKS = [
  { key: 'deck-core', p: `/home/user/deck, the control panel. Cover: brief, strings, focus/hold, flows and flow tune, notes/recall/log/handoff, triggers, momentum, sessions, the MCP server and deck_tool door, config, the state store (where and what shape). Start at README.md, docs/CONTRACT.md, deck/base/jobs.py.` },
  { key: 'deck-lace-x-andon', p: `/home/user/deck, the parts beyond the basic panel: lace (docs/LACE.md: braces, uptake, census), the x commands (find/outline/show/map), andon/protect/circuit/quorum/quarantine, heavy-job lock, rent (deck.see.rent), native C++/Rust parts, the "cross-bred commands", harness notes (docs/HARNESS.md). Use deck/base/jobs.py to list every job and command, then open the ones not obviously basic.` },
  { key: 'deck-lab', p: `/home/user/deck-lab: docs/IDEAS.md (every idea list and which were built vs not), docs/ROADMAP.md, docs/STRATAGEMS.md, docs/NEURAL-LACE-BRACE.md, and bench/ (each bench: what it measures, how it runs, its result). The unbuilt ideas and the stratagem method matter most: list them precisely in gaps_or_owed and hybrid_seeds.` },
  { key: 'assay', p: `/home/user/assay: how laws are mined from git history, the law families, laws.json shape, check/judge_file gate, breaks.tsv, native.REJECTED (ideas thrown out, list them), plants.py, evidence.py, the plugin and the assay-laws skill, newest docs/handoffs note (what is owed).` },
  { key: 'ember', p: `/home/user/ember: the 19 pieces and 7 stacks (name each with one clause), the idea garden (crossbreed, mutate, feed, love, name, cross between repos: exact commands and file shapes), mites (rule shape, breeding, hardening), lanes, the cost ladder \`ember do\`/\`ember run\` and autopilot, presets and the preset race (lean-bone), rank.py, MIRROR.md, LAWS.md, docs/03-ladder.md numbers.` },
  { key: 'forge', p: `/home/user/forge: the 25 pieces and 6 stacks (name each with one clause), piece file shape (PIECE dict, handle), the one hook, forge prove (7 proofs), mutate, harmony, learn, usage/week meters, doctor, lock file shape, LAWS.md, graph_fresh, catalog.` },
  { key: 'skill-maestro-and-library', p: `/home/user/skill-maestro (maestro.py: triage SKIP/QUICK/FULL, score, cards, prove picks, ledger, doctor; exact commands and ledger shape) AND /home/user/brain/skill-library (librarian/find.py, how the index is built, counts, the [found] skills in skills-extras) AND GithubMaster/shared/skill-maestro. Also run \`python3 /home/user/brain/skill-library/librarian/find.py WORDS\` for these word sets and report the top real hits with path and one line each under capabilities: "cross breed hybrid", "symbiosis couple components", "metaphor algorithm", "invent new tool from parts", "compose pipeline stages", "evolution selection tournament", "falsify prove claim receipt", "architecture larger structure system design". Then read cross-breed/SKILL.md and symbiosis/SKILL.md in full and put their operator lists and steps, verbatim-short, in capabilities.` },
  { key: 'ghm-loadout', p: `/home/user/GithubMaster loadout/ and the ghm command: read CONTRACT.md fully (it is the outside of the box), loadout/README.md and each kind's README (guards, checks, kits, stacks, presets, starts, skills, plugins), workshop/maps/PIECES.md (generated piece list: count per kind, name the notable ones), ghm chain/compile/clinic/console/serve. Also CONSTITUTION.md (the 18 rules, one clause each).` },
  { key: 'ghm-workshop-apps', p: `/home/user/GithubMaster workshop/ (NOT archived/): bench/ (checkupGHM.py, surfaceGHM.py, what the proofs prove), build/README.md (how a new piece is made), maps/DEEPER.md, vaults/, research/ and lab/ (list what experiments are there and their findings, one line each), plus apps/ (desktop, phone UI, VS Code, plugin), cloud-environment/, config/, and the newest merged work (git log -30 --stat summaries: obsidian.inbox, frugal, sure-quality preset, etc.).` },
  { key: 'brain-memory', p: `/home/user/brain: brain/MAP.md (every tool and its command), brain/CONTEXT.md, fractal-memory (fz.py, .fzm packs, README), repo-kit/setup_repo.py, saved_prompts/templates/INDEX.md, .claude/bin/batch_run.py, graph_fresh, newest brain/handoffs note. Use \`python3 fractal-memory/fz.py find fractal-memory/packs/brain-core.fzm WORDS\` then \`get KEY\`; never cat a .fzm.` },
  { key: 'brain-children-ideas', p: `/home/user/brain: the nine child brains brain_1..brain_9 (witness, forgetting, doubting, reflex, parasite, liar, bookmaker, quorum, hollow: what each is, how it runs, what was found), harnesses/ (the 7 downloaded self-improving agent harnesses and its README's lessons), brain/ideas/ (list every idea folder with one line; the primordial soup and why its run was killed in brain/_archive/2026-11-02_soup-killed/), brain/library/.` },
  { key: 'autotrade2', p: `/home/user/autotrade.2: the falsification-first method, src/autotrade packages (one clause each), config/imports.toml, data/records append-only chains (shape), the checks package ported from elsewhere, tools/filing_check.py, docs/60-plans/ACTIVE.md, newest handoff. Focus on the reusable machinery (prereg, falsification, record chains, filing), not the trading specifics.` },
  { key: 'slop-protocols', p: `/home/user/SLOPprotocols: the cross-bench protocol, missions 1-3, the hooklab, the probe scripts of agents K1 and H03, and the ~35 loose protocol/prompt text files (AI_OPERATING_PROTOCOLS etc.): list the distinct protocols and prompts with one line each and which look most reusable as a harness or as a stage in a larger structure.` },
  { key: 'slop-piles', p: `/home/user/SLOPOG and /home/user/SLOPGITREPOS_andOtherpeoplesFormats: these are large dumps. Do NOT read them through. Map them: top two directory levels with file counts and kinds (find | sed | sort | uniq -c), then sample by name for prompts, harnesses, protocols, agent frameworks and "cross pollination network" material; open at most ~25 promising small text files (head only). Report what kinds of reusable prompt/harness/protocol/format material lie there and exact paths of the 15 best.` },
  { key: 'existing-cross-links', p: `NOT one repo but the joints between them. Grep each of deck, deck-lab, assay, ember, forge, skill-maestro, GithubMaster (not workshop/archived), brain (not skill-library, not skills-extras), autotrade.2 for mentions of the OTHER repos' names and commands (deck, ghm, forge, ember, assay, maestro, fz.py/fractal, librarian, graphify, obsidian) in code and docs. Report under links_to_other_blocks every real joint that exists today (who calls whom, file:line, what flows across), under capabilities the hybrids that have ALREADY been built (so they are not proposed again), and under gaps_or_owed the pairs of blocks with NO joint at all. name = "existing-cross-links".` },
]

phase('Read blocks')
const cards = (await parallel(BLOCKS.map(b => () =>
  agent(COMMON + b.p, { label: 'read:' + b.key, phase: 'Read blocks', schema: CARD })
    .then(c => c ? { key: b.key, ...c } : null)
))).filter(Boolean)
log(cards.length + '/' + BLOCKS.length + ' block cards returned')
const missing = BLOCKS.filter(b => !cards.find(c => c.key === b.key)).map(b => b.key)
if (missing.length) log('NO CARD for: ' + missing.join(', '))

phase('Gaps')
const GAPS = { type: 'object', properties: { gaps: { type: 'array', items: { type: 'object', properties: {
  what: { type: 'string' }, where_to_look: { type: 'string' }, why_it_matters_for_hybrids: { type: 'string' } },
  required: ['what', 'where_to_look', 'why_it_matters_for_hybrids'] } } }, required: ['gaps'] }
const digest = cards.map(c => '## ' + c.key + ': ' + c.one_line + '\ncapabilities: ' + c.capabilities.length +
  ', interfaces: ' + c.interfaces.length + '\nnot_read: ' + c.not_read.join(' | ') + '\nkey_files: ' + c.key_files.slice(0, 12).join(', ')).join('\n\n')
const crit = await agent(`Completeness critic. Readers mapped Max's repos under /home/user into cards for a hybrid-design step. Below is a digest (name, counts, what each reader said it did NOT read). Look at the repos yourself (ls, READMEs, git log --stat -15 per repo; never GithubMaster/workshop/archived) and name at most 6 things a hybrid designer would badly miss: a whole subsystem no card covers, a recently built feature, a results file with measured numbers, a machine-readable log or ledger whose shape nobody recorded. Only real gaps, each with the exact path to read.\n\n` + digest, { label: 'critic', phase: 'Gaps', schema: GAPS })
const gaps = (crit && crit.gaps) || []
log(gaps.length + ' gaps named by the critic')
const fills = (await parallel(gaps.map((g, i) => () =>
  agent(COMMON + `a gap the first pass left: ${g.what}. Look at: ${g.where_to_look}. Why it matters: ${g.why_it_matters_for_hybrids}. name = "gap-${i + 1}: " + a short title.`,
    { label: 'fill:' + (i + 1), phase: 'Gaps', schema: CARD }).then(c => c ? { key: 'gap-' + (i + 1), ...c } : null)
))).filter(Boolean)

return { cards: cards.concat(fills), missing, gaps }
