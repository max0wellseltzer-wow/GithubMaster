# Pieces at their moment: what nobody turned on, waking by itself or on request, 2026-12-24

Max, 2026-12-24: "So the code it cut needs to be implemented into ghm so it can actually be used" and "add it so it is
used semi automatically if not automatically at certain junctures and at certain requests".

The smaller GithubMaster left 160 useful pieces on its shelf (37 that worked and 117 that needed a repair, and what the
repairs split or joined). Why nobody used them was the same for nearly all: each had to be turned on by name, before the moment it is
good for, by someone who knew it was there. The repairs are in the pieces. This page is about waking them.

## How it works

`moments.base` puts ONE hook on each event. The hook reads a table; a row says at which moment its piece wakes, by cheap
signs (the tool, the file's name, the command's words, the words of your request). No row fits: it ends, having started
nothing. A row fits: the piece's own script runs, unchanged, and what it says is passed on. 0 bytes at session start.

- **81 by themselves**, at their moment.
- **46 when asked**: 25 answer a plain question before Claude looks for itself ("which files keep changing?"), 21 say once a session that a
  command exists, because it needs a name filled in or takes long.
- `ghm do "<request>"` asks the same from the shell; `ghm moments` lists all; `ghm moments off <piece>` silences one.
- A piece another hook of the workspace runs already is left to it, so nothing speaks twice.
- A piece slower than 5 seconds rests for the rest of the session; one that breaks is named once and never stops a tool.

On in the preset `keel` (the default) and in the stack `moments` (on top of any other).
To change a row: edit `rows.jsonl`, run `install.py build`, then `install.py --selftest`.

## By themselves

**after Claude used a tool** (`PostToolUse`)

