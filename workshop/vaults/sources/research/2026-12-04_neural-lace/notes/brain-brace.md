# brain-brace: prior art for braces, the matcher, the miner, and usage lessons

Scope: read-only look at /home/user/brain (fractal-memory, skill-library/librarian, brain/savings, brain/ideas) and
/root/.claude/projects transcripts. Date of reading: 2026-12-04. Nothing was run that writes: `fz.py brace`,
`prompt_brace.py` (stdin JSON), `fz.py find/get`, `free.py mine`, `librarian/find.py` were run; `session_start.py`,
`free.py startup-cost`, `wire`, `githook`, `skill-rent` were NOT run (they repack or write files, or run hooks).

Doc quotes below are checked against the lesson notes in /home/user/brain/brain/savings (the packs in
fractal-memory/packs/ are built from those files; keys were read with fz.py, quotes copied from the source files).

## What exists

| name | model work it replaces or avoids | Claude Code event or command | mechanism (one line) | measured effect (source) | evidence |
|---|---|---|---|---|---|
| `.brace` files (6 hand-written) | re-deriving the steps of a repeat task | `UserPromptSubmit` hook (prompt_brace.py); also model-run `fz.py brace "TASK"` | each file has `@when` words; score = count of prompt words that equal @when words | not measured (README says it saves only if the task repeats) | /home/user/brain/fractal-memory/README.md:59; /home/user/brain/fractal-memory/braces/fix-bug.brace:2-5 |
| prompt_brace.py hook | the model choosing to read a brace | `UserPromptSubmit`, stdin JSON `{"prompt": ...}` | injects the `@do/@check/@stop` lines, max 900 bytes, only if best score >= 2; silent otherwise | not measured; silent on a 1-word match (tested) | /home/user/brain/fractal-memory/hooks/prompt_brace.py:8,13,16-18 |
| fz.py brace | same as the hook, model-invoked | Bash | same overlap, but accepts score >= 1; prints `NO BRACE` at 0 | not measured | /home/user/brain/fractal-memory/fz.py:194-203 |
| session_start.py | model opening big notes at start | `SessionStart` hook | repacks stale packs (subprocess, writes packs), then prints core L0+L1 capped at 2,500 chars, whole output capped at 4,000 | README: core 10,113 B vs 244,067 B for 35 sources (estimate, 2026-11-25) | /home/user/brain/fractal-memory/hooks/session_start.py:12-16,22,26; /home/user/brain/fractal-memory/README.md:46-51 |
| fz.py find / get (.fzm keys) | grep and whole-file reads | Bash (model) | key = `file>heading` slug, <= 40 chars; find scores 2 per word in key + 1 per word in body; get prints node | not measured as a whole; the `.fzm` file as a whole costs 8% more than sources (README) | /home/user/brain/fractal-memory/fz.py:37,136-142; /home/user/brain/fractal-memory/README.md:53 |
| skills.fzm (cards) | opening 4,731 skill folders | Bash (model): `fz.py find` then `get` | one card per SKILL.md: `name` + description + path; 2,584 cards, 705,158 bytes | not measured; README still says 2,553 skills (stale) | /home/user/brain/fractal-memory/packs/skills.fzm (705,158 B; `@L2` lines = 2,584); /home/user/brain/fractal-memory/README.md:10,20 |
| librarian/find.py | model guessing a skill name | Bash (model) | three rankings (word overlap on name/desc, BM25 name+desc with name weight 3, BM25 on body), fused by reciprocal rank with k=60 | docstring: top-8 on 45 pairs, 19 with bodies vs 17 without (provisional, seen pairs) | /home/user/brain/skill-library/librarian/find.py:26-27,96-104; :97-98 |
| free.py mine | the human hunting for brace candidates | command run by the user (free) | per transcript file, counts 3-, 4-, 5-step windows of tool names; Bash reduced to first word of command | ran it: top chain `Bash:sed > Bash:grep > Bash:sed` in 9 files; no task-level chain in top 8 | /home/user/brain/fractal-memory/free.py:93-113 (regex 101, per-file set 108) |
| free.py skill-rent | skills costing context and never used | command | description bytes of every installed SKILL.md vs `"name":"Skill"` calls in 4 weeks | not run here | /home/user/brain/fractal-memory/free.py:67-91 (regex 82) |
| free.py startup-cost | measuring start-up load | command | runs the SessionStart hooks with `{}` stdin and sums bytes / 4 | not run here (runs hooks that can write packs) | /home/user/brain/fractal-memory/free.py:33-49 |
| Usage lessons (cost-truth, usage-atlas, context-rent, online-sessions, card-hunt) | the model guessing what costs | written notes from transcript analyses; their tools (tools/*.py) are not in this repo, so their scripts are NOT IN CONTEXT | per-lesson measured numbers and an "Already tried and dead" table | see Limits | /home/user/brain/brain/savings/*.md (quotes below) |
| Transcripts | source for any miner | `~/.claude/projects/**/*.jsonl` (here /root/.claude/projects: 29 files, 18 MB) | one JSON object per line; assistant lines carry `message.usage` | shape only | see "Transcript shape" below |

Transcript shape (one assistant line, keys only; from /root/.claude/projects/-home-user/40f02955-bc2a-5c99-9302-abad1ad4bf78.jsonl, 1.49 MB):
- top level: `type, sessionId, uuid, parentUuid, timestamp, requestId, requestedModel, effort, perTurnEffort, cwd, gitBranch, isSidechain, version, thinkingDurationMs, promptCacheRequested`
- `message` keys: `model, role, content, stop_reason, usage, id, container, diagnostics`
- `message.usage` keys: `input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens, cache_creation, output_tokens_details, service_tier, speed, iterations, server_tool_use`
- user lines carry `promptId`; subagent lines carry `agentId` in the same folder (so subagents are separate files).
- Model string seen: `claude-fable-5-2`.

Measured usage facts from the lesson notes (every line below is a quote, each checked against its file):

Q| /home/user/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Reply count is the lever, not reply size. 12,762 replies were one tool call after one tool call: up to 40% of use.

Q| /home/user/brain/brain/savings/2026-10-31_cost-truth.md | A restart after /compact is about 71k; a note and /clear about 25k.

Q| /home/user/brain/brain/savings/2026-11-02_context-rent.md | Over 180k holds 67% of replies and 80% of price (279.6 M of 350 M).

Q| /home/user/brain/brain/savings/2026-11-02_online-sessions.md | Hooks as a lever | all standing machinery about 2.3% of a week (MEASURED)

Q| /home/user/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Tested: `claude -p --resume <id> ping` re-read 12,373 of 14,057 tokens from a 20-second-old cache and wrote 1,716.

## Mechanisms worth copying

1. Brace file: exact fields (SPEC.md, "## .brace"): `#BRACE 1`, `@from`, `@when` (space-separated trigger words), `@do` (one or more ordered step lines, `>`-joined), `@check`, `@stop`. Keep under ~10 lines. The hook strips everything except `@do/@check/@stop` lines (prompt_brace.py:17), so `@when` and `@from` cost nothing in the injected text. Evidence: /home/user/brain/fractal-memory/SPEC.md (brace section); /home/user/brain/fractal-memory/hooks/prompt_brace.py:17.

2. Matcher, in full (fz.py:194-203): words = `re.findall(r"[a-z]+", task.lower())` as a set; for each brace, `len(words & set(@when.split()))`; best wins; ties go to the alphabetically first file (`sorted`, strict `>`). No stemming, no weights, no IDF. This is 14 lines of stdlib and it works for the probes below.

3. Probe results (run now, read-only):
   - `fz.py brace "fix this bug, the test fails with a traceback"` gives fix-bug.brace, score 3.
   - `"save tokens on this long session"` gives save-tokens.brace, score 4.
   - `"hand off, I am leaving"` gives handoff.brace, score 3.
   - `"remember this rule for later"` gives save-memory.brace, score 2; the hook injects it.
   - `"what is the weather in Paris"` gives NO BRACE (correct negative).
   - `"handoff"` alone: fz.py prints handoff.brace (score 1), the hook prints NOTHING (threshold 2 at prompt_brace.py:16).
   - `"my handoff tomorrow"`: the hook also printed nothing (score 1).
   So the two entry points disagree: the tool accepts a single word, the hook needs two.

4. Keyed lean loading: the layered pack puts file gist lines (`@L1`) at the top and node bodies by key (`@L2 <key> <len>`), so a read is a seek, and `get` prints one node (fz.py:104-118, 141-142). Keys start with `file>heading`, slugged, max 40 chars (fz.py:37), so a search hits filenames as well as bodies.

5. Ranking by reciprocal rank fusion (librarian/find.py:96-104): three ranked lists, each item scores `1/(60+rank)`, summed by name. BM25 constants K1=1.2, B=0.75, name words weighted 3x (find.py:27, 122-140). Stems are the first 5 letters of words longer than 2 chars (find.py:38-39), which is cheap plural and suffix tolerance. Index is cached in the temp folder; the cache is rebuilt only when skill count, max SKILL.md mtime, or the catalogue mtime changes (find.py:26, 44-53).

6. Stamp-based cache for the skill index: the cache key (`stamp`, find.py:46-47) is cheap and lets find.py answer without re-reading 4,731 files, but the glob and stat of every SKILL.md still run on each call (find.py:44). Cost not measured.

7. Transcript miner (free.py:93-113): tokenise each tool call into `tool` or `tool:first-word`, then count n-gram windows (n=3,4,5) once per file (set per file, line 108), keep chains with >1 distinct step. Cheap and stdlib-only. The regex (line 101) reads only the first 300 characters of `input.command`, so it is a cheap pre-filter, not a parser.

8. Usage per reply: `message.usage` on each assistant line gives the four numbers that matter (`input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`). The lesson notes price them with cache read at 0.05x (usage-atlas) or 0.1x (usage_meter, same note); pick one before comparing.

9. Cache keepalive (Q-measured in usage-atlas): a ping through `claude -p --resume <id> ping` about every 50 minutes keeps a parked session warm at ~0.05C per ping against 2C on a cold return, per the note. The tool is said to be in tools/cache_keepalive.py; NOT IN CONTEXT here (not in this repo tree).

10. Reply count: the note measured 12,762 single-tool replies as the largest lever (up to 40%), so batching independent reads in one message is the mechanism to copy; the statusline shows calls per reply over the last 20 replies (usage-atlas, "green from 1.6"). Not measured as an effect of that display.

## Limits and traps

- Hook threshold mismatch (prompt_brace.py:16 vs fz.py:201): the hook is silent on a one-word match; the tool is not. A brace can be "found" by one path and never injected by the other.
- No stemming in the brace matcher (fz.py:195, prompt_brace.py:8): `[a-z]+` exact word sets, so "tests" does not match "test". The librarian's 5-letter stem (find.py:39) does handle this; the two tools differ. (Read from code; plural case not run.)
- No outcome log: nothing records that a brace fired or that its @check was answered. Effect of any brace is unmeasured (README:59 only says it helps if the task repeats).
- The miner is noise-dominated. The top 8 chains from this machine are all generic `Bash:sed > Bash:grep > Bash:sed` style, with counts 5-9 files. No chain names a task. "sessions" in the output is really transcript FILES, and subagent transcripts are separate files (agentId), so one task can be counted several times.
- The save-memory brace forbids auto-writing: `@do ASK MAX FIRST before saving any memory, rule, protocol, plan or event as a file` (save-memory.brace:4). Any miner that writes braces must propose, not save.
- Measured dead ends (the "Already tried and dead" table in brain/savings/2026-11-02_online-sessions.md):

Q| /home/user/brain/brain/savings/2026-11-02_online-sessions.md | Free compaction, masking old tool results | $2,160 against about $1,085 for note and /clear (SIM)

Q| /home/user/brain/brain/savings/2026-11-02_online-sessions.md | Re-read guard | 0.28 M of 4.56 M Read characters (MEASURED); repeat reads 0.9% (SIM)

Q| /home/user/brain/brain/savings/2026-11-02_online-sessions.md | Concurrency cap 1 | refuses agents, 1 of 3 lost (MEASURED)

- Standing machinery is small: "Hooks: largest over 7 days is AFTER COMPACTION at 32,493 tokens, so hooks are not a lever." (context-rent note, line 9). So the lace's hook budget is not where the money is; reply count and context size are.
- Fractal-memory's own numbers: the phrase-zip layer saved only ~1.4% (README:56), and a whole `.fzm` costs more than its sources:

Q| /home/user/brain/fractal-memory/README.md | The phrase-zip layer (§n dictionary) only saved ~1.4% net on these notes: prose here repeats little. The big win is

Q| /home/user/brain/fractal-memory/README.md | whole `.fzm` file | 264,911 | ~66,000 (8% MORE — index cost)

- Token estimates are chars/4 (fz.py:20, README:47); the usage note says "A token here is about 2.2-2.9 characters, not 4", so estimates from the packs are off by up to ~1.8x.
- A token count does not predict the weekly limit on this PC: "Token counts on this PC do not predict the weekly limit (best weighting still 2.2x off across four walls)." (usage-atlas note). A brace that cuts tokens may not cut the limit.
- Cost of the skill index: skills.fzm is 705,158 bytes (~176k tokens at chars/4), so the card pack must be searched, never loaded (README "Honest notes": never `cat` a whole `.fzm`).
- The README skill count is stale: README:9 says 2,554 skills; 4,731 SKILL.md folders exist now and the pack has 2,584 cards. Counts in docs cannot be trusted without a rerun.
- Helpers and cheap briefs: "Prompts of 6-20 characters averaged 500k weighted; 2k-10k briefs averaged 346k with fewer replies." (usage-atlas, line 21). A hook can count prompt length but cannot judge whether a prompt has a done-criterion (judgment left to the model).
- A brace that tells the model to re-read the root CLAUDE.md after 60 tool calls (long-session.brace:4-5) adds reads; the usage notes list re-reads as the thing that costs. Not measured for this brace.

## Gaps for the lace

1. One matcher, one threshold. Idea: reuse find.py's 5-letter stems and fused ranking for braces; inject the top brace only when its score beats the second by a margin (not an absolute 2). Measure: hits vs misses on a probe set of 50 real prompts from transcripts (the miner has the prompts; `promptId` marks each turn).
2. No brace outcome log. Idea: the prompt hook appends `{session, promptId, brace, ts}` to a jsonl; a Stop hook checks whether the @check line was answered in the reply (code can grep for a test-pasted line). This gives a measured hit and follow rate per brace.
3. No miner that writes braces. Idea: segment transcripts at user lines (`type=="user"`, one segment per `promptId`), keep tool-call chains of 3-5 steps that recur in 3+ segments whose prompts share 2+ stems, and emit a DRAFT `.brace` with @when = the shared stems and @do = the chain (command class, not raw command). Output goes to a proposal file; Max approves (save-memory.brace:4).
4. Step labels too coarse. Idea: label a Bash step by command class plus target kind (`git commit`, `python <script>`, `grep <path-ext>`), drop one-word commands (`ls`, `cd`), and drop chains where all steps are the same tool (`Bash:sed > Bash:sed > Bash:sed`).
5. No cost attribution per brace or per prompt. Idea: a stdlib join of `message.usage` (summed per `promptId`) with the brace log from gap 2, so each brace has a token figure, not an opinion. Mind the cache-read weight (0.05x vs 1x) when summing.
6. Prompt-time skill suggestion is model-invoked. Idea: a UserPromptSubmit hook runs librarian rank on the prompt and prints the top 3 skill names and paths (~300 bytes), so the model does not spend a Bash turn on find.py; cost and hit rate not measured.
7. No check that the card pack or the brace set is current in one place. Idea: the repack step (`fz.py repack`) already rebuilds packs on commit (free.py githook); add a count of SKILL.md folders vs `@L2` cards to `status` so a stale README count cannot creep in again.
8. Judgment that stays with the model: whether a task is "the same kind" as a brace, and whether a brace step applies. Code can offer the candidate and the @check question; it cannot decide the match when the words do not overlap (for example a brace for "handoff" phrased as "I am leaving for lunch").

## Summary for the lead (also in the structured output)

Close in form, far in measurement. Braces exist (6 files, exact format), a matcher runs on every prompt, and it works on the probes. Nothing measures what a brace saves, and nothing writes one from transcripts; the miner prints generic shell chains. The most reusable pieces are the librarian's stems and fused ranking, the layered core-load, and the usage fields in JSONL. The biggest measured lever in the notes is reply count, not hooks.
