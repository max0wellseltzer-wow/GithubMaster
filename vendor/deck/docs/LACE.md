# The lace: braces that take work off the model

Every Claude Code hook event Deck sees runs through `deck/lace/`. A brace is one small standard-library module that
answers, refuses, rewrites or adds a line so the model spends fewer turns. Each brace's docstring says what it removes,
how it decides, and how to get past it. Braces fail open: an error in one is logged to `DECK_HOME/lace/errors.log`
and the call goes on as if the brace were not there. Deck's own refusal or block always wins over a brace.

## Switches

- `deck lace` lists every brace, whether it is on, and why the off ones are off.
- `deck lace on NAME` / `deck lace off NAME` (Max only). `deck lace off all` turns the whole lace off.
- Kill switch for one shell or one session: `DECK_LACE=0`.
- Soft mode: config `"lace_soft": ["planfirst", ...]` makes a listed brace say its refusal as one line of context
  instead of refusing or sending the session back.
- Skip a decided check once: `DECK_FRESH=1 <cmd>`. Talk to the model past the front desk: start the prompt with `?`.
- `deck lace fired` counts what each brace did and the turns it saved; `deck lace alarms` flags a brace that fires
  too often; `deck lace errors` shows failures; `deck lace census` shows where turns go
  (classes: orient, read, edit, check, recheck, retry, poll, clerk, run, git, agent, mcp, shell, plan, other; the
  calls left in other are listed by tool or first word).

## Braces

