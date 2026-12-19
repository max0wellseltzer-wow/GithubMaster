# Ground note: bench (how saving is proved, and what 0 tokens can prove)

Reader: bench. Scope: <repo>/workshop/bench, the recipes, applyGHM.py, makeGHM.py, the preset JSON.
Read-only on repos. One accident: my background `--startload` run appended one row to usage.txt (see Traps). I stopped
the process and restored usage.txt from git (`git checkout`); `git status` shows it clean again.

## What exists

| name | what model work it replaces or avoids | Claude Code event or command it runs on | mechanism in one line | measured effect with its source, or "not measured" | evidence |
|---|---|---|---|---|---|
| `--exam <repo>` | nothing saved; it PRICES a preset: cost per RIGHT answer | command; spawns `claude -p` per question | one fresh headless session per question, repo's own settings only, answer graded by code | median cost_list_usd $0.0198 over 8,213 exam rows (mean $0.0811, max $5.09); sonnet 5,143 rows, haiku 2,911 | <repo>/workshop/bench/benchGHM.py:871, 894 ; usage.txt (counted by me) |
| `--arm <preset>` / `--arm <preset>~<piece>` | a preset's claim to save | command | same question sheet under bare, preset, and leave-one-out arms; one JSON row per question per arm | 1,094 bare rows, 845 lean-long, 318 x-apex (usage.txt) | <repo>/workshop/bench/benchGHM.py:16 ; <repo>/workshop/build/recipes/bench-arms.md:15 |
| `--startload <repo>` | nothing saved; MEASURES what a session carries before anyone types | command; 7 one-turn `claude -p` sessions, one per switch | each switch (full, no skills, no MCP, no user settings, no hooks, six core tools, per-machine sections moved) is a session; input = input + cache write + cache read | `full` = 19,976 start tokens, $0.003997 (haiku). Only part 1 finished before I stopped it | <repo>/workshop/bench/benchGHM.py:2248, 2255, 2272, 2278 |
| `--hindsight [N]` | tool outputs the hooks would have replaced; calls they would have refused | command; reads transcripts; NO session, NO tokens | every recorded tool call is replayed through each hook's own `reply()` with its real input and result; bytes counted, times API calls after it ("carried") | 17 transcripts, 37 calls, shell+Read results 181,771 bytes (~45,442 tokens). trim.pointer: 9 outputs, 65,914 bytes (36.3%), ~324,271 token-calls carried; trim.novel: 2, 21,541 bytes; trim.blob: 1, 3,579 bytes; the other 8 hooks: 0 | <repo>/workshop/bench/benchGHM.py:2393, 2405, 3069 ; run output (below) |
| `--odds` | a human judging "is this saving chance" | command; reads usage.txt; no tokens | per-piece exact test over all its questions, then Benjamini-Hochberg across pieces | ran: 277 comparisons, 134 pieces and presets, 32 distinct bare samples; e.g. lean-long 38 questions, 162 with vs 277 without, +43%, chance 0.0001; x-apex 19 questions, +82%, chance 0.0001; BH expects ~4 of 39 called to be wrong | <repo>/workshop/bench/benchGHM.py:2119 (docstring) ; run output |
| `--rent` | keeping a piece that costs more than it saves | command; no tokens | each `<preset>~<piece>` arm against `<preset>` on the same question, model and phase; "RECEIPT" only if dealing the runs apart is rare | not run this session | <repo>/workshop/bench/benchGHM.py:2189 |
| `armsGHM.py` | picking a winner by eye | command; reads usage.txt; no tokens | ranks arms by mean cost; a winner must have EVERY run RIGHT; cost = lead + helpers | not run this session | <repo>/workshop/bench/armsGHM.py:8 |
| `nextGHM.py` | deciding the next bench run | command; reads usage.txt; no tokens | Beta(right, wrong) for RIGHT rates, log-normal for cost, Monte Carlo: P(best), expected overpayment, value of one more run per dollar | ran: 26 sheets, 1 settled, $201.33 already spent; 60 arm-sheet pairs rest on rows older than their pieces; top pick: x-apex on headroom-exam.toml sonnet, $0.445 a run | <repo>/workshop/bench/nextGHM.py:1, 29 ; run output |
| `evolveGHM.py bet / settle / show` | an edit to a piece being judged by its own story | command; writes changes.txt only | a bet (evidence, cause, fix, questions at risk) is hashed BEFORE the edit; settle counts only rows of the new pieces_sha | ran `show`: "no bets yet"; changes.txt holds only its header | <repo>/workshop/bench/evolveGHM.py:29 ; <repo>/workshop/build/recipes/bet-then-settle.md:13 |
| `makeGHM.py check-preset` | a human checking a preset draft by reading it | command; no tokens | lints one preset file: JSON valid, keys in PRESET_KEYS, name = file stem, pieces exist, workflow under 900 bytes, outside entries shaped, no TODO; use/ also needs `measured` and a README row | not run this session | <repo>/workshop/build/makeGHM.py:429, 462 ; <repo>/loadout/presets/use/lean-short.json (keys) |
| `makeGHM.py promote` | moving a preset to use/ without a bench row | command | refuses unless `measured` is set and is not "not measured"; adds the README row; moves the file | not run this session | <repo>/workshop/build/makeGHM.py:481, 491 |
| `applyGHM.py <repo> <stack>` | a session typing the install and config steps | command; `--plan` prints and installs nothing | installs stacks/<name>.txt pieces in order, each by its own install.py; records config/stack.txt; `--with` / `--without` lines are kept | not run this session | <repo>/loadout/applyGHM.py:10-12, 62, 142, 238 |
| `STACKS.md` (generated) | nothing; it is the per-stack cost table | generated by benchGHM.py | whole-event timing in throwaway folders; read-at-start bytes; per shell command; per edit; per reply end | seed alone: 2,964 bytes (~741 tokens) read at start; knowing: 10,720 bytes (~2,680 tokens), 4,181 bytes per subagent | <repo>/workshop/bench/STACKS.md:7, 11, 13 |
| `--meter <repo>` | nothing; times each hook | command; prints only | each hook run N times in a throwaway git worktree; median ms | not run this session | <repo>/workshop/bench/benchGHM.py:446 |
| `--selftests` | nothing; checks each piece | command | each piece's own selftest in one temp folder | not run this session | <repo>/workshop/bench/benchGHM.py:545-546 |

