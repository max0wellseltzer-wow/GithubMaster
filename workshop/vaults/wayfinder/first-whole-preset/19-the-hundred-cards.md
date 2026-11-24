type: task
status: open (cards written 2026-11-24; wave 1: 10 of 10 built; wave 2: 6 of 10 built; none proven)
blocked-by: 18

## Question

The first hundred stackables of ticket 18, one card each, in the order they are built.

## Where the cards are

Ten files in `cards/`, ten cards each. A wave is built whole, then proven or cut, before the next (ticket 18).

| Wave | File | What it holds | Cards |
|---|---|---|---|
| 1 | `cards/wave-01.md` | the measures every later wave is judged by | 001-010 |
| 2 | `cards/wave-02.md` | a small start, a prefix that stays cached | 011-020 |
| 3 | `cards/wave-03.md` | search structures built by code, and recall from them | 021-030 |
| 4 | `cards/wave-04.md` | what enters the context | 031-040 |
| 5 | `cards/wave-05.md` | which model does which step | 041-050 |
| 6 | `cards/wave-06.md` | what crosses from one context to the next | 051-060 |
| 7 | `cards/wave-07.md` | lift: quality raised for little usage | 061-070 |
| 8 | `cards/wave-08.md` | books that must balance, memory that keeps its dates | 071-080 |
| 9 | `cards/wave-09.md` | sleep: work done when nobody waits | 081-090 |
| 10 | `cards/wave-10.md` | lab: straight experiments | 091-100 |

## How to read a card

- name: `<family>.<name>`, the folder it will be: `loadout/kits/<family>/<family>.<name>/`.
- asks: the one question it answers.
- runs: what it hooks or runs.
- costs: what it costs every session. A size is a limit its selftest will hold, not a measurement. Nothing here is measured.
- rests on: F = a finding, S = a source, numbered as in ticket 18; "bred child" and "far parent" are that ticket's tables; "harness" is a file under `protocols/harnesses/` in the brain repo.
- floor: what must not get worse, written before any test. For a lift piece the floor is on cost.
- dies if: its kill test.

## The cards by family

| Family | Cards |
|---|---|
| ledger | 001 run, 003 refs, 004 armer, 010 control, 070 grades, 071 asof, 072 books, 073 cite, 074 tries |
| budget | 006 bill, 007 meter, 008 count, 011 startgate, 050 thermostat, 059 stop, 060 tide, 078 forecast, 079 plot |
| cache (exists) | 009 lint, 013 startfile, 014 price, 015 tail, 016 headless |
| route | 041 reader, 042 helpcost, 043 allowance, 044 cardpatch, 045 twophase, 046 pool, 047 dispatch, 048 ladder, 049 bargain |
| index | 021 trigram, 022 defs, 023 chunks, 024 changed, 025 sections, 030 finder, 090 bits, 099 sugram, 100 words |
| recall | 005 exam, 026 situate, 027 pack, 028 edges, 029 focus, 039 seen, 089 walk |
| memory (exists) | 002 changelog, 017 tiers, 018 indra, 075 commitclock, 076 boxes, 077 cloud |
| trim (exists) | 031 shellonce, 032 chunkptr, 033 diff, 034 search, 035 rare, 036 bloom |
| compact (exists) | 040 young |
| tools (exists) | 012 connectors, 037 concise, 038 codemode |
| skills (exists) | 019 cap, 020 harness, 080 librarian |
| packet (exists) | 051 brief, 053 receipts, 054 fix, 055 pair, 056 parity, 057 delta |
| lift | 052 marks, 058 cage, 061 tests, 062 decider, 063 second, 064 spark, 065 numbers, 066 softgap, 067 triage, 068 antigram, 069 delta |
| sleep | 081 runner, 082 index, 083 fold, 084 brief, 085 cards, 086 rent, 087 preanswer, 088 handoff |
| lab | 091 codebook, 092 deltacheck, 093 sutrafilter, 094 lex, 095 glyph, 096 cagewright, 097 evo, 098 panel |

Every new family here is one of the eight Max agreed to in ticket 18. No other new family is used.

## The cards by system (ticket 18's ten, its three from the second breeding, and two added here)

