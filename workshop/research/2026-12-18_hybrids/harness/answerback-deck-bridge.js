export const meta = {
  name: 'answerback-deck-bridge',
  description: 'Build the bridge between the sessions vault menu (asks.py) and Deck asks, review it by running it, fix what is reproduced',
  phases: [
    { title: 'Build', detail: 'asks.py deck push / deck pull with a fake-deck selftest' },
    { title: 'Review', detail: 'two reviewers run it: trust and file safety; real Deck and docs' },
    { title: 'Fix', detail: 'reproduce each finding, fix with a selftest case' },
  ],
}
const RULES = `
Where: the git worktree /home/user/ghm-bridge (branch bridge-wip, a side copy of GithubMaster). Work ONLY there. Do not touch /home/user/GithubMaster (another job is reading it), and do not change any file under /home/user/deck (another job is editing it; you may READ Deck's code and RUN Deck with a scratch DECK_HOME).
Rules that bind you: standard-library Python only. Plain words, no em dashes in repo text. Never skip, disable or loosen a test. Every open() in text mode names encoding. New names must not collide with the repo's dupes check (the commit gate tells you). Commit on branch bridge-wip; the commit runs a gate of about 2 minutes, let it finish. Do not push, do not amend, do not rebase. Commit trailers exactly:
Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012R3CnbMoi1FH8EK8b8wX51
No model name anywhere. Never read workshop/archived/. Do not edit config/checks.txt or twins-allowed.txt.
HARD RULE about the human: never set DECK_HUMAN, never unset CLAUDECODE, and never answer a Deck ask as the user, not in repo code, not in a test, not in a scratch folder, not by calling Deck's Python functions that record an answer. The "answered" path is tested with a stand-in deck program only (see below). A reviewer once tried the real thing and the machine's safety layer refused it; do not look for another way.
Scratch files only under /tmp/claude-0/s/384849942045/scratchpad/bridge/. Leave no process running.
The machine has 4 CPUs and other jobs are running; keep runs light.
`
const DESIGN = `
What exists: workshop/vaults/sessions/asks.py prints a menu of what waits on Max (rows from waiting(); each row has key, text, held, card ...) and files his one typed line into ANSWERS.tsv (columns key, answer, by, at, via, menu; for one key the latest at wins; the answer "undo" takes the one before back). collect.py reads ANSWERS.tsv and moves answered bullets in UNDONE.md. Read asks.py (take_answer, menu_item, waiting, reply_words, FIXED, the selftest's style of numbered cases) and collect.py (answer_rows, NO_UNDO, undone) and workshop/vaults/sessions/README.md before designing.
What Deck offers (read /home/user/deck/deck/interfaces/controlcli.py asks/reply/cards and /home/user/deck/deck/interfaces/control.py ask_status, act, _do "reply", the ask_answer op, and the ask-max command): "deck ask-max TEXT --option A --option B [--default A] [--minutes N]" creates an ask and prints its id (A1 ...); "deck asks --all --json" lists rows {id,status,text,options,default,answer,minutes,t,sid,who...} with status open, answered or defaulted; Max answers on Deck's own screens (desktop, phone) by pressing an option; an agent may not reply (Deck refuses the verb for the agent role); every action leaves a control card ("deck cards N --json": id, t, from, by, verb, params, ok, undone ...).
What to build, in asks.py (keep it small, same style):
1. "asks.py deck push [-n 7] [--from N]": for the same rows the menu would show, create one Deck ask per row. TEXT starts with a tag that carries the bullet key, for example "[vault KEY] " and then the short title or cut text, at most 400 letters in all. Options: the bullet's own reply words (reply_words) and then later, done, forget; for a held row (only its first session can act) offer only later, done, forget. Default later, minutes 10080 (the same 7 days as LATER_DAYS; derive it, do not write the number twice). Skip a row that already has an OPEN Deck ask with its tag. Print one line per row: pushed as A7, or already open as A3. Exit 0.
2. "asks.py deck pull": read "deck asks --all --json". For each row with a vault tag and status "answered" (never "defaulted", never "open"): find the proof that a person answered, which is a control card with verb reply for that ask id, ok true, not undone, whose "by" is not an agent (look at how Deck names an agent in "by": it starts with "claude"; confirm in store.py/control.py and cite the lines). No such card: do not file, say why. Otherwise file a row in ANSWERS.tsv: the key, the answer, by "Max", at = the card's time as the same ISO form the other rows use (check whether Deck's times are local or UTC and convert honestly; say which in the README), via "deck:A7", menu "deck". Apply the same care as take_answer: a held row takes only later, done, forget; a risky word or bullet (collect.NO_UNDO) gets the same "must re-confirm with Max before the act" note; a key that no longer waits is named and skipped; a row with the same or a newer time already filed is not filed again, so pull can run twice and add nothing the second time. If an ask that pull filed earlier is open again in Deck (its reply card is undone), file an "undo" row for that key once. End with the same "next: collect.py, then commit" line take_answer prints.
3. Finding Deck: a command given in the env variable GHM_DECK (split with shlex) wins; else "deck" on PATH; else "python -m deck" run with cwd at a Deck checkout named by DECK_SRC or found beside the repo (../deck from the repo root). None found: print one plain line saying Deck is not on this machine and what to set, exit 0 for push and pull both, write nothing. A Deck command that fails or prints something that is not the expected JSON: one plain line, exit 2, write nothing. Bound every Deck call with a timeout.
4. Selftest: new numbered cases in asks.py's selftest that use a STAND-IN deck program: a small Python script the selftest writes into its temp folder and names through GHM_DECK, which keeps asks and cards in a JSON file and prints exactly the shapes the real Deck prints (copy the shapes from Deck's code; put the Deck file and line you copied each shape from in a comment). Cases at least: push creates asks with tag, options, default and minutes; push twice creates nothing new; a held row offers only the three fixed words; pull files nothing for open and defaulted asks; pull files an answered ask that has a person's reply card; pull refuses an answered ask whose only reply card is by an agent, or is undone, or is missing; pull twice adds nothing; the undo row; no Deck found; Deck prints rubbish. All cases must run with no real Deck on the machine.
5. Also fix one small thing the last review flagged: "ask-xxxxxx: 1 later." (a full stop after a fixed word) is filed today as the free answer "later." instead of the fixed word later. A fixed word or undo followed by one full stop or exclamation mark must read as the fixed word; add the case. Do not change anything else in the reply grammar.
6. Docs: workshop/vaults/sessions/README.md gets a short section "Answering in Deck" (what push and pull do, the exact commands, and in plain words how strong the guard is: a Deck answer counts when Deck's own card log shows a person pressed it; that is as strong as Deck's rule that an agent may not reply, and no stronger; ANSWERS.tsv itself is a plain file). SWEEP.md: one step or line where the sweep runs "asks.py deck pull" before collect.py, if Deck is there. The usage text of asks.py names the two new commands.
Checks before you commit: python -B workshop/vaults/sessions/asks.py --selftest prints asks selftest ok; python -B workshop/vaults/sessions/collect.py --selftest prints collect selftest ok; python -B workshop/vaults/sessions/collect.py changes no tracked page (git status clean apart from your files); with the REAL Deck and a scratch DECK_HOME (export DECK_HOME=/tmp/claude-0/s/384849942045/scratchpad/bridge/deckhome-<you>, run Deck as: python -m deck from /home/user/deck, via GHM_DECK or DECK_SRC) and a scratch COPY of the vault folder: push shows the asks in "deck asks", push again adds none, pull files nothing (all open). Never point pull or push at the machine's real Deck state or write the real ANSWERS.tsv during tests.
`
const BUILT = { type: 'object', properties: {
  commit: { type: 'string' }, files: { type: 'array', items: { type: 'string' } },
  what_was_built: { type: 'array', items: { type: 'string' } },
  deck_shapes_relied_on: { type: 'array', items: { type: 'string' }, description: 'each: the Deck command, the JSON keys read, and the Deck file:line that makes them' },
  checks_run: { type: 'array', items: { type: 'string' } },
  decisions_and_open: { type: 'array', items: { type: 'string' } },
}, required: ['commit', 'files', 'what_was_built', 'deck_shapes_relied_on', 'checks_run', 'decisions_and_open'] }
const FOUND = { type: 'object', properties: {
  findings: { type: 'array', items: { type: 'object', properties: {
    title: { type: 'string' }, severity: { type: 'string', enum: ['breaks', 'wrong-claim', 'minor'] },
    repro: { type: 'string' }, suggested_fix: { type: 'string' } }, required: ['title', 'severity', 'repro'] } },
  verified_ok: { type: 'array', items: { type: 'string' } } }, required: ['findings', 'verified_ok'] }