## Facts about the claude binary and the exam command (what I checked)

- `which claude` = /opt/node22/bin/claude. `claude --version` = `2.1.336 (Claude Code)`. It runs here.
- The exam command line, from exam_ask (benchGHM.py:894-900), is:
  `claude -p <prompt> --model <model> --setting-sources <sources> --allowedTools Bash PowerShell Read Grep Glob [Edit Write if build] --output-format stream-json --verbose --max-turns 20 (200 if build) [--resume <id>] --strict-mcp-config [--mcp-config .mcp.json | --disable-slash-commands] [--settings <json>]`, run with cwd=repo, env = os.environ + preset env, timeout 1800 s (7200 s for build), stdin DEVNULL.
- Defaults: `--model haiku` (benchGHM.py:2993), `sources="project"` (exam_ask signature, line 871).
- Start-session command (benchGHM.py:2257-2258): `claude -p "Reply with the single word OK." --model <m> --output-format stream-json --verbose --max-turns 1 --no-session-persistence <extra>`.
- Auth in this container: no ANTHROPIC_API_KEY is set and there is no ~/.claude/.credentials.json (checked with `test`, values not printed). A haiku `-p` session nevertheless returned a result here (the `full` startload row above), so auth exists by some other route. NOT IN CONTEXT: which route.
- Cost of one exam run: median $0.0198 over all exam-like rows in usage.txt. Recent nextGHM picks: lean-long on p13.toml haiku $0.018; bare on p13.toml haiku $0.035; lean-long on long-exam-5m.toml sonnet $0.169; x-apex on wide-exam.toml sonnet $0.156; x-apex on headroom-exam.toml sonnet $0.445 (nextGHM run output).
- Transcripts for --hindsight: `Path.home() / ".claude" / "projects"`, rglob `*.jsonl`, sorted by mtime (benchGHM.py:3069). Here Path.home() = /root, so the folder is /root/.claude/projects. COUNT: 17 `*.jsonl` (find on that folder). A find on /home/user/.claude/projects gives "no such folder": the bench does not read /home/user.
- Exam sessions are DELETED after the run unless `persist`: exam_ask calls forget_session (benchGHM.py:855, and the `if not (persist or session)` line in exam_ask). So an exam's own session is not in --hindsight's input.

## Mechanisms worth copying

