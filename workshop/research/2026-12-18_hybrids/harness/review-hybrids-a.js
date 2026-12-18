export const meta = {
  name: 'review-hybrids-a',
  description: 'Adversarial review and fix of forge teeth and answerback; build the Deck sys joints for forge and ember',
  phases: [
    { title: 'Review', detail: 'one reviewer per build, runs the code on copies' },
    { title: 'Fix', detail: 'apply confirmed findings, rerun the checks, commit' },
    { title: 'Bus', detail: 'deck sys TOMLs for forge and ember' },
  ],
}
const S = '/tmp/claude-0/s/384849942045/scratchpad'
const TRAILER = `Commit on the current branch claude/admiring-thompson-fcq9kv (already checked out; never amend, never rebase), message says what and why and ends with exactly these two lines:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
Do NOT push and do NOT open or comment on a pull request. Write no model name anywhere else. Plain words, no em dashes. A long CPU job is running on this machine in /home/user/ember (a measurement): do not touch /home/user/ember's working tree, and keep your own CPU use modest (no parallel test fan-out).`
const FIND = { type: 'object', properties: { findings: { type: 'array', items: { type: 'object', properties: {
  severity: { type: 'string', enum: ['breaks', 'wrong-claim', 'rule', 'minor'] },
  file_line: { type: 'string' }, what: { type: 'string' }, repro: { type: 'string', description: 'the command you ran and what it printed, or the lines you read' }, fix: { type: 'string' } },
  required: ['severity', 'file_line', 'what', 'repro', 'fix'] } },
  tests_rerun: { type: 'string' } }, required: ['findings', 'tests_rerun'] }
const OUT = { type: 'object', properties: {
  commits: { type: 'array', items: { type: 'string' } }, files: { type: 'array', items: { type: 'string' } },
  per_finding: { type: 'array', items: { type: 'string' }, description: 'one line per finding: fixed (how, which test) or not real (the command that shows it)' },
  checks_run: { type: 'array', items: { type: 'object', properties: { cmd: { type: 'string' }, last_lines: { type: 'string' }, ok: { type: 'boolean' } }, required: ['cmd', 'last_lines', 'ok'] } },
  owed: { type: 'array', items: { type: 'string' } } }, required: ['commits', 'files', 'per_finding', 'checks_run', 'owed'] }

const BUILDS = [
  { key: 'forge-teeth', repo: '/home/user/forge', base: 'origin/main', brief: 'brief-H7.json',
    what: '`python3 -m forge teeth <folder> --check "<cmd>" [--files ...] [--cap N] [--timeout S] [--json]` in forge/teeth.py, tests/test_teeth.py, README row, docs/05-proofs.md section. It plants Forge\'s AST bugs in a temp copy of any folder and counts how many the check command catches.',
    attack: 'an empty folder; a folder with no .py; a check that hangs past --timeout; a check that is red; a check that writes files into the copy (does it colour later runs?); a path with spaces; --files naming a missing file or a test file; a symlink in the folder; a huge cap; cap 0 or negative; a file with a syntax error; determinism across two runs; the live folder\'s bytes before and after (sha256 of every file); leftover temp folders and leftover child processes after a timeout; every number in docs/05-proofs.md re-measured by you on /home/user/ember/exams (read only; copy the exam folders to your scratch first).',
    finish: '`python3 -m unittest discover -s tests -q`, `python3 -m forge selftest`, `python3 -m forge prove` (7/7), `python3 -m forge catalog --check`' },
  { key: 'answerback', repo: '/home/user/GithubMaster', base: 'origin/master', brief: 'brief-H13.json',
    what: 'workshop/vaults/sessions/asks.py (menu, answer, --selftest), changes to collect.py, ANSWERS.tsv (header only), README.md and SWEEP.md there, one .gitattributes line. The menu is the Waits-on-Max bullets rendered by code; `answer` files Max\'s one typed line after checking it against a transcript; collect.py moves answered bullets without editing cards.',
    attack: 'a reply line with a number out of range, a repeated number, an answer containing ";" or ":" or a tab or a newline, an empty answer, a stale menu key (menu re-run after the vault changed: does an old reply line land on the WRONG bullet?), two answers to one bullet (which wins?), an ANSWERS.tsv row for a bullet that no longer exists, a transcript where the line appears only inside a tool result / a skill body / an assistant message / as a substring of a longer typed message (each must be refused), a transcript path that does not exist, no brain checkout (BRAIN_HOME=/nowhere), an origin-session-only bullet answered anyway, a no-undo answer (discard/delete/remove/drop: is "re-confirm with Max" really shown?), collect.py run twice (same bytes?), that the real ANSWERS.tsv still has only its header and that the real UNDONE.md/INDEX.md/AT-RISK.md are byte-identical after `collect.py` (work on a COPY of workshop/vaults/sessions under your scratch for anything that writes). Re-measure the README numbers (152 waiting, 130/22 split, menu bytes).',
    finish: '`python -B workshop/vaults/sessions/asks.py --selftest`, `python -B workshop/vaults/sessions/collect.py --selftest`, `python -S -B loadout/checks/dupes/dupes.clones/dupes_check.py --all`, `python -S -B loadout/checks/rebuild/rebuild.island/island_check.py --strict`, `python -B workshop/bench/surfaceGHM.py`. Known baseline, not yours to fix or hide: `git config --get core.hooksPath` exits 1 in this container (Max switches the hook on once per clone), so verifyGHM and checkupGHM show that one fault; do not change git config, do not edit config/checks.txt, never open workshop/archived.' },
]