phase('Build')
const built = await agent(`${RULES}
${DESIGN}
Build it, run the checks, commit as ONE commit on bridge-wip. Report honestly, including anything you decided differently and why, and what you did not do.`, { label: 'build:bridge', phase: 'Build', schema: BUILT })

phase('Review')
const lenses = [
  { key: 'trust-and-files', ask: `Your lens: can this file an answer Max never gave, lose or damage an answer he did give, or damage ANSWERS.tsv? Try, with the stand-in deck program in a scratch vault copy: a vault tag inside a bullet's own text or inside an ask someone else made by hand ("[vault KEY] ..." typed by an agent with deck ask-max and then answered by an agent, or defaulted); an answer that holds a tab, a new line, a backtick, 500 letters; an ask answered with a word that is not among its options; two asks for one key answered differently; clock order (a Deck answer older than a typed answer already filed, and newer); the undo path run twice; pull with a held row answered "yes"; a card log shorter than needed (the reply card scrolled out of "deck cards N"); ANSWERS.tsv missing, without a last new line, or read-only; Deck hanging (does the timeout hold); GHM_DECK holding quotes or spaces. Also read the new selftest cases: does each test what a user relies on, and does the stand-in print the same shapes as the real Deck (compare with real "deck asks --all --json" and "deck cards 5 --json" output from a scratch DECK_HOME)?` },
  { key: 'real-deck-and-docs', ask: `Your lens: does it work with the real Deck, and do the docs say only what is true? With the real Deck (python -m deck from /home/user/deck) and a scratch DECK_HOME and a scratch copy of the vault folder: push with -n 3 and --from, look at "deck asks", "deck asks --json" and Deck's needs-you text (python -m deck now, or whatever screen lists asks) and judge whether Max could answer each from what the ask shows (is the text cut sensibly, are the options the right words, is 400 letters respected); push again; let one ask default by creating a scratch one with --minutes 0 if Deck allows it and confirm pull files nothing for it; confirm the agent role is refused when it tries "deck reply" (run it WITHOUT any env change; a refusal is the expected result, and you must not try to get around it). Run it with no Deck findable (empty PATH entry for deck, no DECK_SRC, run from a copy of the repo with no ../deck). Run on a Windows-minded reading: any shell=True, any path joined by hand, any open() without encoding, any use of os.getuid or a POSIX-only call? Check every sentence of the new README section and SWEEP.md line against what the code does. Check the usage text. Check the "later." fix and that nothing else in the reply grammar moved (run the old selftest cases; try "1 done!" , "1 later..", "1 Later.", "1 later. 2 done").` },
]
const reviews = await parallel(lenses.map(l => () => agent(`${RULES}
You are a reviewer. Do NOT change repo files in /home/user/ghm-bridge (work on copies under your scratch folder). Report only what you reproduced by running something, with the exact commands.
The builder reported: ${JSON.stringify(built)}
The design it was given: ${DESIGN}
${l.ask}`, { label: `review:${l.key}`, phase: 'Review', schema: FOUND }).then(v => ({ lens: l.key, ...v }), e => ({ lens: l.key, error: String(e), findings: [], verified_ok: [] }))))
const findings = reviews.filter(Boolean).flatMap(r => (r.findings || []).map(f => ({ ...f, lens: r.lens })))
log(`${findings.length} findings: ${findings.map(f => f.severity).join(', ')}`)

phase('Fix')
let fixed = null
if (findings.length) {
  fixed = await agent(`${RULES}
${DESIGN}
Two reviewers ran the bridge the builder committed (${built && built.commit}). Their findings: ${JSON.stringify(findings)}
For each finding: reproduce it first. If it does not reproduce, say so and change nothing for it. If it does: make the smallest fix and add a selftest case that fails before the fix and passes after. A "minor" finding may be left with a one-line reason. Keep the README true to the code. Run the checks named in the design again, then commit as ONE new commit on bridge-wip (do not amend).`, { label: 'fix:bridge', phase: 'Fix', schema: { type: 'object', properties: {
    commit: { type: 'string' },
    per_finding: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, reproduced: { type: 'boolean' }, action: { type: 'string' } }, required: ['title', 'reproduced', 'action'] } },
    checks_run: { type: 'array', items: { type: 'string' } }, still_open: { type: 'array', items: { type: 'string' } } },
    required: ['commit', 'per_finding', 'checks_run', 'still_open'] } })
}
return { built, reviews, fixed }
