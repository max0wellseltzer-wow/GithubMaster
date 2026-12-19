export const meta = {
  name: 'build-hybrids',
  description: 'Build three inspected hybrids (teeth, quarry, answerback) on the session branches, review each adversarially, fix what the review confirms',
  phases: [
    { title: 'Build', detail: 'forge teeth -> ember teeth -> ember quarry in a chain; answerback beside it' },
    { title: 'Review', detail: 'one adversarial reviewer per build, runs the code' },
    { title: 'Fix', detail: 'apply confirmed findings, rerun the tests' },
  ],
}
const S = '/tmp/claude-0/s/384849942045/scratchpad'
const RULES = `Rules for every builder:
- The proposal and the inspector's verdict are in the brief file named below (JSON: proposal, verdict.interfaces_checked, verdict.repo_rules_broken, verdict.smallest_slice, verdict.corrections, verdict.strongest_objection). Read ALL of it first. The inspector's CORRECTIONS and RULES are binding: build the corrected slice, not the original proposal.
- Standard-library Python 3.11+, the target repo's own conventions (read its CLAUDE.md, LAWS.md / CONSTITUTION.md and the neighbouring code first). Plain words in output and docs; no em dashes.
- Tests first where you can: write the test, see it fail, then make it pass. No test skipped or weakened to get green. No API key, no network, no model call in tests.
- Honest numbers only: any number you write in docs or a commit message must come from a command you ran in this session; report both sides (what the child flags right AND what it flags wrong). Never write KEEP; write what was measured and what is still not measured.
- Stay in the named repo and the named files' neighbourhood. Do not touch other repos, do not edit config/checks.txt or twins-allowed.txt in GithubMaster, never open GithubMaster/workshop/archived.
- You are on branch claude/admiring-thompson-fcq9kv, already checked out. Commit there when the repo's own finishing checks pass (one or two commits, message says what and why, ending with exactly these two trailer lines:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
). Do NOT push, do NOT open a pull request, write no model name anywhere else.
- Return: files changed, the exact finishing commands you ran with their last output lines, the measured numbers, and anything owed or not done.`
const OUT = { type: 'object', properties: {
  commits: { type: 'array', items: { type: 'string' } },
  files: { type: 'array', items: { type: 'string' } },
  checks_run: { type: 'array', items: { type: 'object', properties: { cmd: { type: 'string' }, last_lines: { type: 'string' }, ok: { type: 'boolean' } }, required: ['cmd', 'last_lines', 'ok'] } },
  measured: { type: 'array', items: { type: 'string' } },
  how_to_use: { type: 'string', description: 'the two or three commands a person types, with one real output line each' },
  owed: { type: 'array', items: { type: 'string' } },
}, required: ['commits', 'files', 'checks_run', 'measured', 'how_to_use', 'owed'] }

