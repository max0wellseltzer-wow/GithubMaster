export const meta = {
  name: 'deck-launcher-leak',
  description: 'Deck: stop the boot script writing a deck command that points into a temp folder, fix the one baseline test failure, review and repair',
  phases: [
    { title: 'Fix', detail: 'reproduce both faults, fix with tests, commit' },
    { title: 'Review', detail: 'two readers try to break the fix' },
    { title: 'Repair', detail: 'apply what the readers proved' },
  ],
}

const COMMON = `
Repo: /home/user/deck, branch claude/admiring-thompson-fcq9kv (already checked out, already pushed, draft PR deck#129 open). Work only in this repo. Do not push; the lead pushes.
Rules that bind you: standard-library Python 3.11+. Plain words, no em dashes in repo text. Never skip, disable or loosen a test to get green.
Commit trailers must be exactly these two lines, and no model name anywhere in commits or code:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
Tests: DECK_LIVE_URL=tests.test_deck.NO_LINK python -B -m unittest discover -s tests   (or tests/parallel.py; the whole suite is about 1226 tests and takes minutes; another heavy job may be running on this 4-CPU machine, so run the whole suite once at the end, not repeatedly).
The file /usr/local/bin/deck on this machine currently points at /home/user/deck and is legitimate. Do NOT leave it pointing anywhere else, and do not leave any new file in /usr/local/bin or ~/.local/bin. Before you finish, print it (cat /usr/local/bin/deck) and confirm.
`

const FIX_SCHEMA = { type: 'object', properties: {
  leak_reproduced: { type: 'string' }, leak_fix: { type: 'string' },
  gauntlet_cause: { type: 'string' }, gauntlet_fix: { type: 'string' },
  suite_result: { type: 'string' }, commits: { type: 'array', items: { type: 'string' } },
  not_done: { type: 'array', items: { type: 'string' } },
}, required: ['leak_reproduced', 'leak_fix', 'gauntlet_cause', 'gauntlet_fix', 'suite_result', 'commits', 'not_done'] }

const FINDINGS = { type: 'object', properties: { findings: { type: 'array', items: { type: 'object', properties: {
  title: { type: 'string' }, severity: { type: 'string', enum: ['breaks', 'wrong-claim', 'minor'] },
  repro: { type: 'string' }, evidence: { type: 'string' }, suggested_fix: { type: 'string' },
}, required: ['title', 'severity', 'repro', 'evidence'] } }, verified_ok: { type: 'array', items: { type: 'string' } } }, required: ['findings', 'verified_ok'] }

phase('Fix')
const fix = await agent(`${COMMON}
Two faults in Deck, both found by this session. Reproduce each BEFORE changing anything, and say exactly what you saw.

FAULT 1, the launcher leak. deck/interfaces/boot.py holds BOOT_SRC, the text of .claude/deck_boot.py that \`deck boot\` writes into a repo. Its shim(src) writes a \`deck\` launcher into /usr/local/bin (or ~/.local/bin) when no \`deck\` is on PATH, on any non-Windows machine. tests/test_auto.py (around line 225 to 250) runs that boot script with the real PATH. So on a Linux machine where the user can write /usr/local/bin (a cloud container runs as root) and \`deck\` is not on PATH, running Deck's own tests writes /usr/local/bin/deck pointing at the tested source. When that source is a temp copy (Ember's quarry copies a repo at an old commit into a temp folder and runs its tests there), the launcher points into a folder that is then deleted, and every later \`deck\` call on the machine fails with "No module named deck". This happened for real on 2026-12-12.
To reproduce safely: move the legitimate /usr/local/bin/deck aside (mv to /usr/local/bin/deck.keep), copy the repo to a temp folder, run tests.test_auto there, look at /usr/local/bin/deck, then restore the kept file (mv back) whatever happens. Use try/finally or a trap so the restore cannot be skipped.
Fix both ends, smallest change that holds:
 (a) The boot script must never write a launcher whose source lives under the system temp folder (tempfile.gettempdir(), resolved), because that launcher dies with the folder. A real cloud session, whose Deck is a clone in a lasting folder, must still get its \`deck\` command exactly as now.
 (b) Deck's own tests must not write outside their sandbox. Give the boot script one plain off switch read from the environment (pick a name in the style the file already uses; check the names it already reads) and set it in the tests that run the boot script, OR point the test at a sandboxed place in a way that is honest. A test must then prove the two things: a temp source writes no launcher, and the test run leaves /usr/local/bin and ~/.local/bin untouched (do this by checking the function's decision, not by writing into the real /usr/local/bin).
 If BOOT_SRC text is pinned anywhere (a hash, a contract, docs/CONTRACT.md, a version mark that makes old copies rewrite), keep those in step and say what you found. Run \`python -m deck contract\`.

FAULT 2, the one baseline failure. On untouched HEAD here, tests.test_gauntlet_core fails 1 test of the suite: it runs \`python -B -m deck ...\` with cwd set to another folder (around lines 90 to 101), and Deck is not importable from there because nothing puts the repo on the import path; it passes when PYTHONPATH names the repo. Find the true cause (read the test's setUp and env), decide whether the test or Deck is wrong, and fix the wrong one. The test's point, that Deck works when called from another folder, must still be tested. Check it still passes on Windows by reading (os.pathsep, not ":").

Then run the whole suite once and report the exact last lines. Commit as one or two commits with clear messages that say what was reproduced. Report not_done honestly.`, { label: 'fix:deck-leak', phase: 'Fix', schema: FIX_SCHEMA })