1. Replay, don't guess (hindsight). Each recorded tool call is handed to each hook's `reply(told, ...)` with the recorded `tool_input` and `toolUseResult` as `tool_response`; the hook answers in its own protocol (`hookSpecificOutput.updatedToolOutput`, `permissionDecision: deny`). The tally counts: acted (output shorter than the original), bytes kept out, refusals, and `carried` = bytes kept out x number of later assistant API calls in the same context, until a compaction (benchGHM.py:2405-2500; the later-call count is built backwards over the events, 2430-2440). Each hook is run ALONE. Edits are replayed on a temp copy of the file as it was (`originalFile`). Repo evidence: benchGHM.py:2421 (import per hook), 2446 (temp dir per transcript), 2478-2487 (the PreToolUse and PostToolUse calls).
2. Grading by code, not by a model: the exam's own code grades each answer (`exam_truth` benchGHM.py:1024, `exam_grade` :1040 with a tolerance). benchGHM.py:14 says "its own code grades them". This is the "0 tokens judge" piece for question sheets.
3. Price per RIGHT answer, with a Bayesian overpayment measure (nextGHM.py:1-16): P(best), expected loss of picking the leader now, and value of one more run per dollar. It is code that tells the next dollar where to go; it spends nothing.
4. Multiple-comparison control for savings (odds): exact per-question tests merged per piece, then Benjamini-Hochberg across all pieces (benchGHM.py:2119-2128). Output row example: `lean-long | 38 | 162 / 277 | +43% | 0.0001 | SAVES`.
5. Leave-one-out arms `<preset>~<piece>` (bench-arms.md:15) to get a piece's receipt (`--rent`).
6. Bet before edit (bet-then-settle.md:9-11): a bet's evidence, cause, fix and at-risk questions are written and hashed before the edit; settle counts only rows whose pieces_sha is new and after the bet (evolveGHM.py:20-29).
7. Preset lint before benching (check-preset) and a promotion gate (promote refuses while `measured` is empty: makeGHM.py:491).
8. Preset JSON shape (use/lean-short.json, the same keys in experiments/x/x-apex.json): `name` (must equal file stem), `for` (one sentence; promote uses its first sentence as the README row), `pieces` (list of "<kind>/<thing>/<variant> [args]" strings), `env` (dict of env vars), `settings` (dict merged into settings), `judged` (dict: a setting -> its measured note), `workflow` (list of strings, <= 900 bytes, shown at start), `outside` (list of {needs: "plugin:..." or "hand:...", how}), `leaves_out` (string), `measured` (string; required for use/). Keys: makeGHM.py:54-56. x-apex adds `settings.permissions.deny`.
9. Recipe loop (bench-arms.md:9-20): question sheet with code-checkable answers, arms vs bare, rank by cost with "a winner must be RIGHT on EVERY run" (armsGHM.py:8), run each arm more than once.

## Limits and traps

1. STARTLOAD WRITES usage.txt BY DEFAULT. `startload(repo, model, record=USAGE)` (benchGHM.py:2278) appends one JSON row per part (line 2291) to usage.txt, and usage.txt's own comment says "never edited" (benchGHM.py:97). The brief's "read-only" run was not read-only. I hit it: one row appended (t 2026-12-04T04:16:03, part full). I killed the process (exit 144) and ran `git checkout -- workshop/bench/usage.txt` after confirming the diff was that single row. A lace tool that calls startload must pass record=None.
2. Each startload part is a real billed haiku session (`--max-turns 1`). Not free; small (the one I saw cost $0.004).
3. Exam sessions are deleted after the run (forget_session), so --hindsight never sees them. Hindsight sees only ordinary sessions.
4. Hindsight is a FLOOR on turns saved, not a measure: refusals change nothing downstream (benchGHM.py:2414). Each hook is alone, so combined effects are not shown.
5. Hindsight only knows hooks that are in its HINDSIGHT dict (benchGHM.py:2393-2396): 11 hooks, all trim/reads/breaker/loop. A new hook must be added there by hand.
6. Variance is large. lean-long long-task cost was $0.211 in one run and $0.545 in another (bench-arms.md:5). One run proves nothing (bench-arms.md:20: run each arm more than once).
7. Rank rule: a cheap WRONG run is a loss, never a saving (armsGHM.py:8; bench-arms.md:17).
8. `--rent` and `--odds` need a minimum of runs: rent says "too few runs" under three a side (benchGHM.py:2200). Cheapest exam that could clear that gate: 3 runs of preset + 3 of bare on p13.toml haiku at about $0.02-0.035 each, so roughly $0.15-0.20 total. This is my estimate from the nextGHM numbers, not a measurement. The gate itself is "at least 20 possible deals".
9. The `skill lists` column in STACKS.md reads "4 plugins, ~984,376 tokens" for every stack in the table, including "seed alone". That looks like one plugin-catalog number repeated, not per-stack. NOT verified; I did not trace the code that fills it.
10. `--startload` is a real measurement of the start prefix, but the note in benchGHM.py:1813 says it read 32,998 start tokens against 16,027 with the tool cut. Those numbers are from an earlier run; I did not re-measure them.
11. applyGHM.py applies STACKS (stacks/<name>.txt), not presets. How a preset JSON is turned into a workspace is in presetGHM.py, which I did NOT read. NOT IN CONTEXT.