| Piece | Its moment | What it does |
|---|---|---|
| `json.skeleton` | a shell command printed 8 KB or more of JSON | shows its keys, types, counts and the values that differ, and names the file with the whole |
| `reads.search` | Claude asks the same Glob or Grep again | answers with one line when the result is the same |
| `trace.frames` | an output holds a long Python traceback | keeps the project's own frames and the error, counts the library's |
| `trim.ansi` | an output holds terminal colours or a progress bar | takes out the colour codes and the old states of the bar |
| `trim.blob` | an output holds a line no one reads (minified code, base64, hex) | puts a tag in its place and names the file with the whole |
| `trim.diff` | a file is read again after it changed | gives the diff against the copy already read |
| `trim.echo` | a command prints back what Claude just wrote | answers in one line, and prints any line that is new |
| `trim.install` | a package install worked | keeps the warnings and the tally, not the progress |
| `trim.jsonkeys` | a connected app answered with 10 KB or more of JSON | shows its keys, types and first item, and names the file with the whole |
| `trim.paths` | an output repeats the project folder's whole path | shows the paths relative to the project |
| `trim.predict` | a command says what it should print (# expect: ...) | answers 'as predicted' with the line that says so; a surprise comes whole |
| `trim.quiet` | the tests, the lint or a repo check passed | gives one line: passed, the tally, and how many warnings |
| `trim.rare` | a command prints almost what an earlier one printed | gives only what changed, and how to get the whole |
| `trim.shell` | a whole big file is printed with cat or sed | gives its outline with line ranges |
| `compact.lossdiff` | the first prompt or tool call after a compaction | names the tickets, numbers, files and commits of the talk that the summary dropped |
| `timebox.minutes` | the owner starts a message with `timebox: <time>`; later, when that time is up | counts the minutes and tells Claude to wrap up, also in the middle of a long turn |
| `tools.codemode` | the same edit is made in a fourth file | says once: change the rest with one command |
| `stop.decider` | a check passes after Claude edited a file | tells Claude once that it may stop; again only after a check failed |
| `tests.autotest` | after an edit of a Python file, in a project with tests/ and pytest | runs the tests and gives the result in the same turn |
| `docs.commands` | Claude writes a command into a .md file | names each script path that is not there and each /plugin line Claude Code does not take |
| `recall.absent` | a search or a read that finds nothing; the next session's start | tells the next session what was looked for and is not there |
| `ledger.grades` | after an edit to a file of graded claims (`id \| grade \| text \| from: ids`) | names each claim that says more than its weakest source |
| `recipe.bash` | after a command that worked (kept without a word); the third session that runs the same three commands in a row; the owner asks for a script of what was done | offers a script for a chore done by hand again and again, or for this session's commands |
| `route.stoploss` | after each answer a helper reads | tells one helper once that it has read past its cap |
| `coupling.git` | after an edit to a file that usually changes together with another | names up to three files that changed with it in at least half of its commits, once a file |
| `watch.design` | after an edit that writes a raw colour in a project with named colours | names the token that holds that colour, or the nearest one |
| `watch.silence` | after a tool, when nothing was said to the owner for five minutes | asks for one plain line on what is being done and what is left; once a silence |

**before Claude uses a tool** (`PreToolUse`)

| Piece | Its moment | What it does |
|---|---|---|
| `reads.hash` | Claude reads a file part again that has not changed | refuses the repeat and points at the copy already read |
| `trim.generated` | a lock file, minified file or generated code is read whole | gives its first 20 lines and its size |
| `budget.spend` | a call to a paid image, video, voice or 3D service | refuses it until the owner allows a number of calls with `spend: <n>`, then counts them down |
| `spend.abort` | the 41st helper or the 81st web call of a session, or a call past the owner's own .claude/abort.json | refuses it with the count and the file that raises the limit |
| `wip.cap` | a new file is about to be touched while more than twelve of this session's files are uncommitted | refuses it until a savepoint is committed |
| `dry.switch` | the owner types `dry: on` or `dry: off`, and every edit or shell command while it is on | refuses edits and writing commands, lets reading go on |
| `scope.path` | the owner types `scope: <path>`, and each edit while it holds | refuses edits outside that path |
| `guard.fence` | an edit takes out lines that an earlier commit put there on purpose | gives the commit's own words, author and date, once per commit |
| `guard.running` | a shell command stops a process or a service | refuses to stop what this session did not start, until the owner has a say |
| `antigram.base` | before a shell command like one this project recorded as a mistake; and when the owner rules a command out for good | puts the recorded lesson in front of the command; tells how to keep a new one |
| `route.dupspawn` | before a helper is sent | refuses a brief already sent this session when nothing has changed since |
| `graphify.base+repos` | before a new code file is written, where config/repos.txt names other projects | names what another project of the owner already defines under the same name, and where |

**a session starts** (`SessionStart`)

| Piece | Its moment | What it does |
|---|---|---|
| `reads.search` | Claude asks the same Glob or Grep again | answers with one line when the result is the same |
| `trim.diff` | a file is read again after it changed | gives the diff against the copy already read |
| `trim.echo` | a command prints back what Claude just wrote | answers in one line, and prints any line that is new |
| `trim.rare` | a command prints almost what an earlier one printed | gives only what changed, and how to get the whole |
| `scope.onething` | the owner types `one: <the one thing>`, and each new session after that | tells the session the one thing this build must do well |
| `tests.prefetch` | a session starts in a project with tests/ and pytest | gives the failing tests and their reasons; silent when green |
| `acupuncturist.base` | a session starts in a repo where work is stuck: a stale lock, a half-done merge, commits on no remote, a swollen CLAUDE.md | names each blocked point with the one command that frees it, once a day |
| `coroner.base` | a new session starts after one that was cut off, failed or left a question open | says how the last session here ended and what to check first, once; nothing while another session is at work here |
| `pharmacist.base` | a session starts in a Python repo whose declared packages do not match what is installed or imported | names each package that is missing, unused, undeclared or at another version, with the command, once a day |
| `somnologist.base` | a session starts in a repo with worktrees, merged branches or leftover copies nobody woke for days | names each with the command that puts it to rest, once a day; deletes nothing |
| `decide.feedback` | the owner types `feedback: <who> \| <what>` or `fixed: <n>`; a new session while items are open | logs what people said, shows the oldest open items at a start, closes them |
| `packet.delta` | a reply that ends after new commits; the next session's start | tells a new session what the last one was asked and which commits came of it |
| `packet.fix` | the owner types `next: a; b; c` or `fix: <command>`; the next session's start | gives the next session the last commit, the next moves and one command |
| `recall.absent` | a search or a read that finds nothing; the next session's start | tells the next session what was looked for and is not there |
| `recall.diffnote` | a new session after the memory changelog grew | shows the changelog rows added since the last look |
| `ledger.drift` | a session starts and a recorded fact's file has changed since; the owner asks to be told when a file changes | counts and names the recorded facts whose file changed; tells how to record one |
| `owner.todo` | Claude's reply leaves something only the owner can do; the next session starts; the owner asks what is left for them | keeps what Claude asked of the owner, shows it at the next start and on "what do I do", ticks it off on "done 2" |
| `route.focus` | the owner's prompt begins like past sessions did; and at a start, when the table is missing or 12 hours old | names the files those sessions went to; the start learns the table in the background and says nothing |
| `graphify.base+repos` | before a new code file is written, where config/repos.txt names other projects | names what another project of the owner already defines under the same name, and where |
| `watch.ci` | a session starts on a commit whose CI failed | says why CI failed in one line, or that it never ran for billing; once a commit |
| `watch.swallowed` | a session starts after a hook failed without a word | names each hook that failed, how often, and its last error; once |

**the talk is about to be summed up** (`PreCompact`)

| Piece | Its moment | What it does |
|---|---|---|
| `reads.search` | Claude asks the same Glob or Grep again | answers with one line when the result is the same |
| `trim.diff` | a file is read again after it changed | gives the diff against the copy already read |
| `trim.echo` | a command prints back what Claude just wrote | answers in one line, and prints any line that is new |
| `compact.lossdiff` | the first prompt or tool call after a compaction | names the tickets, numbers, files and commits of the talk that the summary dropped |
| `recall.pinned` | a compaction, where notes hold `pin:` lines | puts the pinned lines into the summary request |

**you send a message** (`UserPromptSubmit`)

| Piece | Its moment | What it does |
|---|---|---|
| `budget.cap` | the session has spent more than the limit the owner gave it with `cap: <dollars>` (or in the settings) | takes the limit, and tells the owner once when the session's spend passes it |
| `budget.meter` | a prompt in a conversation of more than 150,000 tokens, and again each 50,000 further on | says what every further turn costs and that a handoff and /clear is cheaper; writes the price file that budget.tide reads |
| `budget.price` | the first prompt of a session asks for what was dear in three earlier sessions | gives the median cost of those sessions and what the cheapest did differently |
| `budget.spend` | a call to a paid image, video, voice or 3D service | refuses it until the owner allows a number of calls with `spend: <n>`, then counts them down |
| `budget.tide` | the first prompt after a pause longer than the cache lives | prices going on against a fresh start, only when the fresh start saves a third or more (needs budget.meter's row on) |
| `budget.window` | a prompt when the five-hour usage window has passed 80% of the week's largest | says once a window how much is used and when it resets |
| `compact.haiku` | a message in a Haiku session that is about to cross 100,000 tokens, where every request costs five times as much | stops the message once and tells the owner to /compact first |
| `compact.lossdiff` | the first prompt or tool call after a compaction | names the tickets, numbers, files and commits of the talk that the summary dropped |
| `timebox.minutes` | the owner starts a message with `timebox: <time>`; later, when that time is up | counts the minutes and tells Claude to wrap up, also in the middle of a long turn |
| `dry.switch` | the owner types `dry: on` or `dry: off`, and every edit or shell command while it is on | refuses edits and writing commands, lets reading go on |
| `scope.onething` | the owner types `one: <the one thing>`, and each new session after that | tells the session the one thing this build must do well |
| `scope.path` | the owner types `scope: <path>`, and each edit while it holds | refuses edits outside that path |
| `nap.outside` | the owner sends a message and files changed since Claude last stopped | names up to five of the files that changed while the session was idle |
| `decide.feedback` | the owner types `feedback: <who> \| <what>` or `fixed: <n>`; a new session while items are open | logs what people said, shows the oldest open items at a start, closes them |
| `decide.voice` | the owner types `voice: <their words>`; a prompt that asks for copy while docs/voice.md exists | keeps the audience's words and points at them when copy is written |
| `goal.four` | the owner starts a prompt with `ramble:` | names the open questions of a ramble (what for, what it looks like, when done, good enough) |
| `packet.fix` | the owner types `next: a; b; c` or `fix: <command>`; the next session's start | gives the next session the last commit, the next moves and one command |
| `recall.again` | the first prompt of a session | hands over the answer an earlier session gave to the same request |
| `recall.situate` | a prompt that the project's notes answer | adds the passages of the notes that match, only when they share telling words |
| `antigram.base` | before a shell command like one this project recorded as a mistake; and when the owner rules a command out for good | puts the recorded lesson in front of the command; tells how to keep a new one |
| `firstlook.refs` | the owner asks for something that is looked at, and references/ holds examples they chose | names the first five references with their shape and says to open the pictures with Read |
| `ledger.drift` | a session starts and a recorded fact's file has changed since; the owner asks to be told when a file changes | counts and names the recorded facts whose file changed; tells how to record one |
| `owner.todo` | Claude's reply leaves something only the owner can do; the next session starts; the owner asks what is left for them | keeps what Claude asked of the owner, shows it at the next start and on "what do I do", ticks it off on "done 2" |
| `recipe.bash` | after a command that worked (kept without a word); the third session that runs the same three commands in a row; the owner asks for a script of what was done | offers a script for a chore done by hand again and again, or for this session's commands |
| `route.focus` | the owner's prompt begins like past sessions did; and at a start, when the table is missing or 12 hours old | names the files those sessions went to; the start learns the table in the background and says nothing |
| `route.reflex` | the owner types a phrase git alone can answer (status, recent commits, unpushed); or comes back after an hour to a session of 150,000 tokens | answers from git with no model request; warns once that the cache has expired and /compact is cheaper |
| `watch.merge` | the owner asks "can I merge", says "merged" or asks to close; and once when the PR is ready | answers from git and GitHub: YES with the steps, or NOT YET with what is missing and who does it |

**Claude is about to end its turn** (`Stop`)

| Piece | Its moment | What it does |
|---|---|---|
| `budget.cap` | the session has spent more than the limit the owner gave it with `cap: <dollars>` (or in the settings) | takes the limit, and tells the owner once when the session's spend passes it |
| `budget.meter` | a prompt in a conversation of more than 150,000 tokens, and again each 50,000 further on | says what every further turn costs and that a handoff and /clear is cheaper; writes the price file that budget.tide reads |
| `assay.order` | Claude stops after it changed or added a test file | names the tests that pass in order and fail in reverse, so lean on another test |
| `gate.still` | Claude stops while the project's own checks fail | sends it back with the failure; when nothing changed since, stops and shows the owner |
| `lift.numbers` | Claude's report gives a measurement | sends it back once with the numbers that nothing in the session shows |
| `lift.tests` | Claude stops after it changed something, in a project with one test command | runs the command; red, or a new test that asserts nothing, goes back to Claude once |
| `lift.todo` | Claude stops with a stub or a TODO in the lines it wrote | names file and line of each, once a session |
| `logs.append` | Claude stops after a log that calls itself append-only lost lines or was deleted | sends it back once with the file and the first lost line |
| `nap.links` | a turn wrote a note whose links lead nowhere | tells the owner, not Claude, how many and the first one |
| `nap.outside` | the owner sends a message and files changed since Claude last stopped | names up to five of the files that changed while the session was idle |
| `packet.delta` | a reply that ends after new commits; the next session's start | tells a new session what the last one was asked and which commits came of it |
| `recall.cited` | a reply's end, where memory.decay keeps count of the notes read | records which notes read were used, for memory.decay's `cold` list; says nothing |
| `shutdown.mine` | a last reply that promises work and ends | sends the session back once: do it now or say why not |
| `ledger.drift` | a session starts and a recorded fact's file has changed since; the owner asks to be told when a file changes | counts and names the recorded facts whose file changed; tells how to record one |
| `owner.todo` | Claude's reply leaves something only the owner can do; the next session starts; the owner asks what is left for them | keeps what Claude asked of the owner, shows it at the next start and on "what do I do", ticks it off on "done 2" |
| `watch.merge` | the owner asks "can I merge", says "merged" or asks to close; and once when the PR is ready | answers from git and GitHub: YES with the steps, or NOT YET with what is missing and who does it |

**PostCompact** (`PostCompact`)

| Piece | Its moment | What it does |
|---|---|---|
| `compact.lossdiff` | the first prompt or tool call after a compaction | names the tickets, numbers, files and commits of the talk that the summary dropped |

**a tool call failed** (`PostToolUseFailure`)

| Piece | Its moment | What it does |
|---|---|---|
| `stop.decider` | a check passes after Claude edited a file | tells Claude once that it may stop; again only after a check failed |
| `tests.flaky` | a test command failed | runs it once more; says so when it passes with nothing changed |
| `recall.absent` | a search or a read that finds nothing; the next session's start | tells the next session what was looked for and is not there |

**the session ends** (`SessionEnd`)

| Piece | Its moment | What it does |
|---|---|---|
| `sleep.runner` | a session's end, where config/night.txt lists jobs | starts the night jobs in their own process |

**a helper starts** (`SubagentStart`)

| Piece | Its moment | What it does |
|---|---|---|
| `route.allowance` | a helper starts | tells the helper how long its reply may be and after how many calls to stop, unless its brief asks otherwise |

## When asked

| Piece | Asked when | What you get | How |
|---|---|---|---|
| `entropy.zlib` | the owner asks which files are too big or generated for Claude to read whole | lists the 20 largest generated, minified and data files, and the rule that shuts one off | answer |
| `budget.dead` | the owner asks what fills or weighs down this session | names the files that were read and never used again, with their share of what was read | answer |
| `cache.hookbytes` | the owner asks what the hooks add to a session | bytes, times and the changing share of what each hook put into this session | answer |
| `cache.probe` | the owner asks whether session starts come from the prompt cache | how much of each of the last six starts was read from the cache | answer |
| `cache.stub` | the owner finds CLAUDE.md too long | a dry run: the sections over 800 bytes, where each would move and which hold rules | answer |
| `cache.twins` | the owner asks whether CLAUDE.md says things twice | each rule that stands twice in the start files, with both line numbers | answer |
| `cache.unused` | the owner asks which parts of CLAUDE.md are never used | each block of start text with how many of the last ten sessions acted on it | answer |
| `tools.mcpgate` | the owner asks which MCP servers are never used | the MCP servers no session called in the last ten | answer |
| `assay.flip` | the owner doubts that a test would notice a wrong result | breaks one line in a copy of the project and says KILLED (the test noticed) or SURVIVED (it did not) | offer |
| `chaos.env` | something works here and fails on another machine | runs the command under another time zone, language, hash seed, home and folder, and names the one that changes its result | offer |
| `lift.dupes` | the owner asks which tests say the same thing twice | groups the tests whose bodies are the same but for their own names | answer |
| `lift.second` | the owner wants the work read by a second pair of eyes | packs the ask and the whole change into one file for ONE cheap helper to read | offer |
| `lift.snapshot` | a big change is asked for that must break nothing | names each test that passed at the save and fails or is gone now | offer |
| `lift.triage` | a test run is red in a project that keeps a list of known failures | splits the failures into new ones and ones on the list | offer |
| `rerun.ci` | Claude has just read the log of a red CI run | runs each failed test once here: REAL (fails here too), PASSES here (rerun CI once) or MISSING | offer |
| `run.fixtests` | the owner wants failing tests fixed in a session of their own | one small headless session (it costs money) fixes the code; says FIXED, NOT FIXED or TESTS TOUCHED, with the price | offer |
| `doctor.cloud` | the owner asks which hooks, servers or status line do not run in a cloud session | lists every hook, MCP server and status line of the repo and whether it runs in a cloud session | offer |
| `guard.canary` | the owner asks whether the guards still work | gives each guard the bad input it exists for, in a throwaway repo, and names one that lets it through | offer |
| `guard.sentinel` | the owner asks which hook keeps blocking ordinary work | gives every guard of the repo ordinary work and names each one that refuses it | offer |
| `nap.stale` | the owner asks which cards have gone untouched | lists the cards with no commit in 30 days, oldest first | answer |
| `index.cold` | the owner asks which folders nobody has touched for a long time | lists the folders with no commit in a year; it writes nothing | answer |
| `index.count` | the owner asks how many tokens a file or text is | counts a file's real tokens (one small model call a file) | offer |
| `index.design` | the owner asks whether colours, fonts or sizes have drifted | lists the colours, fonts and sizes in use and names near-twins | answer |
| `index.hash` | the owner asks what changed since a named job last ran | names the files new, changed or gone since the job marked them | offer |
| `index.sessions` | the owner asks what an earlier session said | finds the lines of past sessions that hold the words, with session and turn | answer |
| `recall.blindspot` | the owner asks which of their questions no note answers | lists past sessions' first requests that no note covers | answer |
| `recall.dupe` | the owner asks whether notes repeat or contradict each other | pairs notes that say the same, keys with different numbers, dead links | offer |
| `recall.symbolcheck` | the owner asks whether the notes still match the code | lists code names in memory/ and docs/ that stand in no code file any more | answer |
| `guide.pc` | the owner asks for the commands to run on their Windows PC | turns each step into one PowerShell 5 line that first goes to the repo folder and stops anywhere else, or refuses it with the reason | offer |
| `ledger.record` | the owner asks to keep the result of a run or an experiment | keeps a run in config/ledger.md, summed per variant; `decide ... --decided X --because Y` keeps what was chosen and why | offer |
| `ledger.tries` | the owner asks which variant won | the surest variant of each task, with how many were tried | answer |
| `recipe.skill` | the owner asks to keep what was just done as a skill | drafts the skill from the transcript (your prompts in order, tools, files made) into docs/skill-drafts/, never over an older draft | offer |
| `route.card` | the owner asks to remember what was learned about a file or folder, in a repo with fractal cards | puts one checked line on the card of a file or folder; a missing file or a false quote refuses it | offer |
| `route.helpcost` | before a helper is started from the shell with `claude -p` | the same start line through this wrapper leaves its model, tokens and cost in .claude/state/helper-ledger.txt, a failure too | offer |
| `gravity.fanin` | the owner asks which files the rest of the code leans on | lists the 15 files most others import | answer |
| `mirror.agents` | the owner asks for an AGENTS.md, or for other agents to follow the same rules | prints the block for AGENTS.md: the rule files, what is denied or asked first, and the checks; it writes nothing | answer |
| `orphans.unref` | the owner asks which files nothing uses | lists tracked files no other file names: a question, not a verdict | answer |
| `page.cta` | the owner asks whether a page leads its reader to the button or form it is for | for each section: does it hold the page's main action, point elsewhere, or end dead | offer |
| `page.ship` | the owner asks whether a web page can go out; and before a command that publishes one | finds dead links, missing pictures, localhost links and placeholder text in a site folder; exit 1 on a FAIL | offer |
| `page.stranger` | the owner asks how a page reads to someone who has never seen it | reads the page as a stranger does: what is it, what do I do, why believe it, can everyone read it | offer |
| `watch.age` | the owner asks how old the code is, or which parts are oldest | the median and oldest age of the lines in each top-level folder | answer |
| `watch.authors` | the owner asks who wrote or knows which part of the code | the main author of each folder and their share of its lines | answer |
| `watch.churn` | the owner asks which files keep changing | the files changed in the most commits of the last 90 days, and those edited again in the last ten | answer |
| `watch.retro` | the owner asks what happened in the project this week | the last seven days on one screen: commits, reverts, most touched files, biggest commit, new to-dos (--days 30 for a month) | answer |
| `watch.reverts` | the owner asks what was tried and taken out again | lists the reverts in git's history, also the silent ones that no message names | answer |
| `watch.todos` | the owner asks which TODO or FIXME marks the newest commits left in the code | the TODO, FIXME, XXX and HACK lines added in the last ten commits that still stand in their file | answer |

## Left out (33), and why

| Piece | Why |
|---|---|
| `claims.numbers` | lift.numbers does the same for measurements alone, with fewer honest replies stopped; two of them would hold one reply twice |
| `agent.lead` | cuts Claude Code's own system text, MCP and web tools at the start (not a moment), and whether work gets worse without them is not settled; deny.tools keeps the text |
| `briefs.style` | an output style: start text for the whole session, not a moment; caveman.core gives the same terse answers for less |
| `budget.count` | needs an API key, so on a plan sign-in it can only say 'not counted'; index.count counts without one |
| `budget.stop` | cache.handoff does the same at a fixed 290,000 tokens with no meter and no limit to set by hand |
| `compact.seal` | silent without packet.handbrief and a mark set by hand, and the handbrief keeps the last task only; cache.handoff has the packet written first. Its line now says so |
| `plugins.drift` | serves only GithubMaster's own plugin builds |
| `protocol.style` | works, but it is a style the owner chooses for a whole session (start text) and its check means nothing without that text |
| `skills.harness` | an installer that turns one file into a late-loading rule or skill: no moment to wake at, and it writes into the repo |
| `skills.shelf` | changes settings and start text; hiding one of the skills makes every request bigger, and two sessions are enough to hide all |
| `spend.attrib` | tells the owner a split by folder after every turn that asks nothing of them, and is blind to files read in the shell; budget.dead names the files that weigh |
| `tools.cloudcut` | denies tools at the start (not a moment), one of which a cloud session needs to watch a pull request; tools.core cuts the same and more |
| `tools.noskill` | changes the tool list at the start and makes it 9,344 bytes bigger, since the skill text moves into the Workflow tool; tools.core denies both |
| `lift.antigram` | antigram.base keeps the same reminders and learns them from the owner's own words |
| `lift.delta` | a rule for GithubMaster's own installers; mended, and wants one line in GithubMaster's config/checks.txt, which only the owner changes |
| `lift.spark` | NOT SETTLED: 1,922 bytes of start text, no moment; needs one paid pair of runs |
| `run.long` | one word at the start of a message would start a second headless session, and what that gives with a real model is not measured |
| `guard.grades` | it serves only GithubMaster's own bench: in any other project results.jsonl is an ordinary file name, and it refuses a program that writes its own output there |
| `unsaved.push+ask` | it pushes the work to a remote by itself, which the owner must choose; the change it needs is in unsaved.push's own script, and unsaved.push tells the owner the same without an extra turn |
| `glossary.compile` | not settled: whether Claude turns the codes back into right paths needs a paid test; a small saving, and it tells every session a list |
| `index.synapse` | not settled: whether habits can be learnt needs a replay on 50+ real prompts; a file-name match gave the same answers |
| `memory.commitclock` | works only on a facts file its owner names and stamps by hand, and a squash merge hides true facts; memory.clock keeps dates, which survive one |
| `packet.handbrief` | it is a setting (GHM_PACKET=brief) of packet.state, not a moment, and its layout loses the end of the task and the last words, which packet.state keeps |
| `recall.edges` | not settled: the repeated best passage needs a paid test, and it gives Claude less text |
| `recall.focus` | recall.situate is the same hook and script and picks the right section where headings repeat; its missing least score is mended here, in the shared script |
| `recall.sugram` | no moment of its own: it runs inside recall.situate's hook, switched on by a "glossary" line in .claude/recall.json |
| `sleep.cards` | not settled: it needs the same question word for word in two sessions, and nothing shows its card to Claude |
| `sleep.rent` | serves only GithubMaster's own bench: it reads the test ledger config/ledger.md |
| `flow.split` | it brings four skills, and a listed skill is start text in every session; the stack that holds it stays the way to it |
| `ledger.warm` | reads only GithubMaster's own bench usage file (its row keys, its transcripts); no other project has one |
| `meter.glance` | a status line on the owner's screen, set in the settings; it acts at no moment and Claude never sees it (its false trips count is mended) |
| `route.pool` | not settled: whether one helper a folder beats a single helper needs a paid run; Claude Code can already send several at once |
| `route.door` | an MCP server that answers only about GithubMaster and costs 420 bytes at each start; the shell command `ghm` gives the same answers |

## Measured, no paid run

Real Claude Code 2.1.358 with a scripted model, so every hook ran for real and no answer was bought. "Cost" is input tokens
counted as they are billed (cache reads at a tenth), so it says what the pieces add or save, not whether answers get better.

| | cost of 38 everyday steps | cost of 41 steps full of trouble | refused wrongly | time a step |
|---|---|---|---|---|
| nothing else installed: without, with | 262,610, 264,664 (+0.8%) | 823,593, 691,774 (-16%) | 0 | +0.2 s |
| `keel` with its repairs of the same day: without, with | 113,396, 115,053 (+1.5%) | 598,081, 557,287 (-7%) | 0 | +0.2 s |

- The everyday rise is one step: `git show` on the commit that set the pieces up lists their files. The steps after it repeat it.
- "Trouble" is a file read three times, a test that keeps failing, an edit going back and forth, coloured output and big JSON.
- Each of the 127 also has its own case, in which its moment comes and it does its job, and one of honest work beside it, in
  which it stays quiet: 127 of 127, together, through the one hook.
- 32 ordinary requests wake none of the tools that answer on request; each one's own example wakes it.
- Hook time on Linux, 4 cores: before a tool 65 to 170 ms, after one 90 to 150 ms (550 when the edit runs its tests), a prompt 200 ms, the
  end of a turn 400 to 500 ms, a start 1.1 s.

## Not known

- Whether answers get better with a real model. That needs paid runs, and none was made.
- Windows starts each piece as its own process where Linux and macOS copy a warm one, so it is slower there; not timed.
- Real GitHub answers (a stand-in `gh` gave them), real npm, a real merged code graph.

