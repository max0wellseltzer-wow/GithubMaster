export const meta = {
  name: 'teeth-on-our-own-work',
  description: 'Use forge teeth on the tests of the code this session built (Forge teeth, GithubMaster asks/collect, Deck operate), close the real holes it shows, re-measure, review',
  phases: [
    { title: 'Measure and harden', detail: 'per target: teeth before, triage survivors, add tests for real holes, teeth after, commit' },
    { title: 'Review', detail: 'a skeptic checks the new tests test behaviour, not the planted bugs' },
  ],
}
const COMMON = `
Tool: Forge's teeth, in /home/user/forge:  python3 -m forge teeth FOLDER --check "CMD" [--files a.py b.py] [--cap N] [--timeout S] [--json]
It copies FOLDER to a temp place, plants one small bug at a time in the copy, runs CMD (from the copy's top) and counts how many bugs turn CMD red. JSON has planted, killed, teeth, and survivors [{file,line,col,kind,text}]. Read /home/user/forge/docs/05-proofs.md (section on teeth) and the docstring of /home/user/forge/forge/teeth.py first, so you know its limits: a survivor is not always a hole (some planted bugs cannot change behaviour), under 10 sites is "too few to judge", and a timeout is not a catch you can trust on a loaded machine.
This machine has 4 CPUs and other jobs are running. Run ONE teeth run at a time, never two together. Give --timeout at least 4 times the check's normal time. If a run would take more than about 12 minutes, narrow it (--files, a faster CMD that runs only the relevant test module, a lower --cap) and say that you did.
Put scratch files only under /tmp/claude-0/s/384849942045/scratchpad/dogfood/<your target>/.
Rules that bind you: plain words, no em dashes in repo text. Never skip, disable or loosen a test. Standard-library Python only. Commit on branch claude/admiring-thompson-fcq9kv (already checked out) as ONE new commit; do not push, do not amend. Commit trailers exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
No model name anywhere. Do not leave any file in /usr/local/bin or ~/.local/bin, and no process running when you finish (check with ps).
`
const OUT = { type: 'object', properties: {
  target: { type: 'string' }, check_cmd: { type: 'string' },
  before: { type: 'string' }, after: { type: 'string' },
  survivors_real_holes: { type: 'array', items: { type: 'string' } },
  survivors_equivalent_or_left: { type: 'array', items: { type: 'string' } },
  tests_added: { type: 'array', items: { type: 'string' } },
  bugs_found_in_code: { type: 'array', items: { type: 'string' } },
  suite_result: { type: 'string' }, commit: { type: 'string' }, notes: { type: 'string' },
}, required: ['target', 'check_cmd', 'before', 'after', 'survivors_real_holes', 'survivors_equivalent_or_left', 'tests_added', 'bugs_found_in_code', 'suite_result', 'commit'] }