const reviewed = await pipeline(BUILDS,
  b => agent(`Adversarial reviewer of one freshly built hybrid of Max's tools. Repo ${b.repo}, branch claude/admiring-thompson-fcq9kv; the change is \`git -C ${b.repo} diff ${b.base}...HEAD\`. What was built: ${b.what}
The brief it was built from: ${S}/${b.brief} (JSON; verdict.corrections and verdict.repo_rules_broken were binding on the builder).
Your job is to BREAK it by running it. Try: ${b.attack}
Also check: each binding correction in the brief was honoured; the repo's laws still hold (read its CLAUDE.md and LAWS.md or CONSTITUTION.md); no test was weakened; the docs claim nothing a command does not show. Re-run the finishing checks: ${b.finish}.
Change NOTHING in the repo: work on copies under ${S}/review-${b.key}/. A long CPU job is running in /home/user/ember: leave that folder's working tree alone and keep CPU use modest. Report only findings you reproduced. severity: "breaks" = wrong behaviour, data loss, a hang, or a red test; "wrong-claim" = a stated number or sentence that is not true; "rule" = a repo law or binding correction broken; "minor" = worth one line.`,
    { label: 'review:' + b.key, phase: 'Review', schema: FIND }),
  (rev, b) => {
    const real = ((rev && rev.findings) || []).filter(f => f.severity !== 'minor')
    const minor = ((rev && rev.findings) || []).filter(f => f.severity === 'minor')
    if (!rev) return { key: b.key, review: null, fix: null }
    if (!real.length) return { key: b.key, review: rev, fix: null, minor }
    return agent(`FIX PASS in ${b.repo}. A hybrid was built there (${b.what}) and a reviewer who ran the code reported the findings below. For each: reproduce it first. If it is real, fix it properly, with a test that fails before the fix and passes after; if it is not real, say why with the command that shows it. Correct any doc line or number that is not true (numbers only from commands you run now). Keep the repo's own conventions (read its CLAUDE.md and LAWS.md or CONSTITUTION.md); standard-library Python; weaken no test. Then run every finishing check: ${b.finish}. ${TRAILER}

FINDINGS (non-minor):
${JSON.stringify(real, null, 1)}

MINOR (fix the ones that are one-line and safe; list the rest as owed):
${JSON.stringify(minor, null, 1)}`, { label: 'fix:' + b.key, phase: 'Fix', schema: OUT })
      .then(fx => ({ key: b.key, review: rev, fix: fx }))
  })

phase('Bus')
const bus = await agent(`Build two small joints in /home/user/deck: make Forge and Ember operable through \`deck sys\`, like the four systems that exist (deck/systems/assay.toml, autotrade2.toml, brain.toml, githubmaster.toml). Today \`deck sys list\` shows four; Forge and Ember are islands (no deck/systems file), so no session can reach them by name, as a task step (\`--run sys:SYSTEM:ACTION\`), or under the machine-wide heavy-job lock.
Read first: deck/CLAUDE.md, deck/run/operate.py (how a TOML is loaded, placeholders {python} {args} {deck}, kinds read|test|write|service|net|heavy, how folders are found), deck/systems/assay.toml and githubmaster.toml as the shape, tests/test_operate.py (line ~248 pins the shipped systems to exactly four names, and a ROUTES accuracy set follows: both must be updated honestly in the same change, with new route cases for the new systems), docs/CONTRACT.md if it lists systems.
Add deck/systems/forge.toml and deck/systems/ember.toml. Actions must be real commands you have RUN and seen work from a checkout beside deck (/home/user/forge, /home/user/ember; in ember, \`quarry\` exists in the working tree, \`python3 -m ember --help\` shows it; do not modify anything in those two repos, and do not run ember quarry yourself: a measurement is running there). Forge: selftest (test), prove (test), list (read), doctor F (read), usage F (read), teeth (read: \`{python} -B -m forge teeth {args}\`), tests (test). Ember: selftest (test), tests (test), keeper EXAM (read), verdict (read) if it exists, quarry REPO (kind heavy, so it takes the heavy-job lock), mirror (read) if it exists. Only actions whose command exists; check each with --help or a real run. Give each system honest \`words\` so \`deck sys route TEXT\` can find it without stealing routes from the four existing systems (run the existing ROUTES accuracy test).
Finish: \`DECK_LIVE_URL=tests.test_deck.NO_LINK python -B -m unittest discover -s tests\` green (say the count; it is a big suite, run it once at the end and tests/test_operate.py alone while iterating), \`python -m deck sys list\` shows six, \`python -m deck sys run forge selftest\` and \`python -m deck sys run ember selftest\` really run (use a scratch DECK_HOME: \`DECK_HOME=${S}/deckhome-bus\`), \`python -m deck contract\` if the repo's rules ask for it. ${TRAILER}`,
  { label: 'build:deck-sys-bus', phase: 'Bus', schema: OUT })

return { reviewed: reviewed.filter(Boolean), bus }