| System | Its cards |
|---|---|
| 1 memory laid out like a cache | 009, 015, 017 |
| 2 the context as a backup store | 021, 023, 032, 033, 039 |
| 3 the thermostat | 007, 041, 050, 051 |
| 4 helpers that show their receipts | 042, 045, 052 |
| 5 one ledger for facts and for proof | 001, 002, 071, 075 |
| 6 search with no model in the loop | 021, 027, 028, 090 |
| 7 compression by a shared dictionary | 091, 092, 093 |
| 8 the night shift | 081, 082, 083, 084 |
| 9 one finder for everything | 012, 030, 080 |
| 10 grades kept like code | 003 |
| an immune memory | 036, 040, 068, 076 |
| books that must balance | 010, 072, 073, 086 |
| a safe relay | 045, 053, 054, 055, 056 |
| 11 the forge (added here) | 004, 074, 096, 097, 098 |
| 12 trace or discard at the last boundary (added here) | 058, 064, 065, 066, 070 |

55 of the 100 cards are a part of at least one system (counted by script from the table above).

The two added here, in ticket 18's form:

11. **The forge.** Old idea: a restriction that bans the obvious answer forces a better one (Cagewright); a
    population under selection finds what no one designed, and cheats whatever the fitness allows (EVO). Moved
    to: the design of presets and pieces. The cage shapes the space (096), the panel shows the forgotten slot
    (098), evolution searches what is left (097), every genome is counted (074) and a run on noise rides beside
    it (004). Test: over 20 pieces, do caged or bred ones earn receipts more often than plain ones; and does the
    noise run ever crown a winner.
12. **Trace or discard at the last boundary.** Old idea: a number is computed this session, cited, or cut (SPARK,
    Controlled Fire); a script checks a claim against a log (receipt-cage). Moved to: the session's final report,
    checked by code before it stops. Parts: the start text (064), the number tracer (065), the soft-word flag
    (066), the cage (058), a grade on every ledger line (070). Test: planted untraceable numbers and soft claims
    in tasks; how many reach the final report with and without it, and what the extra turns cost.

## What was done with the harnesses Max attached with this assignment (2026-11-24)

Max attached fifteen files with the path of ticket 18 and no words. Ten differ (five were sent twice). All ten
are copies of harnesses in the brain repo, `protocols/harnesses/`. They are read here as parents for cards. Max,
2026-11-24, asked whether that reading was right: "yes the harnesses are parents, keep building wave 1", and then:
"they are also inspiration or instructions for you to help you think better in ways suited to the task assigned
you ( creating stackables)". So the session also works by them: a number is computed here or cited, a new piece
names its nearest neighbour and the delta, the cheapest independent check is run before a claim. No harness text
is copied into this repo; a card names the file.

| Harness (brain repo, `protocols/harnesses/`) | Cards it is a parent of |
|---|---|
| `start/spark.md` (SPARK v0.1) | 062, 064, 065, 070 |
| `audit/corpus-triage-spark.md` | 005, 067 |
| `create/cagewright.md` | 096 |
| `create/controlled-fire.md`, `create/controlled-fire-for-other-ais.md` | 065, 066, 069 |
| `create/evo.md` | 004, 074, 088, 097 |
| `create/inspiration-library.md` | 098 |
| `create/multi-protocol-stack.md`, `create/activation-current-stack.md` | none yet: a generate, attack, keep-the-residue cycle is how each wave is already run (build, prove or cut) |
| `code-rules/020-agent-skill-authoring.md` | 019 |
| `code-rules/clean-code.md`, `code-rules/ai-agent-specialist.md` | 020 (they are what it installs: rules scoped by their own `globs:` line) |

## What ticket 18 asked for, and where it is

- Its twelve language assignments: 1 = 018; 2 = 002 and 071; 3 = 029; 4 = 051; 5 = 052; 6 = 058; 7 = 093;
  8 = 091 and 092; 9 = 094; 10 = 095; 11 = 078; 12 = 080.
- Its 21 bred designs: 17 children are cards (`receipacket` 053, `chumpointer` 032, `cachekeet` 014, `sugram`
  099, commit-clock 075, `edgecus` 028, `sleeptif` 088, `trigrare` 035, dispatcher 047, `calper` 044, `leptcage`
  073, `ledgeme` 086, `helpestat` 043, `datepacket` 057, `captime` 085, `indram` 025, word-named chunks 100).
  The four layers are not cards: each is a contract Max approves first (below).
- Its 13 far-parent designs: `corbage` 040, `leidout` 076, `baladger` 072, `surity` 056, `antigram` 068,
  `reckonit` 054, `bloon` 024 and 036, `tiche` 060, `colper` 045, `bintext` 079 (as the plot), `raiff` 055,
  `shadol` 010 (as a practice), `armer` 004.

## Waiting on Max