const B = {
  forgeTeeth: `BUILD 1 of the teeth hybrid, in /home/user/forge only. Brief: ${S}/brief-H7.json.
Build \`forge teeth\`: the strength of ANY check command on ANY folder, by Forge's own planted-bug operators (forge/proof.py Sites/Apply), where today \`forge mutate\` can only judge Forge's own pieces.
\`python3 -m forge teeth <folder> --check "<cmd>" [--files a.py b.py] [--cap N] [--json]\`:
- work in a temp copy of the folder (skip .git, .ember, .forge, __pycache__); the live folder's bytes must be identical afterwards;
- refuse with a plain line when the check is red on the unmutated copy;
- a sanity plant first: a guaranteed-fatal change to a target file must turn the check red, otherwise print "not measured" with the reason (project imported from elsewhere) instead of a score;
- sample sites by a fixed stride up to the cap (deterministic: two runs give identical JSON; no clock, no random); a non-zero exit or a timeout is a kill; cap by count only;
- output: planted, killed, teeth (killed/planted), sites (total found), floor (read from forge/prove.py MUTATE_FLOOR), survivors [{file, line, kind, text}], and a plain "too few sites to judge" when sites are under a small stated minimum;
- CLI subparser beside \`mutate\`, one README row (Forge's surface/docs proofs must stay green), tests in tests/test_teeth.py (weak check scores low, strong check 1.0, live bytes unchanged, red baseline refused, deterministic).
Finish: \`python3 -m unittest discover -s tests -q\`, \`python3 -m forge selftest\`, \`python3 -m forge prove\` all green. Then MEASURE and report: run forge teeth over each exam in /home/user/ember/exams/*/ (fixture + reference copied together into a scratch folder under ${S}/teeth-run/, with the exam's visible \`check\` from exam.toml) and return the table exam / sites / planted / killed / teeth.`,
  emberTeeth: prev => `BUILD 2 of the teeth hybrid, in /home/user/ember only. Brief: ${S}/brief-H7.json. Forge's side is already built and committed in /home/user/forge (\`python3 -m forge teeth <folder> --check "<cmd>" --files ... --cap N --json\`); its builder reported:\n${JSON.stringify(prev && { how_to_use: prev.how_to_use, measured: prev.measured }).slice(0, 3000)}\nRun \`python3 -m forge teeth --help\` from /home/user/forge to see the real interface before wiring.
Build Ember's consumer, LABEL ONLY (no change to what autopilot answers, no gate; the hybrid lands at the periphery):
- ember/teeth.py: find a Forge checkout (env FORGE_HOME, else a forge folder beside the Ember checkout), call it with -B, parse the JSON, return None when Forge is absent (Ember then behaves exactly as before, and says "teeth: not measured (no Forge checkout)").
- \`ember keeper <exam.toml>\` prints one extra line with the VISIBLE check's teeth, gauged inside keeper's trial() on fixture + reference BEFORE the hidden tests are copied in (the temp folder is deleted there; see the brief's corrections 5, 7, 8).
- \`ember run "<ask>" --check "<cmd>"\`: when the check passes, the result row in .ember/runs.jsonl gains a teeth field and the result line says the count in plain words (for example: RIGHT, check caught 13 of 60 planted bugs). It never changes RIGHT to WRONG and never refuses (Ember law 1); keep the law-1 holder comment in ladder.py; no clock (law 3); offers at most 400 characters (law 2).
- State in the docs, in one plain paragraph in docs/03-ladder.md, what teeth is and is not: a property of the check and the code, not of the answer; a right and a wrong answer to one task get the same number. Add the measured per-exam table from a command you ran.
- tests/test_teeth.py with tests/fake_claude.py (EMBER_CLAUDE) writing a green answer under a weak check; a test that Ember without Forge behaves as before.
Finish: \`python3 -m unittest discover -s tests -q\` and \`python3 -m ember selftest\` green.`,
  emberQuarry: prev => `BUILD the quarry hybrid, in /home/user/ember only. Brief: ${S}/brief-H4.json. Ember's teeth consumer is already built and committed (ember/teeth.py; its builder reported: ${JSON.stringify(prev && prev.how_to_use).slice(0, 1500)}).
Build \`python3 -m ember quarry <repo> [--limit N] [--src PREFIX] [--out DIR]\`: mine a git repo's own history into exams. No exam is written by hand; each must earn its place by proof.
- mine(): commits (no merges) that add or modify test files (tests/test_*.py or test_*.py) together with source files; deterministic order.
- cast(): the parent tree as fixture (git archive C^), the commit's test files as the hidden test and the visible check, the commit's other changed files (including non-test files under tests/) as reference/, exam.toml in the shape ember.bench.load_exam reads (see exams/calc/exam.toml), the ask = commit subject and body with trailers (Co-Authored-By, Claude-Session, Signed-off-by) stripped.
- prove(): ember.bench.keeper's rule on each cast (fixture must fail the hidden test; fixture + reference must pass check and hidden test), each in a subprocess with a timeout so one slow commit cannot hang the run. NOT fair commits stay in the index with their fault, and get NO runnable exam.toml (Ember law 12: no exam is raced unless proven fair).
- each fair exam also gets the visible check's teeth from ember/teeth.py when Forge is found (this is where the two hybrids compose: an exam bank with known check strength).
- isolation: the exam must not let a raced session write to the real DECK_HOME or HOME. Put the redirect in a small runner file inside the exam, not a shell prefix (must also work on Windows), and say in the docs which files of the mined repo are stripped or kept.
- index: one JSON line per commit {repo, commit, parent, ask, tests, src, fair, fault, teeth, platform}. Default --out is OUTSIDE the ember repo (the mined repo may be private and ember is public): under the mined repo's own .ember/quarry/ . Nothing about a mined repo is committed to ember. No timestamps in what it writes (law 3).
- tests/test_quarry.py: a throwaway git repo with three commits (a fair one, one whose new test already passes at the parent, one whose reference fails): assert three index rows in fixed order, fair true/false/false with fault text kept, only the fair row has a runnable exam.toml, bench.keeper on it returns 0, and a keyless bench.race through EMBER_CLAUDE (reuse the tests/fake_claude.py pattern) writes results rows.
- README layout row + a short docs page (docs/05-quarry.md): what it is, the commands, the measured counts, and the open question stated plainly: whether any mined exam is BELOW the ceiling (the cheapest model fails it at least once) is NOT measured and needs paid runs; the first paid step is one bare:haiku pass per fair exam, not a 30-run race.
Finish: \`python3 -m unittest discover -s tests -q\` and \`python3 -m ember selftest\` green. Then MEASURE: \`python3 -m ember quarry /home/user/deck --limit 20 --out ${S}/quarry-deck\` and \`python3 -m ember quarry /home/user/forge --limit 20 --out ${S}/quarry-forge\` (give each a generous overall time bound; if a run is slow, lower --limit and say so) and report fair / NOT fair counts with fault kinds, and the teeth of the fair ones.`,
  answerback: `BUILD the answerback hybrid, in /home/user/GithubMaster only. Brief: ${S}/brief-H13.json. Read workshop/vaults/sessions/README.md, SWEEP.md and collect.py first, and workshop/build/README.md if you add anything ghm runs (you should not need to).
Build workshop/vaults/sessions/asks.py (standard library, imports load/parse/pr_refs/pr_states from collect.py, copies nothing):
- \`asks.py menu [-n 7]\`: the top Waits-on-Max bullets rendered BY CODE as a decision menu in the shape /home/user/brain/skill-library/decision-menu/menu_lint.py accepts (load menu_lint by path from a located brain checkout: env BRAIN_HOME, else a brain folder beside GithubMaster; when absent print one line saying the lint was skipped). Each item: what it means, what Max does, NOW or LATER, the default, and its KIND: "anywhere" (any session can act on the answer) or "origin session only" (the act needs state that lives only in the asking session: a stash, uncommitted files, a cloud folder; use SESSION-META.tsv and the bullet's own words), and for that kind print the session link Max must answer in instead of pretending a fresh session can do it. Ends with ONE reply line. Define the reply grammar so it cannot collide with tokens already inside bullets (such as "01 yes").
- \`asks.py answer "<the line Max typed>" --transcript PATH\`: accept only when the line equals a whole short message typed by the user in that transcript (not a substring, not a tool result, not a skill body, not a system-made prompt); refuse with a plain line when no transcript is given or found, never skip. Say in the README that this stops accidents, not forgery. Append rows key / answer / by / at / via to workshop/vaults/sessions/ANSWERS.tsv (header committed; add a merge=union line for it in .gitattributes beside the existing ones).
- collect.py: read ANSWERS.tsv like PR-STATE.tsv; answered bullets leave "Waits on Max" for new groups ("Max answered: a session can do it now", "Dropped by Max", "Max says done"); an answer of "later" moves nothing. Irreversible answers (discard, delete, remove, drop) are shown to the acting session as "Max answered on DATE in session S: re-confirm with Max before the act" (CONSTITUTION article 12). No card file is ever edited by this.
- \`asks.py --selftest\` on a 7-bullet fixture in a temp folder proves: (1) the menu gets verdict PASS from menu_lint.lint (when brain is found); (2) after one reply line, collect.build moves the answered bullets with zero card bytes changed; (3) the menu's byte size beside UNDONE.md's; (4) a reply line planted only in a tool result or skill body of a fixture transcript is refused and the same line as a whole typed message is accepted; (5) an origin-session-only item is never listed as doable by a fresh session.
- README.md table row and SWEEP.md: the sweep ends with \`asks.py menu\`.
- No Deck push/pull in this slice (say it is owed).
Finish: \`python -B workshop/vaults/sessions/asks.py --selftest\`, \`python -B workshop/vaults/sessions/collect.py --selftest\`, every command in config/checks.txt exits 0 (read the file; do not edit it), \`python -B workshop/bench/checkupGHM.py\` (the inspector saw 1 fault in this container BEFORE any change: "no pre-commit in .git/hooks"; report the baseline and your result honestly, do not change git config to hide it), and \`python -B workshop/bench/surfaceGHM.py\` if you touched anything ghm runs. Then MEASURE on the real vault: \`asks.py menu\` on the real UNDONE.md: how many Waits-on-Max bullets, how many are "anywhere" and how many "origin session only", menu bytes against UNDONE.md bytes. Do NOT write any real answer row: ANSWERS.tsv ships with its header only.`,
}