const targets = [
  { key: 'forge-teeth', prompt: `Target: Forge's own new code, /home/user/forge/forge/teeth.py (and the Sites skip added to forge/proof.py), judged by its tests /home/user/forge/tests/test_teeth.py. A quarry run mined the commit that added teeth and measured its tests at 15 of 40 planted bugs caught, so expect real holes. FOLDER is /home/user/forge. Whole-suite command for the end: python3 -m unittest discover -s tests -q (74 tests, about 35 s), then python3 -m forge prove and python3 -m forge catalog --check.` },
  { key: 'ghm-asks', prompt: `Target: GithubMaster's vault tools /home/user/GithubMaster/workshop/vaults/sessions/asks.py and collect.py, judged by their own selftests (python -B asks.py --selftest ; python -B collect.py --selftest). GithubMaster is far too big to copy per run: make a small folder under your scratch that holds a copy of workshop/vaults/sessions (the two scripts, ANSWERS.tsv, a few cards are enough if the selftests do not need the real cards; check what they read) laid out so the scripts still find what they import, and run teeth on that small folder. Prove first that both selftests are green in the small folder. The tests live inside the scripts (def selftest), so when you add cases, add them there, in the style already used (numbered cases in asks.py). There are uncommitted changes in this repo from the lead (collect.py HELD words, README, research files): leave them as they are, add to them, and do NOT commit: for this target only, leave your changes uncommitted and say so in "commit" (the lead commits everything together). Read /home/user/GithubMaster/CLAUDE.md rules: never open workshop/archived/. End check: both selftests, then python -B workshop/bench/verifyGHM.py must print VERIFY OK.` },
  { key: 'deck-operate', prompt: `Target: Deck's /home/user/deck/deck/run/operate.py (the system files, routes, flags, needs, heavy lock) judged by /home/user/deck/tests/test_operate.py. Quarry measured this session's two commits there at 5 of 10 and 7 of 10 planted bugs caught. FOLDER is /home/user/deck; CMD something like: env DECK_LIVE_URL=tests.test_deck.NO_LINK python3 -B -m unittest tests.test_operate. Use --files deck/run/operate.py. Deck has a Windows lint (tests/test_winlint.py): every open() in text mode in new test code must name encoding="utf-8". Whole-suite command for the end: DECK_LIVE_URL=tests.test_deck.NO_LINK python -B tests/parallel.py (1253 tests, about 70 s, must stay OK), then python -m deck contract.` },
]

phase('Measure and harden')
const done = await pipeline(targets,
  (t) => agent(`${COMMON}
${t.prompt}
Steps:
1. Measure: run teeth with --json and a cap of 60 (or as many as the time rule allows). Save the JSON as before.json. Report planted, killed, teeth.
2. Triage every survivor by reading the code at its line: REAL HOLE (the planted bug changes what a user of this code would see, and no test notices), or EQUIVALENT (cannot change behaviour, or changes only something nobody relies on). Be honest: do not call a hole equivalent to make the number look better.
3. For each real hole, add a test that fails with that bug planted and passes on the real code. Test the behaviour a user relies on (output, exit code, files written, what is refused), not the shape of the code. If a survivor shows the code itself is wrong or dead, fix the code (smallest change) and say so in bugs_found_in_code.
4. Measure again the same way (same cap, same files, same CMD). Save after.json. Report planted, killed, teeth, and list what still survives and why it is left.
5. Run the whole-suite command(s). Then commit (unless told not to for your target).
Report before and after as plain sentences with the numbers and the exact teeth command.`, { label: `harden:${t.key}`, phase: 'Measure and harden', schema: OUT }),
  (r, t) => agent(`${COMMON}
A builder hardened the tests of this target and reported: ${JSON.stringify(r)}
${t.prompt}
You are the skeptic. Do not change repo files. Check, by running things:
(a) Each added test tests behaviour a user relies on. Flag any that pins an implementation detail (a private name, an exact internal message nobody reads, the order of unrelated things) just to kill a planted bug.
(b) Pick 5 of the claimed EQUIVALENT survivors and try to write a tiny script that shows a behaviour difference with that bug planted (in a scratch copy). If you can, it was a real hole wrongly excused.
(c) The after number: re-run the builder's exact teeth command once and compare. Say if it differs by more than 2.
(d) The whole-suite command is green on the tree as it is now.
Report findings (only what you reproduced) and what you verified.`, { label: `review:${t.key}`, phase: 'Review', schema: { type: 'object', properties: {
    target: { type: 'string' },
    findings: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, severity: { type: 'string', enum: ['breaks', 'wrong-claim', 'minor'] }, evidence: { type: 'string' }, suggested_fix: { type: 'string' } }, required: ['title', 'severity', 'evidence'] } },
    after_rerun: { type: 'string' }, verified_ok: { type: 'array', items: { type: 'string' } } }, required: ['target', 'findings', 'after_rerun', 'verified_ok'] } }).then(v => ({ target: t.key, harden: r, review: v }))
)
return done