1. The four layers (price, proof, night, codebook). Each changes what a stack is, so ticket 18 says to propose the
   contract first. Proposed, one line each: a layer is one file with a fixed name under `.claude/` that one piece
   writes and any piece may read. Price: `.claude/price.json` (007 writes). Proof: one mark and one check script
   at every handoff (052). Night: `config/night.txt` lists the jobs (081 runs them). Codebook: one glossary file
   in the cached start (091). Until he says yes, 007, 052, 081 and 091 are built as plain pieces and no second
   piece is made to depend on their file.
2. Cards 003, 009, 011, 019, 069, 072 and 073 each end in a line for `config/checks.txt`. Only Max changes that file.

## Before any wave can be proven (not cards; bench work ticket 18 orders first)

- Long tasks for fable: many changes in one session, several compactions, a /clear and a resume, late questions
  about things read early; each with a hidden grade a reference solution passes and the committed repo fails.
- Headroom tasks that bare fails some of the time (about three right in ten), or no lift piece can show.
- Until both exist a built piece can pass its selftest, the gate and `ledger.armer`, and nothing more: it is
  "built, not proven", and enters no preset.

## Built so far (2026-11-24, cloud; "built" is not "proven": no piece below has a bench row)

| Card | Piece | Its selftest shows | Not shown |
|---|---|---|---|
| 002 | `kits/memory/memory.changelog` | `asof` right on 20 of 20 dated questions on a generated history and 4 of 4 with times of day; 12 hand-broken files each named by `check`; 180 of 180 lines from three writers | the card's floor as worded (questions about `TESTS.md`: it was not converted); atomic writes; Windows |
| 001 | `kits/ledger/ledger.run` | 200 of 200 runs from two writers on one arm; 15 refusals, each by its own reason; a row never twice | the card's kill test (does a session answer "which run decided X" better from it); Windows |
| 006 | `kits/budget/budget.bill` | five kinds of token priced to the cent of a bill worked by hand, 11 more rates by hand, the Haiku tier at its boundary; the break rule on both sides of its threshold; helpers' transcripts billed; 5 look-alike model names not priced | the card's floor (within 1% of `cost_list_usd` on 10 kept transcripts): no kept transcript with a bench row was on this machine |
| 009 | `kits/cache/cache.lint` | a moving counter and a printed session id each named with their line, through a shell too; still, settling, failing, matched and non-command hooks told apart | a timestamp to the minute (not caught at the default wait); whether a hook it passes ever breaks a real cache |
| 008 | `kits/budget/budget.count` | a text is asked about once, then read from the kept file; with no key the answer is "not counted" and no number | the real counter: no key on this machine. One request with a key that is no key was answered 401, so the address and headers are read; no count has been returned |
| 007 | `kits/budget/budget.meter` | the warm and cold price of the next turn to the cent of a hand-worked case; never blocks a reply | THE CARD'S FLOOR IS NOT MET (below) |
| 003 | `benchGHM.py --refs` (in the bench, not a kit: it reuses the exam's copy and grading) | a sound grade with its reference passes; the four faults are each named (no reference, a reference that no longer applies, a grade that cannot fail, a grade the reference fails) | whether a right solution other than the reference passes (a reference shows a grade can pass and can fail, no more) |
| 010 | `benchGHM.py --rent` marks a verdict STALE (in the bench) | marked when the two sides ran on different machines or more than 7 days apart, and only then; the verdict itself never changes | on the real rows: 0 verdicts marked. Whether bare drifts between rounds (the card's kill test) is not known |
| 004 | `benchGHM.py --armer` (in the bench: it installs each saver in a throwaway repo) | three made-up savers told apart (acts only on waste, acts on everything, never acts); on the real `trim.pointer`, `reads.once` and `reads.outline`: ARMED, each acted on its planted waste and stayed quiet on 2 or 3 near misses | ITS OWN KILL TEST FIRED (below). Savers with no case yet: every other one |
| 005 | `benchGHM.py --paired ARM OTHER` (in the bench: it reads the bench's own rows) | the exact sign test against five values worked by hand; WIN, LOSS and TIE each given where due; only the same sheet, model and question are paired; between two arms that are the same, 53 to 72 false wins in 2,000 made-up contests on four seeds (2.7% to 3.6%; the test's bound is 5%) | the card's floor as worded ("TIE in 20 of 20 trials"): at that rate 20 ties in 20 happens about half the time, so no honest test can promise it. What holds is the rate |

Checks run on them here, each by a command, none from memory:
- Second readers (another agent each time, given the code and not the author's opinion). On 001 and 002: 20 faults,
  and the first selftests missed 14 of 16 bugs it planted. On 006 and 009: 18 faults, and the first selftests missed
  28 of 44. The confirmed faults were fixed and the selftests rewritten. Then bugs were planted one at a time: 21 of
  21 caught on 001 and 002; 32 of 33 on 006 and 009 (the one left is no bug on Linux: the shell does that
  substitution itself). 003, 007, 008 and 010 have not had a second reader yet.
- `ledger.run` on this repo's real `workshop/bench/usage.txt`: 126 of 126 rows recorded into a scratch ledger. Before
  the fix it could record 104 of 126: a run's `t` is to the second and 11 values stood on two rows each.
- `cache.lint` on GithubMaster itself: 4 start hooks judged, 0 moved; 1 not judged (its command names a C: path that
  is not on a cloud machine). Two hooks differed on the first run after a code edit (the graph rebuilt, a card was
  reworded) and stood still after: a note, one cache write after each such edit.
- `budget.bill` on this session's own transcript: the first version billed the main file only and left out the two
  helper sessions kept in a folder beside it, 23% of the bill by the second reader's count. Fixed: helpers are billed.
- `budget.meter --check` on the same transcript, at the time of writing: 98 next requests; the billed input side was
  within 5% of the published warm price for 35 and within 20% for 68; lowest 0.929 times it, median 1.077, highest
  14.939. The card's floor (within 5%) is not met: a turn that brings in a large tool result costs far more than what
  was known before it. The file is the price of re-sending what the session holds, not a forecast. One transcript,
  one model: a lead. A new floor for this piece is Max's to agree before any piece is made to act on the file.
- The full pair bench: 001 and 002 stack with every piece. The bench's exit code was 1 for a cause that is not theirs
  and is already in the handoff note: `cache.keep` and `fractal.herdr` read as not-idempotent in the cloud.
  `STACKS.md` and the "refuses to go without" column of `PIECES.md` were not rewritten from the cloud. The pieces
  built after that run (006 to 009) have not been through the pair bench.
- Card 004's kill test reads: "dies if a saver that costs in the bench passes both runs: then the gate tells nothing
  the bench does not." `reads.once` reads COSTS in the bench (opus, 3 runs a side, rows since declared leads) and is
  ARMED here. As worded, the card dies. This session's reading, not Max's: the wording was wrong, not the piece. The
  two answer different questions (does the hook fire on its waste and hold its fire; does firing pay), and a saver
  can do the first and fail the second, which is what these rows show. Keep or cut is Max's.
- `--paired` on the real rows (`lean-long` against `bare`, `race-all` against `bare`): TIE on every sheet, and it can
  be nothing else: every task of this map is ONE question, and no split of fewer than 6 questions that part two arms
  can be a WIN. So today no row can show that a piece raised or lowered quality. That is the same gap ticket 18
  names (tasks bare fails some of the time), now with its number: a sheet needs at least 6 questions that part the
  arms, which in practice means a few dozen questions.
- The dupes check named a twin (one `install` body in two new installers): the copy step is now
  `settings_merge.place`, used by all six.

Wave 1 is built. Still owed on it:
- (done, 2026-11-24) a reference solution for the wide task, written by this session and kept as
  `read-task/reference/wide-four.patch` (`rent-csv.patch` is its first part; `same.txt` gives the resume form the same
  patch). `--refs` on `wide-exam.toml`, `wide-resume-exam.toml` and `read-exam.toml`: each grade fails on the repo as
  committed and passes with the reference, 38 seconds, no session. What it costs to keep: an edit near the lines the
  patch touches (in `benchGHM.py`, `checkupGHM.py`, `presetGHM.py`, `seed.py`) makes it "no longer apply", and the
  patch is then made again. The long tasks (`long-task/`) have no reference: they run on C:/Autotrade.3;
- a second reader for 003, 004, 005, 007, 008 and 010 (the two readings done so far found 20 and 18 faults);
- the pair bench for 006 to 009, on the PC;
- every proof: no piece has a bench row, and the long tasks and many-question sheets a proof needs do not exist yet.

## Corrections to what is written above (2026-11-24, after a third second reading: 31 faults, 20 of 53 planted bugs missed)

Kept as corrections, not edited away, so the earlier wording can be seen to have been wrong.
- "`--paired` ... TIE on every sheet, and it can be nothing else: every task of this map is ONE question" is false in
  part. `recall-exam.toml` has 5 questions. What holds: no sheet has 6 questions that part two arms, so no comparison
  can be a WIN yet. On the real rows now: `solo-recall` against `bare`, recall sheet (haiku), the same on 5 of 5; on
  the resume sheet `solo-recall` was right on 0 of 2 phases where `bare` was right on 2 of 2, a TIE by count and a
  lead worth a round.
- The first `--paired` called false verdicts between two identical arms with unequal run counts (the reader measured
  25% at 1 run against 3). It now cuts both arms to the same number of runs a question; 1,000 made-up contests of
  each kind stay under the 5% bound in its selftest. It also pooled an arm's old and new versions and a resumed
  task's two phases; it no longer does.
- "`trim.pointer`, `reads.once`, `reads.outline` read ARMED" was true of a first run only: `reads.once` keeps a
  ledger in the system's temp folder and every later run read BREACHED. The hooks now get a temp folder of their
  own; two runs in a row read ARMED for all three. "Acted" is now a JSON answer that changes something, or exit 2;
  a warning on stdout is not acting and a crash is CRASHED. 27 other kits that install a script have no case.
- The STALE mark floored to whole days and compared the wrong pair of runs; it is now "no run of one side within 7
  days of a run of the other", to the second.
- `budget.count`'s "401, so the address and headers are read" was no evidence (a wrong path gets the same 401). Its
  request is now tested against a stand-in server on the machine; the real counter has still returned no count.
- `--refs` said "the repo as committed"; it reads the folder as it stands, uncommitted edits included.
- After these fixes the planted-bug run was NOT repeated for this batch: the selftests were extended for each
  confirmed fault, and that is all that is claimed.
- A compiled cache file was committed by mistake in `23dc2a9` and removed in the commit after `ba58934`.

## Wave 2 so far (2026-11-24, cloud; built, not proven)

| Card | Piece | Its selftest or a real run shows | Not shown |
|---|---|---|---|
| 018 | `kits/memory/memory.indra` | 20 of 20 planted facts paged by id and none loaded at start; 9 broken forms named; the real `TESTS.md` holds the form, and its always-loaded part is 3,270 of 5,444 bytes | the floor as worded (questions put to a session); whether paging costs more than loading once |
| 019 | `kits/skills/skills.cap` | the cap at its boundary; on the eight language skills: 7 under 8,192 bytes, `longrun` 6,398 over, none names a tool | what those bytes cost a session |
| 020 | `kits/skills/skills.harness` | a harness as a path-scoped rule (its own globs) or a skill; three ways round permissions refused. Tried on three real harnesses: clean-code a rule, SPARK a skill, loki-mode refused | that Claude Code loads the rule only on a matching file (its docs say so; no run here) |
| 017 | `kits/memory/memory.tiers` | two starts print the same bytes, in the list's order; a tier over budget fails the check and is still loaded whole | blind recall against one block; any cache write saved |
| 012 | `kits/tools/tools.connectors` | `deniedMcpServers` and `disableClaudeAiConnectors` written in the documented shape, merged, not doubled | that a start is smaller with it (a paid run) |
| 011 | `benchGHM.py --startgate` (in the bench) | each preset's own start bytes against a budget its json may name. All 41 presets measured: 0 to 4,265 bytes (`deep-read` the most; `race-all` 4,251; `lean-long` 1,338). No preset has a budget yet: that number is Max's or a later round's | the largest part of a start, the tool definitions, which only a real start shows |

Not built: 013 `cache.startfile`, 014 `cache.price`, 015 `cache.tail`, 016 `cache.headless`. What the docs lookup for
them found (code.claude.com/docs, read 2026-11-24 by a helper; not tried in a session here):
- Claude Code already hands a status line `prompt_cache.expires_at` and `recache_tokens_if_cold`, and hands
  SessionStart on a resume `prompt_cache_likely_expired` and `estimated_cache_write_usd`. So most of 014 and of 060
  (`budget.tide`) exists; what is left for a piece is to put that number in front of the session at the moment of a
  costly action.
- A PreToolUse hook may add `additionalContext` for Claude; the documented example pairs it with
  `permissionDecision: "allow"`, which would also approve the call. A warn-only hook must not send "allow": to be
  tried in a session before 013 is built.
- Where a UserPromptSubmit hook's text lands, before or after the prompt, is not documented: 015's premise ("what
  changes sits last") needs a session to check.
- The reference solution was remade once already (the bench changed under it). `--refs` now applies it with one
  line of context, so an edit a few lines away no longer makes it stale; the grade is what catches a wrong placement.