## Gaps for the lace

1. Predicting savings BEFORE a run, for pieces that are not hooks. Hindsight replays hooks only (benchGHM.py:2393). Idea: replay a preset's SessionStart or Skill-listing text against the transcript's start context (the `loaded` names from start_session, benchGHM.py:2255-2272) to get a 0-token start-cost estimate per piece.
2. A 0-token check that a hook's output reached the model. Measured only by live sessions (replay/startload). Idea: keep a fixture of each hook's last live output and diff it against the transcript's tool_result, so "did the hook fire" is checked from transcripts with no session.
3. Free-form answers have no code grader. exam_grade works only on sheets with a code-checkable truth (benchGHM.py:1024-1040). Idea: a question sheet where every answer is a short key (path, number, command) so the grader stays code.
4. A cheap falsifier for a new preset: run `check-preset` (0 tokens), `--hindsight` (0 tokens), then one arm with 3 haiku runs on the smallest sheet (~$0.02 each) and stop if none of the 3 is RIGHT. Not built as one command; the lace could wrap it.
5. Start-cost of a preset with no bench: `--startload` is the only measure and it spends money and writes usage.txt. Idea: read the same `loaded` list offline from a stored init event (no session) and compute bytes from the plugin files, which STACKS.md already does for "read at start". Not connected to presets.
6. TTL choice from transcripts: `--ttl N` (benchGHM.py:3016, 3060-3063) already computes 5-minute vs 1-hour cache cost on past transcripts with no session. It was NOT RUN here; the lace could use it for the cache-TTL decision with 0 tokens.
7. A keep-alive or cache-warm rule is only in the claude-api doc (prompt-caching.md, Q lines below), not in any hook here: the Fable/Mythos keep-alive note (line 156) is not implemented in the bench.

## Doc quotes

Mirror used: /home/user/brain/skill-library/claude-api/shared/prompt-caching.md (local copy of anthropics/skills, per its SOURCE.txt). Claude Code headless flags come from `claude -p --help` (run here), not from a doc mirror, so they carry no Q line.

Q| /home/user/brain/skill-library/claude-api/shared/prompt-caching.md | A cache read refreshes the entry's timer at no additional cost, on either TTL.
Q| /home/user/brain/skill-library/claude-api/shared/prompt-caching.md | Requests that share a prefix and start less than 5 minutes apart keep the 5-minute cache warm indefinitely
Q| /home/user/brain/skill-library/claude-api/shared/prompt-caching.md | If `cache_read_input_tokens` is zero across repeated requests with identical prefixes, a silent invalidator is at work
Q| /home/user/brain/skill-library/claude-api/shared/prompt-caching.md | `input_tokens` is the uncached remainder only.
Q| /home/user/brain/skill-library/claude-api/shared/prompt-caching.md | Break-even depends on TTL: with 5-minute TTL, two requests break even

## Output of the read-only runs (for the lead)

`--hindsight 20` (17 transcripts exist; N=20 takes all of them):
```
17 transcripts, 37 tool calls asked again; shell and Read results came to 181,771 bytes (~45,442 tokens).
trim.pointer  9 outputs  65,914 bytes  36.3%  ~16,478 tokens  carried ~324,271  refused 0
trim.novel    2 outputs  21,541 bytes  11.9%  ~5,385 tokens   carried ~82,287   refused 0
trim.blob     1 output    3,579 bytes   2.0%  ~894 tokens     carried ~2,684    refused 0
all other 8 hooks: 0
```

`--startload /home/user/GithubMaster` (stopped after part 1 of 7; row reverted):
```
full   19,976 tokens   (+0)   69 skills, 1 MCP, 20 tools, 5 plugins   cost $0.003997 (haiku)
```

## Surprises

- The bench writes usage.txt from a "read" mode (Trap 1).
- Exam sessions are deleted after the run, so hindsight and exam costs come from different data (Trap 3).
- nextGHM says 60 arm-sheet pairs rest on rows older than their pieces; 26 sheets are "refresh" candidates before any new spend.
- `evolveGHM show` says "no bets yet": the bet loop is in the recipe but unused on this PC.