phase('Build')
const [chainA, ab] = await parallel([
  async () => {
    const f = await agent(RULES + '\n\n' + B.forgeTeeth, { label: 'build:forge-teeth', phase: 'Build', schema: OUT })
    if (!f) return { forge: null }
    const e = await agent(RULES + '\n\n' + B.emberTeeth(f), { label: 'build:ember-teeth', phase: 'Build', schema: OUT })
    const q = await agent(RULES + '\n\n' + B.emberQuarry(e), { label: 'build:ember-quarry', phase: 'Build', schema: OUT })
    return { forge: f, emberTeeth: e, quarry: q }
  },
  () => agent(RULES + '\n\n' + B.answerback, { label: 'build:answerback', phase: 'Build', schema: OUT }),
])
const builds = [
  { key: 'forge-teeth', repo: '/home/user/forge', brief: 'brief-H7.json', r: chainA && chainA.forge },
  { key: 'ember-teeth-and-quarry', repo: '/home/user/ember', brief: 'brief-H7.json and brief-H4.json', r: chainA && (chainA.quarry || chainA.emberTeeth), r2: chainA && chainA.emberTeeth },
  { key: 'answerback', repo: '/home/user/GithubMaster', brief: 'brief-H13.json', r: ab },
].filter(b => b.r)
log(builds.length + ' builds to review: ' + builds.map(b => b.key).join(', '))