phase('Review')
const lenses = [
  { key: 'reproduce', prompt: `Lens: does it reproduce and does the fix hold. Move /usr/local/bin/deck aside (restore it in a finally/trap), copy the repo at HEAD to a temp folder and run tests.test_auto and tests.test_gauntlet_core there; check no launcher appears in /usr/local/bin or ~/.local/bin. Then check the same at HEAD~N (before the fix commits) to confirm the fault was real. Try to make the new guard fail: a temp source reached through a symlink, a relative path, TMPDIR set to something odd, a source in /var/tmp or /dev/shm.` },
  { key: 'no-harm', prompt: `Lens: does the fix harm real use. A real cloud session boots Deck from a clone in a lasting folder and must still get a working \`deck\` command the first time; prove it in a sandbox (fake HOME, a PATH with a writable scratch bin dir if the code allows it, or by calling the function with patched targets). Check Windows by reading (the code returns early there; did the change break any Windows path, os.pathsep use, or tests that run on Windows?). Check that the boot script text written by \`deck boot\` still compiles and runs under python3.11 (uv run --no-project --python 3.11 python ...), that \`deck unboot\` still removes what boot wrote, and that every claim in the commit messages is true of the code. Check the gauntlet test still tests what it says (Deck called from another folder) and was not hollowed out.` },
]
const reviews = await parallel(lenses.map(l => () => agent(`${COMMON}
You are reviewing the last commits on this branch (git log --oneline origin/claude/admiring-thompson-fcq9kv..HEAD shows them; git show each). The builder reported: ${JSON.stringify(fix)}
${l.prompt}
Run the code; do not review by reading alone. Report only findings you reproduced, each with the exact command and what it printed. Do not change repo files. Default to no finding when you cannot reproduce it. Also list what you verified as correct.`, { label: `review:${l.key}`, phase: 'Review', schema: FINDINGS })))

const found = reviews.filter(Boolean).flatMap(r => r.findings)
log(`review: ${found.length} finding(s)`)
if (!found.length) return { fix, reviews, repair: null }

phase('Repair')
const repair = await agent(`${COMMON}
Two reviewers ran the last commits and reported these findings: ${JSON.stringify(found)}
For each: reproduce it first. If it reproduces, fix it with a test that fails before and passes after. If it does not reproduce, say so with the command you ran. Then run the whole suite once, run \`python -m deck contract\`, and commit (new commit, no amend). Report per finding: fixed / not reproduced / left (why), the suite's last lines, and the commit ids.`, { label: 'repair:deck', phase: 'Repair', schema: { type: 'object', properties: {
  per_finding: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, outcome: { type: 'string' }, note: { type: 'string' } }, required: ['title', 'outcome'] } },
  suite_result: { type: 'string' }, commits: { type: 'array', items: { type: 'string' } } }, required: ['per_finding', 'suite_result', 'commits'] } })
return { fix, reviews, repair }
