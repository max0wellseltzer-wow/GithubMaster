# FACTS for wave 2 (2026-11-17). Tags: [me] checked by the lead session itself; [agent] reported by a
# wave-1 agent, file xp/<ID>.md, not re-checked; [own] the tool's own claim about itself. Bytes are bytes,
# not tokens, unless a line says tokens.

## The job, in Max's words
"your cross pollinating the redundant tokeneconomizer and caveman to produce something leaner and more
efficient at its job then both." Megacave joins as a third subject, and his own protocols as further subjects.
Max's standing rule, as worded in loadout/kits/plugins/plugins.lean/install.py:10-12 [me]: "a plugin stays on
unless it gets in the way of a GithubMaster piece, and what it costs in tokens is never by itself a reason to
switch it off." A mission changes no repo; building anything is Max's later decision.

## Where tokens and context bytes go on this PC
- All transcripts: 272 sessions, 14.15B tokens; cache reads 97.41%, output 0.38% (54.0M); output is 14.71% of
  what is left without cache reads. GithubMaster: 19 sessions, output 0.95%, 16.08% without cache reads [agent H07].
- What enters the context in GithubMaster sessions (21 sessions, 20.35 MB, each item counted once): tool
  results 50.7% (Read 26%, Bash 19%); hook and system-reminder text 22.4%; assistant tool calls 18.7%;
  user-typed 4.0%; assistant text 1.4%; thinking 0.1% [agent S09].
- An earlier lab of Max's on 16 GithubMaster transcripts: tool results 33.4%, tool-call inputs 23.1% (Write
  10.1%), attachments 19.8% (skill_listing alone 7.6%), user text 13.2%, hooks 3.0% [me, hooklab L8 README].
- Hook text added to the model in GithubMaster: graphify map 172 KB (about 6.3 KB per session start);
  token-optimizer 94 KB (about 1.2 KB per prompt); superpowers 39 KB; RTK 4 KB; tokeneconomizer 0 bytes over
  934 hook runs; caveman about 1 KB over 74 runs [agent S09].
- Output text costs a median 0.363 tokens per character (0.362 per UTF-8 byte, i.e. 2.76 bytes per token),
  n=1,260 text-only messages [me, GATE1]. A CJK character costs about 1.64 tokens against 0.384 for other
  characters on claude-fable-5-2, from only 3 messages [me, GATE1, weak].
- 15 plugins enabled for GithubMaster show the model 71 skill/agent entries, 15,884 description bytes;
  caveman is 28.2% of that [agent H12].

## TE = tokeneconomizer
- Engine: Python source at C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/TokenEconomizer-main
  (241 files, 6.19 MB); the plugin cache holds only shell scripts [me]. Hooks on SessionStart,
  UserPromptSubmit, PostToolUse, PostToolUseFailure, Stop, SessionEnd, with no matcher: every tool call
  starts sh, then python, imports about 60 modules, rewrites a session JSON [agent S02].