const FIND = { type: 'object', properties: { findings: { type: 'array', items: { type: 'object', properties: {
  severity: { type: 'string', enum: ['breaks', 'wrong-claim', 'rule', 'minor'] },
  file_line: { type: 'string' }, what: { type: 'string' }, repro: { type: 'string', description: 'the command you ran and what it printed, or the lines you read' }, fix: { type: 'string' } },
  required: ['severity', 'file_line', 'what', 'repro', 'fix'] } },
  tests_rerun: { type: 'string', description: 'the finishing commands you re-ran and their last lines' } }, required: ['findings', 'tests_rerun'] }

const done = await pipeline(builds,
  b => agent(`Adversarial reviewer of one freshly built hybrid. Repo: ${b.repo}, branch claude/admiring-thompson-fcq9kv; see the new commits with \`git -C ${b.repo} log --oneline -6\` and \`git -C ${b.repo} diff <default-branch-tip>...HEAD\` (origin/main, or origin/master for GithubMaster). The brief it was built from: ${S}/${b.brief} (the inspector's corrections and rules were binding). The builder reported: ${JSON.stringify({ how: b.r.how_to_use, measured: b.r.measured, owed: b.r.owed, extra: b.r2 && b.r2.measured }).slice(0, 5000)}
Your job is to BREAK it, by running it: odd inputs (empty folder, folder with no .py, check command that hangs or is red, a repo with no test commits, paths with spaces, a missing sibling checkout, a reply line with collisions), a second run for determinism, the live tree's bytes before and after, and every number in its docs and commit message re-measured by you. Check each binding correction in the brief was really honoured, each repo law still holds (read LAWS.md / CONSTITUTION.md / CLAUDE.md), no test was weakened, nothing private from another repo was committed, and that the docs claim nothing a command does not show. Re-run the repo's finishing checks. Change NOTHING (work on copies under ${S}/review-${b.key}/). Report only findings you reproduced; severity "breaks" = wrong behaviour or red test, "wrong-claim" = a stated number or sentence that is not true, "rule" = a repo law or binding correction broken, "minor" = worth one line.`,
    { label: 'review:' + b.key, phase: 'Review', schema: FIND }),
  (rev, b) => {
    const real = ((rev && rev.findings) || []).filter(f => f.severity !== 'minor')
    if (!real.length) return { key: b.key, build: b.r, build2: b.r2, review: rev, fix: null }
    return agent(RULES.replace(/- The proposal[^\n]*\n/, '') + `\n\nFIX PASS in ${b.repo} (branch claude/admiring-thompson-fcq9kv, the hybrid is already committed there). A reviewer who ran the code reported the findings below. For each: reproduce it first; if it is real, fix it properly (with a test that would have caught it) and if it is not, say why with the command that shows it. Correct any doc or number that is not true. Then re-run every finishing check of the repo and commit the fixes as one new commit (same trailer rule, no push, no amend).\n\nFINDINGS:\n${JSON.stringify(real, null, 1)}`,
      { label: 'fix:' + b.key, phase: 'Fix', schema: OUT })
      .then(fx => ({ key: b.key, build: b.r, build2: b.r2, review: rev, fix: fx }))
  })
return { done: done.filter(Boolean), built: builds.map(b => b.key), chainA_missing: !chainA || !chainA.forge, answerback_missing: !ab }