| Brace | What it does | Default |
|---|---|---|
| `heldgate` | prompts the model has nothing to add to are answered by Deck, and the model never runs (zero-token turns). | on |
| `echo` | a question already answered on these exact files is answered again from the record; the model never runs. | off: it changes what Max gets back for a repeated prompt (a re-ask may mean try again) |
| `scaffold` | brain's ready-made steps for a kind of task (its .brace files) reach sessions in every repo. | on |
| `frames` | a Python traceback comes with the source around each of its frames in this repo; no Read turn needed. | on |
| `symbols` | names in a prompt are resolved to file:line and signature, so the session need not search for them. | on |
| `clerk` | a task's steps tick themselves from evidence, so the session does not spend a call on `deck step-done N`. | on |
| `maxonly` | the commands that steer every session ask Max, instead of trusting the model to remember they are his. | off: asks Max a permission question: an unattended cloud session would wait on it |
| `twins` | a Read of a file whose bytes equal a file already read in this context (`X.md` and `X 2.md`) is refused once; repeat the call to read it anyway. | on |
| `orient` | before a session's first edit, a shell dump of files its prompt did not name (`cat README core.py api.py`), or a walk of the whole tree (`find .`), is refused once; repeat to run it (scenario tests, Block B). | on |
| `drift` | a session whose last 3 writes were notes, plans or handoffs and none moved the work is told once (Max's goal-drift detector). | on |
| `res_judicata` | a check already decided on these exact files is not tried again (law: a matter judged stays judged). | on |
| `editfix` | an Edit whose old text is off by whitespace lands on the first try; one that matches nothing comes back | on |
| `gauge` | an edit that would leave a Python, JSON or TOML file unparsable is refused before it lands. | on |
| `negcache` | a search that found nothing on these exact files is not run again. | on |
| `residency` | a file the model read in this context, unchanged since, is not read again. | off: Claude Code itself added, then removed, the same re-read dedup (v2.1.86 -> v2.1.317); unmeasured here |
| `polltrap` | a session polling a command by hand is told to wait in one call instead. | on |
| `laws` | the finish rules a repo writes in CLAUDE.md become checks Deck runs itself, not reminders the model keeps. | on |
| `speechact` | the promises, questions and assumptions in a session's last message are filed in Deck by code. | off: writes seeds, questions and notes into the shared state; its precision is not measured yet |
| `certs` | a claim in the final message that carries a command is checked by running the command, not by trust. | on |
| `doneproof` | a reply that says done/fixed while its last code edit was never run since is sent back once: run the worst edge case, or say "unverified" (docs/NEURAL-LACE-BRACE.md). | on |
| `planfirst` | a prompt that lists 3+ asks: the first edit is refused once until the asks are written as steps (TodoWrite or a numbered reply); repeat the edit to skip. | on |
| `reprofirst` | a prompt that reports a fault (fix, bug, fails, crash ...) without pasting the failure: the first code edit is refused once until something has run to show it. | on |
| `askcover` | at Stop, a file the prompt's list named that this session never wrote, and the reply does not mention, sends the session back once. | on |
| `redlast` | a "done" reply while the last Bash run failed (PostToolUseFailure) and nothing has run clean since goes back once. | on |
| `callers` | an edit that changes a function's parameters gets its call sites (`git grep`, at most 12) as one line of context. | on |
| `subproof` | a subagent that says done with its code unrun, or after a failed run, is sent back once (SubagentStop; needs agent_id on the event, UNVERIFIED live). | on |
| `hedgecheck` | a reply that says unverified while the code ran clean after its last edit: one line to Max (never sends back). | on |
| `intentions` | "when X comes up, remember Y" is kept by code and said at the moment X comes up. | on |
| `speedbugs` | targets set on the gauge (tests >= 150, warnings <= 0), and one gauge line when a reading moves. | on |
| `turnmeter` | a session that has used as many tool calls as most past sessions needed is told to wrap up. | off: a fixed turn cap cost about 5 points of solve rate in the study it comes from; wait for the census |
| `supervisor` | a session that hits the same failure again and again without touching a new file is told to stop. | on |
| `antidote` | an error seen before comes back with the fix that worked last time (immune memory for failures). | on |
| `cells` | the session as a spreadsheet. A cell is a named read-only command; its value is computed, not remembered. | on |
| `capsule` | Bash sequences that sessions keep typing by hand become proposed Deck strings, mined from real runs. | on |
| `reflex` | after an edit, start the check the session almost always runs next, before it asks. | on |
| `transpose` | one edit, told once, applied everywhere the same text sits (output tokens are the dearest kind). | on |
| `screen` | text the agent did not write (a page, a file, an MCP result) is read for injected instructions; a strong hit arms a block on sending secrets out until Max runs `deck router screen clear`. | on |
| `egress` | secrets in an outbound call are refused; personal data (e-mails, phones, cards, SSNs, IBANs) is refused once; one address is told to Max. | on |
| `subroute` | a subagent call with no model goes to the cheapest model its ask needs (routine: haiku, other languages: at least sonnet, hard: the session's own). | on, shadow: logs only until `deck router mode act` |
| `misroute` | a routed-down subagent that comes back failed is retried one model up; tiers that fail too often get a higher floor. | on (acts only in act mode) |
| `think` | a hard ask on low effort, or a routine one on xhigh, gets one line to Max (never the model), once per session. | on |
| `atlas` | a session starts (and resumes after a compaction) with a map of its repo: folders, what each holds, files changed lately. | on |
| `preload` | files a prompt names come with it: a small file whole, a big one as an outline with line numbers. | on |
| `offer` | names the Deck tool that fits at the moment it fits, once per session, one line: `deck_recall` when a prompt looks back, `deck_note` when it asks to keep something, `deck_handoff` when it wraps up, `deck x find` after 3 look-around calls in a row, `deck run NAME` when a shell command is a step of a saved string. `deck lace uptake` shows each offer said/followed. | on |
| `census` | counts where a session's model turns go, so every other brace can be weighed in turns and dollars. | cli only |
| `uptake` | which Deck features real sessions used (start text, MCP tools, `deck` commands, brace verdicts, offers followed) and which never; subagent transcripts apart; how often the keeper found the live link down; every handoff written and whether a later session started with it. Max's PC, 14 days to 2026-12-06: 11 of 333 sessions called Deck, 22 of 27 braces never acted (the live link was down). | cli only |
| `prophet` | replays transcripts: could the turn before have predicted the next fetch (grep then read, read more of a file, read a file a failure names, re-run the check after an edit)? Prices each rule: saved context re-reads vs the added text re-read on every later turn. Same PC, 20,315 tool turns: no rule pays (best: read-more, 9% precision), so none is built as a brace. | cli only |
| `tactics` | the model names a change to Python code, an engine performs it (no hook handlers; cli only). | cli only |
| `drill` | plants the fault each brace exists to catch (in a throwaway repo under a temporary DECK_HOME) and next to it a harmless call, then grades the brace: ARMED (caught, noise quiet), DEAF (missed the plant), BREACHED (acted on the noise), BROKEN (raised), UNCUED (works, never fired live), UNPROBED. `deck lace drill [--json] [NAMES]`; exit 1 on DEAF, BREACHED or BROKEN. Uptake says a brace never acted; drill says whether it could. | cli only |

## Commands the model can use

- `deck q SOURCE [FIELD OP VALUE]... [by F] [count] [last N] [fields A,B]`: one question to Deck's records
  (tasks, runs, sessions, journal, fired...) instead of reading JSON or logs.

- `CLAIM all tests pass :: python3 -m unittest discover -s tests -q` in a final message: `certs` runs the command
  and sends a false claim back.
- `deck lace polltrap wait [--every S] [--timeout S] -- CMD`: one call instead of polling (exit 0 on change, 3 on
  timeout).
- `deck lace transpose show ID` / `apply ID`: apply the same edit wherever the same old text sits.
- `deck lace tactics rename OLD NEW` / `add-param FUNC NAME=DEFAULT` / `drop-import NAME`: compile-checked, rolled
  back on failure.
- `deck lace drill [--json] [NAMES...]`: plant each brace's fault in a throwaway repo and grade it; exit 1 when a
  brace is DEAF, BREACHED or BROKEN.
- `deck lace cells set NAME -- CMD` / `show`: named read-only values computed by Deck.
- `deck lace speedbugs set NAME VALUE --min|--max`: a target; one line when a reading crosses it.
- `deck lace intentions add CUE TEXT` (CUE: `file:GLOB`, `cmd:RE`, `fail:RE`, `prompt:RE`): said when the cue
  comes up.
- A prompt that is only `run NAME [K=V]...` for a string autorun allows is started by Deck (heldgate); the model
  is not asked.
- `deck lace scaffold TASK WORDS`: the brain brace a prompt would get.
- `deck lace capsule mine` / `install NAME`: hand-typed Bash routines become proposed strings; Max installs them.
- `deck bt NAME [--dry] [K=V]...` / `deck bt check`: a behavior tree (deck/trees/, DECK_HOME/trees/) runs strings
  with `seq`, `sel` (fallback), `retry`, `invert`, subtrees and `when` conditions (file: nofile: repo: env: where:
  ok: failed: q: not:), with no model. Flow steps take the same parts: `{ run = "A", fallback = "B", when = "C" }`
  or `{ tree = "NAME" }`, and `deck next --go` runs them (a false `when` skips the step). Log: `deck q trees`.
- `deck cascade "Q" [--check C] [--rungs haiku,sonnet,opus] [--fresh]` / `stats`: the cheap model answers first;
  a check in code (`any`, `json[:K,..]`, `re:P`, `py`, `agree`, `string:NAME`) decides; the next rung only when it
  fails. Child calls carry DECK_TEACHER_CHILD; caps: 20 calls an hour, config `cascade_day_usd` (1.00) a day;
  a passed answer is reused 24 h; a rung that failed a check kind 4 of its last 5 is skipped. Log: `deck q cascade`.

## Speed

Measured on the test machine: pre-tool Edit 1 ms, pre-tool Bash check about 10 ms, post-tool Edit about 5 ms. The
repo root is memoized for 60 s, the config is cached by path, mtime and size, and no brace keeps state in memory that
another session could see.

## Slot options (deck/sessions/live.py)

- Gap release, `DECK_GAP` (30 s): a holder with no write for that long while someone waits passes the slot.
- Park, `DECK_PARK` (120 s): a queued write waits in the pre-tool hook instead of being refused.
- Commit scope, config `"slot_scope": "commit"` (off): edits only claim their files for the open turn; git moves
  (commit, push, merge, reset) still take the slot. A cycle, or a claim with no write for `DECK_FILE_HOLD` (120 s),
  is broken. Simulator (`bench/coord/slot_gap.py`), 8 sessions in one repo: 150 -> 376 writes/h.
- Cloud installs (`CLAUDE_CODE_REMOTE=true`) use command hooks, so Deck and the lace run without a live link;
  `--http-hooks` keeps http.