- Defaults [me, plugin/config.py:156-173]: toolprune="auto" (evidence 10 prompts, min 2 sessions, or 5
  sessions; written after 60 quiet minutes; toolprune_protect=[] is the user's never-prune list);
  loopguard="nudge"; microskills="off" (max 4 facts, 150 tokens); repomap="off" (2,048 tokens).
- T1 toolprune: a tool in the catalog and never called for 2+ sessions and 10+ prompts (or 5+ sessions) is
  written to <checkout>/.claude/settings.local.json permissions.deny; given back by `te toolprune restore`;
  a fixed 43-name protected list; no guard for tools the host's instructions name [agent S16].
  In C:/GithubMaster: 101 names denied, 3,328 bytes of names, identical copy in this worktree [me]. They
  include every claude-in-chrome tool, ccd_session (start_session), ccd_session_mgmt, ccd_pr, ccd_view
  (show_pane), ccd_settings, terminal, scheduled-tasks, SendMessage, ListSkills: tools the app's own
  instructions tell the model to use [me]. TE's record says "applied: -" for the worktree whose file holds
  the 101 entries: record and file disagree [me]. Tools here are deferred, so a denied tool saves its name
  from a list, not a schema.
- T2 loopguard: learns an "envelope" of normal tool calls per turn; a judge (haiku via `claude -p`, 180 s
  timeout) decides, a writer redirects. 2 nudges ever, both in one Autotrade.3 session; 3 judge timeouts;
  a successful judge call costs about 9.4k-10.2k effective tokens [agent S02, H02]. On Windows its spawn
  fallback wrote the full environment to te-spawn-*.json and left 23 files behind [me; deleted on Max's word].
- T3 microskills (repo facts injected at start): off; 0 facts injected in 174 session records [agent H02];
  "showed no saving in the one reported test" [agent S15].
- T4 repomap: off.
- T5 ledger: per session it records turns, prompts, effective tokens, overhead, nudges, untool_applied.
  No mechanism measures its own benefit [agent S16].
- Evidence: README states no measured saving for any mechanism [agent S01]. Project headline figures
  (18.4-30.9% cost cut on SWE-Bench) are copied from a paper, no raw data in the tree; README says 277
  tasks, code says 229 [agent S15].
- Listing cost: 7 slash commands, 670 description bytes [agent H12]. 0 invocations of any TE command in
  1,479 transcripts [agent H06].

## CV = caveman 4.1.0
- 23.1 MB; a session reaches 236,065 bytes automatically (1.02%): manifest, 6 hook files, 22 SKILL.md,
  1 command, 3 agents. The rest (gateway proxy, engine, CLI, browser extension, MCP servers, memory store,
  telemetry migrations) is never reached by a session; no MCP server is started [agent H04].
- Hooks: SessionStart and SubagentStart (activate), UserPromptSubmit (mode tracker), SessionEnd (stats).
  CAVEMAN_DEFAULT_MODE=off is set on this PC [me]. With mode off: 2 bytes ("OK") per session start, 0 per
  prompt; node still starts 3 times per session and once per subagent [agent S03].
- C1 rule texts, injected whole at session start and into every subagent when a mode is on: caveman 4,548
  bytes, ultracave 2,368, megacave 2,708; plus a one-line reminder every prompt: 409 / 427 / 385 bytes [agent S03].
- C2 measured effect, caveman's own single dataset (10 English prompts, one run, claude-opus-5-5, old 3.1.0
  rule text, tokens approximated with OpenAI's tokenizer, no quality check): versus a plain "Answer
  concisely." control, caveman 3% fewer output tokens, ultracave 35%, megacave 9% [own]. Recomputed from the
  same file in characters: caveman -6.6%, ultracave -40.6%, megacave -63.1% chars but -38.8% bytes;
  "Answer concisely." alone is -37.0% versus no instruction [agent S13]. With GATE1's rates megacave is
  about -32% tokens and ultracave about -41% versus that control [me, weak]. The user's outputStyle is
  already "Concise" [agent H09].
- C3 break rules: return to plain full sentences for a security warning, an irreversible action, an
  ambiguous clause, a confused user, a question with options, anything persisted outside chat.
- C4 floor: never cut code, commands, paths, error strings, negations, numbers; one term per thing.
- C5 cavecrew: three subagents that return compressed tables; "1/3 the tokens", no method [own]; invoked 3 times.
- C6 caveman-compress: rewrites a memory file tersely with a backup; fixtures show 42% fewer bytes; it sends
  the file's text to a model provider [agent S06, S04].
- C7 stats: records observed output and cache-read tokens per session; "Savings: unknown" is hard-coded [agent S03].
- C8 listing: 20 skills + 3 agents shown to the model, about 4.4-4.6 KB. In 1,479 transcripts only four were
  ever invoked: caveman:caveman 11, /caveman:caveman 4, cavecrew-reviewer 2, cavecrew 1, ultracave 1. The
  6 coding-workflow skills, the 5 Caveman Cloud skills (need gateway.caveman.so and an account), learn,
  compress, explore, stats, commit, review, help, init: 0 invocations [agent H06, S04].
- GithubMaster has 0 sessions in which a caveman mode was really on [agent S10].
- Caveman's own docs: output is about 0.3% of tokens, net cost effect near zero, fixed overhead can exceed
  output savings (docs/HONEST-NUMBERS.md) [agent S06, S13].

## M = megacave (caveman's Classical Chinese mode)
- Hidden from the model (disable-model-invocation); costs 0 listing bytes until the user calls it [agent H03].
- Its own text: "Fewer characters on screen. Token savings are small and noisy; never claim them." [me]
- Evidence as under C2: it removes the most characters and fewer tokens than ultracave. It also needs a reader
  of Classical Chinese.

## Neighbours (not being merged; a child must not rebuild them)
- Output style "Concise" (the app's own, already on).
- RTK (rtk.base): rewrites shell commands; own record 137.0K tokens saved [own]; hooklab L8 found no visible
  saving in mean result size [me, README].
- token-optimizer: own ledger 19 events, 693,512 tokens "saved", mostly one estimated kind, against
  1,158,074,579 input tokens it recorded [me]. It has loop detection (4 events), a read cache (no rows),
  bash compression (7 runs; 554 skipped for exceeding a 0.625 s hook budget), a code map, a per-prompt
  context line, checkpoints [agent S07, H08].
- graphify.base+map: 8,022 bytes at every session start, capped [me].
- plugins.lean: switches a fixed list of 3 web plugins off for a repo; no usage detection [agent S12].
- GithubMaster has NO piece for: terse reply style, tool-list pruning, loop detection, measuring whether a
  piece is used, automatically learned facts, per-skill trimming [agent S12].
- hooklab (Max's lab, nothing wired) [me, READMEs]: L2 read-once DEAD (0 repeat reads); L3 "triangle" prints
  a ruling/goal/promise only when it changes (314 B a session vs 2,672 printed every prompt); L4 gives
  subagents a 400-byte digest plus a file path (-79% unless most subagents read the file); L5 a per-hook
  cost ledger (doubles a cheap hook's time; a bare Python start is 383 ms); L7 lazy graph map (12,339 ->
  4,834 B at start); L8 the context tax above.

## Max's protocols as subjects
- KERNEL v0.1 / SPARK v0.1: pilot (single run, blind judged): a 3.2 KB and a 6.4 KB protocol both scored +14
  over control; a 49 KB one +10 at 2.12x tokens; a 55 KB one 0 at 1.97x. "Gains flatten by ~6KB" is the kit's
  reading, not in the pilot table [agent S14]. KERNEL G7 VANISH: the reader sees a protocol's effects, never
  its apparatus. SPARK: five behaviours in about 1 KB. Rule: every rule and sentence pays rent.
- COUNTERWEIGHT: no reiteration; superlatives do not scale output, only scope words do; "protocol check".
- PROTOCOL_RENT_LEDGER: every order is RECEIPTED, STRUCTURAL, DORMANT or UNASSESSED; dormant ones merge or earn.
- GOAL_DRIFT_DETECTOR: one word per turn (OBJECT / META), an alarm after N meta turns; must not become
  machinery itself.
- LOADOUT_CARD: mission -> files, never more than three law files, never full + seed of the same thing.
- CROSS_BENCH_PROTOCOL: one cross executed before any list; predictions before runs; a pass names what
  answered; a cross that yields nothing stays in the table.

## Science read (xp/READINGS.md)
- R1 meaning sits in a space partly shared across languages; visible prose is not the computation.
- R2 Chinese prompts: no token advantage found, success generally lower (preliminary, not Claude).
- R3 length is the lever, not dialect: most compression prompts (no grammar, no spaces, abbreviations,
  Chinese) fall on one accuracy-versus-length curve; "be concise" cuts 1.2-1.4x where 3.2-11.2x is the
  bound; the gain is in being adaptive (short on easy questions). Maths tasks only.
- R4 terse reasoning by instruction alone cost Claude 3.5 Sonnet accuracy (90.4% -> 65.5% on GSM8K); with
  examples it held (95.8% -> 91.4% at a fifth of the tokens).
- R5 a model takes on new structure from context after enough examples, suddenly; where it conflicts with
  learned meaning the learned meaning keeps the upper hand.
- R6 a whole grammar book in context gets a model part of the way to a new language, below a human learner.

## What Claude Code does natively (added after batch W2a started; from xp/S11.md, official docs, [agent])
- Terse style: output styles are native; a custom style is one Markdown file in <project>/.claude/output-styles,
  sent with every request and prompt-cached; needs `keep-coding-instructions: true` to keep the coding
  instructions; does not reach non-fork subagents.
- A bare tool name in permissions.deny removes that tool from context (this is what TE's prune writes).
- Skill listing: budget 1% of the context window; over budget, descriptions are dropped least-invoked
  first; `skillOverrides` (name-only / user-invocable-only / off) does NOT apply to plugin skills; no
  documented per-skill switch for a plugin's skills; `disable-model-invocation: true` keeps a description
  out of context.
- No documented loop detection for interactive sessions.
- Auto memory (first 200 lines or 25 KB of MEMORY.md at start) is native.
- Native meters: `/usage` attribution by skill, subagent, plugin; `/context`; `/skill-doctor`;
  `claude plugin details <name>` (always-on token figure). None was run in this mission.

## Constraints on any child
- GithubMaster pieces live at loadout/<kind>/<thing>/<thing>.<variant>/ with install.py; standard library
  only; the docstring is the documentation; a variant holds only what differs; nothing may exist twice; a
  hook must cost nothing visible while nothing is wrong; the bench measures bytes read at start and hook
  milliseconds. The layout guard refuses new .md files outside templates and skeletons [agent H10].
- Sessions cannot edit settings files; an installer or Max does.
