# Cross mission state (scratch; not in any repo)

Goal anchor (Max, 2026-11-17, his words): "your cross pollinating the redundant tokeneconomizer and caveman
to produce something leaner and more efficient at its job then both."
Also his: "read the damn token-optimizer tool"; "drop the waste from both"; "dozens of subagents of opus
sonnet and haiku each".

Method read in full before starting: C:/SLOPprotocols root files he linked (18), ProtocolFavorites (6),
Protocols1 (10), Protocols2 (33), ProtocolsforclaudeWORK (58). 107 folder files = 72 distinct by hash.
Governing method: CROSS_BENCH_PROTOCOL.md (12 invariants, 9-step procedure), the 44-method compendium,
KERNEL v0.1 (selection not accretion; size law; invisibility), rent ledger (earn or merge),
corpus triage (a tool's own numbers are hypotheses; five bins), three mechanics (search the object's
name; grep before saying it is missing; single point of failure).

Paths
- TE  plugin  C:/Users/Max/.claude/plugins/cache/tokeneconomizer/tokeneconomizer/0.1.0  (32 files, 141,037 bytes)
- TE  state   C:/Users/Max/.tokeneconomizer  (219 files)
- CV  plugin  C:/Users/Max/.claude/plugins/cache/caveman/caveman/4.1.0  (1,863 files, 23,136,822 bytes)
- TO  plugin  C:/Users/Max/.claude/plugins/cache/alexgreensh-token-optimizer/token-optimizer/5.13.71 (2,259 files)
- TO  data    C:/Users/Max/.claude/plugins/data/token-optimizer-alexgreensh-token-optimizer ; C:/Users/Max/.claude/token-optimizer
- transcripts C:/Users/Max/.claude/projects
- GithubMaster worktree C:/GithubMaster/.claude/worktrees/graphify-meaning-storage-design-df8efc

Measured so far in this session (by script, this PC)
- GithubMaster's own SessionStart hooks print 8,106 bytes; graph map 8,022 of them.
- Skill-list description bytes, de-duplicated by name: caveman 4,649 (24 listed), token-optimizer 1,294, tokeneconomizer 1,310.
- TE status for GithubMaster: microskills=off repomap=off toolprune=auto loopguard=nudge; 17 sessions, 203 turns;
  0 facts injected, toolprune applied nothing, 0 loopguard redirects.
- RTK own record: 137.0K tokens saved, 40.6%, 1,179 commands (self-reported).
- Caveman hooks registered for Claude Code (plugin.json): SessionStart, SubagentStart, UserPromptSubmit, SessionEnd.
- TE hooks: SessionStart, UserPromptSubmit, PostToolUse, PostToolUseFailure, Stop, SessionEnd (one te-hook each).

Waves
1. anatomy, evidence, cost: H01-H12 (haiku), S01-S12 (sonnet), O01-O02 (opus). Each writes xp/<ID>.md.
2. after spot-checking wave 1: crosses by operator family, kill attempts, three rival designs, hostile referee (opus).
3. recount and draft mission file.

ERRATA (incident first)
- E1 [SCOPE]. I told Max tokeneconomizer had pruned 0 tools in GithubMaster. That was the status for this
  worktree's path only. TE's status for C:/GithubMaster says 101 tools applied (98 proposed); for this
  worktree 0. Found by agent H11, re-run by me. TE is not inert: toolprune acts per checkout path.
  Also: 2 loop redirects, both in C:/Autotrade.3 (TE's claim). Microskills: 0 facts everywhere (off).

- E2 [COUNT]. I gave tokeneconomizer's skill-list cost as 1,310 bytes. That counted its codex-skills/
  folder, which Claude Code does not load. What Claude Code lists is its 7 slash commands: 670
  description bytes (H12). They do appear in this session's skill list, so they are paid for.
  Caveman's figure has three readings that disagree slightly: 4,443 (H03: 20 skills + 3 agents),
  4,473 over 23 entries (H12), 4,649 over 24 (mine, which also counted a command). Cause of the
  30-byte gap between H03 and H12 not found; use "about 4.4 to 4.6 KB".

- E3 [ASSUMED]. I told Max megacave costs 385 bytes per prompt "in this session". Wrong. Caveman's hooks
  never switched a mode on here (S10: no GithubMaster transcript holds "CAVEMAN MODE ACTIVE"; the user's
  "/caveman:megacave" was typed inside a message, not run as a command). Megacave in this session is
  self-applied from the skill file; nothing is injected per prompt. The 385-byte figure is what the hook
  would inject if the mode were really on.

MAX'S RULE FOUND IN CODE (read by me): loadout/kits/plugins/plugins.lean/install.py:10-12, dated by the
file "Max, 2026-11-17": "a plugin stays on unless it gets in the way of a GithubMaster piece, and what
it costs in tokens is never by itself a reason to switch it off." (the docstring's wording, not a quote
of Max). So the outcome of this mission cannot be "switch them off because they cost tokens".

PRIOR WORK FOUND (read in full by me): C:/SLOPprotocols/FromGithubMaster/hooklab/ (Max, 2026-11-17,
"Nothing is wired"), eight experiments with their own verdicts:
  L1 grep-wall: refuses repo-wide greps; catches 32 of 45 timeouts, half its refusals would have finished.
  L2 read-once: DEAD, 0 repeat whole reads in 16 transcripts, +50 ms per Read. (Same job as
     token-optimizer's read cache, whose ledger has no delta_read rows.)
  L3 triangle: Max's ruling + goal + promise, printed only on change: 314 B a session vs 2,672 every prompt.
  L4 subagent-pointer: digest + file path: -79% if no subagent reads the file, worse past 78% reads.
  L5 hook-meter: per-hook cost ledger; output identical 10/10; doubles a cheap hook's time. Medians:
     dupes_guard 574-577 ms, layout guard 349-361, rtk_guard 311, `rtk hook claude` 382, graph_fresh 2,088,
     graph_map 1,843, doctorGHM --start 2,892; a bare Python start 383 ms.
  L6 worktree-root: real bug in the layout guard's ROOT under a worktree; one-line fix.
  L7 startup-diet: GithubMaster start 12,339 B (graph_map 7,909 = 64%, policy+import 3,864) -> 4,834 B
     with the map body made lazy. Whether that costs more later: UNMEASURED.
  L8 context-tax (16 GithubMaster transcripts, 4.82 MB, bytes not tokens, each item counted once):
     tool results 33.4% (Bash 17.0, Read 12.7), tool-call inputs 23.1% (Write 10.1, Bash 6.6, Edit 4.8),
     attachments 19.8% (skill_listing alone 7.6%), user text 13.2%, hooks 3.0% (Token Optimizer
     UserPromptSubmit 56 KB). RTK rewrote 43 of 526 Bash calls (8.2%), mean result 1,857 B rewritten vs
     1,534 B plain: no visible saving. System prompt and tool schemas are not in transcripts: UNMEASURED.

Batch 4b results (sonnet; not re-checked unless marked)
- S14: the pilot behind KERNEL exists only at "Protocolsforrunning - Copy/protocol_eval_pilot_2026-08-27.md",
  a single-run report without raw judge sheets. P6 (3.2 KB) and P1 (6.4 KB) both +14 over control; P3
  (49 KB) +10 at 2.12x tokens; P4 (55 KB) 0 at 1.97x. "Gains flatten by ~6KB" is NOT in the pilot: it is
  an interpretation in LOADOUT_CARD and THE_KIT_README; only the cost doubling is in the table. KERNEL's
  "built by selection" has no per-rule ablation and calls itself a hypothesis. The corpus never mentions
  megacave or tokeneconomizer; caveman once (MISSION_1:198), Token Optimizer once (hooklab L8).
  OPEN_SUBJECTS S24/S28 (merge two repos, Q1-Q5 unanswered) and S27 are the nearest open items.
- S06: caveman evidence triage. benchmarks/results/ holds only .gitkeep. Only raw data: the 10-prompt
  snapshot and the caveman-compress fixtures. "33.2% fewer tokens" is about memory files compressed by
  /caveman-compress (fixtures: 42% fewer bytes); the whole-session 33.2% has no raw data. Every cost,
  session and quality figure is DATA-ABSENT. Its docs warn output is about 0.3% of tokens and the net
  cost effect is near zero.
- S12: GithubMaster has NO piece for: terse reply style, tool-list pruning, loop detection, measuring
  whether a piece is used, facts learned automatically, per-skill trimming. It has: rtk.base (shell
  filter), graphify.base+map (start map), subagents.base (forwarding, cap 4,000 bytes), compact.base
  (PreCompact keep), benchGHM (start cost, hook time, skill lists). compact.base and subagents.base are
  missing from this worktree (they are in C:/GithubMaster, uncommitted).
- S10: 0 caveman-mode sessions in GithubMaster transcripts (24 sessions, 1,894 messages; median output
  960 tokens per message, 141,056 per session; median text bytes per message 0, most turns are tool
  calls only). The 10 "caveman" history lines belong to C--Autotrade.
- S07 (partial): token-optimizer's verbosity_steer injects a 190-250 byte "spartan ... ADHD" line only
  when the context is 25-89% full, at most 3 times a session, 300 s apart (quality_archive.py:7028-7082).
  verbosity_steer_measured = max(0, pre-nudge mean output - post-nudge mean) x post requests
  (:6638-6659); its own code calls it uncontrolled and not causal. Skipped bash compressions: reason
  hook_budget (about 0.625 s per handler, posttooluse_runner.py:469), not RTK. Not done: template byte
  lengths, read_cache internals, feature table, overlap marks.
- S05, S13: files complete (S13 read by me; S05 not yet read).
Final wave-1 batch launched: S11 (claude-code-guide), O01, O02.
- S09 (GithubMaster folders only: 324 files, 21 sessions, 20.35 MB; not re-run): what enters the context:
  tool results 50.7% (Read 26%, Bash 19%), hook and system-reminder text 22.4%, assistant tool calls
  18.7%, user-typed 4.0%, assistant text 1.4%, thinking 0.1%. Hook text: graphify map 172 KB (about
  6.3 KB per session start), token-optimizer 94 KB (about 1.2 KB per prompt), superpowers 39 KB, RTK
  4 KB; tokeneconomizer 934 hook runs and 0 bytes; caveman 74 runs and about 1 KB.
WAVE 2 STARTED. xp/FACTS.md is the digest given to wave-2 agents; xp/W2.md holds their briefs.
Batch W2a launched (6 opus): X1 (T x C1-5), X2 (T x C6-9 and megacave), X3 (protocols and hooklab x tools),
X4 (science x parts), X5 (ceilings per lever), X6 (residue by subtraction).
W2a COMPLETE. X1 35 pairs (8 PROPOSED, 2 OBSERVED, 7 STERILE, 2 DEPRESSION, 1 DECLINED, 15 no child);
X2 49 pairs (4 PROPOSED, 4 OBSERVED, 1 EXECUTED, 10 STERILE, 11 DEPRESSION, 1 DECLINED, 18 no child);
X3 46 crosses (18 PROPOSED, 4 OBSERVED, 8 STERILE, 3 DEPRESSION, 2 DECLINED, 11 nothing);
X4 32 crosses (14 PROPOSED, 1 OBSERVED, 1 EXECUTED, 9 STERILE, 3 DEPRESSION, 4 no child);
X5 ceilings; X6 residue (19 parts: 7 STRUCTURAL, 9 DORMANT, 3 HARMFUL, 0 RECEIPTED). Counts are the
agents' own; the recount by script is still owed.
S11 (native Claude Code features) saved as xp/S11.md and added to FACTS.md.
Lead's first-hand check on X2's doubt: in this session's own tool list the denied names are absent
(e.g. no mcp__claude-in-chrome__*, no mcp__ccd_session__*), while a non-denied tool of the same server
family is present: the deny list does remove names here. X2's "99 of 101 still listed" came from older
transcripts.
xp/SHORTLIST.md = lead's merge: children A (floor for the tool prune), B (hide never-used listing
entries), C (no process when nothing to do), D (terse reply as a native output style carried by
examples), E (one rent ledger), F (loop guarding without a second model process), G (megacave: its two
properties, not its register).
Batch W2b launched (5 opus): K1 (kill A, C, E), K2 (kill B, D, F), D1 (smallest GithubMaster piece),
D2 (only existing switches), D3 (the meter first). O01 and O02 (wave 1, opus) still running.
- O01 (what leaves the machine; opus; not re-checked): with loopguard on, TE sends a digest through
  `claude -p` on haiku (to Anthropic, the session's own provider) on a sign of trouble after a tool call:
  first 90 characters of each recent shell command, file basenames, grep patterns, tool names; no prompt
  text, no file contents. On disk: 5 such requests, 3 answered. TE's bootstrap downloads nothing and
  checks nothing: the first local copy of the package it finds runs. te-spawn files: written only when
  Windows refuses breakaway and TE falls back to WMI; the spawned child deletes the file when it starts;
  likely cause of leftovers: TE waits up to 15 s for PowerShell while Stop/SessionEnd hooks are killed
  after 10 s; which spawner (loopguard judge or history import) left them is UNKNOWN. Caveman hooks: no
  network code (agent's own grep). Caveman skills that send data when invoked: caveman-compress (file
  text through `claude --print`) and caveman-setup (app traffic through Caveman Cloud); the other four
  need a `caveman` command that is not installed.
- O02 (failure modes; opus; not re-checked): four GithubMaster worktrees hold identical copies of the
  101-entry deny list and TE records none of them (denylist.py:265-269): there `restore` removes nothing
  and sessions never get the "removed N tools" notice. The app that creates `claude/*` worktrees copies
  the file (git ignores it); the copy step itself is UNKNOWN. A session sees the denied tools as simply
  missing: ToolSearch does not find them, 0 calls to them in transcripts, no explanation. Neither plugin
  can block a session or a tool call: both always exit 0. TE's python3 here is a bash shim, so each tool
  call starts sh, subshells, env, bash, then python, and takes a lock; lock clean-up can run past the
  10 s Stop/SessionEnd timeouts (from code, not observed). errors.log: 3 judge timeouts, none of that
  spend recorded; 2 later judge jobs left no result.
WAVE 1 IS COMPLETE (H01-H12, S01-S16 except S08 which H08 + the lead's own query covered, O01, O02).
W2b results so far (opus; not re-checked unless marked)
- D1 (smallest GithubMaster piece): 2 new files, small edits to 3 existing files, no new hook.
  loadout/kits/style/style.terse/install.py writes one native output-style file (target <= about 2 KB,
  0 hook bytes, 0 processes); loadout/stacks/rentGHM.py, a command-only table per plugin and per piece
  from transcripts and settings, holding A's floor check; a new fault in the existing doctor for denied
  app tools. Nothing new for B, C, F. Lists 8 decisions only Max can make. Written before K1/K2 reported.
- D2 (only existing switches): A: TE `toolprune_protect` = 5 MCP patterns + 8 names matches all 101
  GithubMaster denies; at the next fold TE gives back every deny it recorded (fold.py:150-160), but never
  the copies it has no record of (this worktree's). F: `loopguard.gate_min_turns=100000` means the haiku
  judge is never called while the model-free backstop stays (rules.py:87-88, 130-144). D:
  `CAVEMAN_DEFAULT_MODE=ultracave` + `CAVEMAN_REINFORCE=off` gives floor and break rules in 2,368 B at
  start, reaches subagents, 0 B per prompt. C: no setting delivers it. B: only the skill-listing budget
  (now 0.03).
- D3 (the meter first): transcripts already log every hook run (hook_success records: command, event,
  durationMs, stdout, timeouts), which does hooklab L5's job without wrapping. Its reading: TE's hook ran
  577 times, was the slowest hook of its event 371 times, about 3,257 s of added wait over 16 sessions
  (upper bound, busy PC). A: denied names were offered 305 times before the deny and 0 after; 3 denied
  tools had been called shortly before. F: runs of 3+ errors in a row hold 7,944 bytes, 0.04% of context.
  D's quality cannot be read from records; a live run is about $2.70 on haiku (its estimate).
- LEAD'S INDEPENDENT RE-RUN of D3's hook timing (GATE2; 6 GithubMaster folders, 24 files, 21 sessions,
  4,199 hook records, de-duplicated by uuid): tokeneconomizer 577 runs (count agrees), 4,772.4 s of
  hook run time in total, mean 8,271 ms; PostToolUse alone 520 runs, 3,980 s, mean 7,654 ms; it printed
  2,750 bytes in all. caveman (mode off) 30 runs, 1,063 s, mean 35 s; its UserPromptSubmit 16 runs,
  806 s, mean 50 s; 17 of the 30 not successful. CAVEATS: every hook is slow in these records (the 3,365
  runs my labels did not recognise average 8,086 ms), so the PC was heavily loaded and absolute
  milliseconds are inflated (a bare Python start is 383 ms when idle, hooklab L5); hooks of one event
  run in parallel, so my sum of run time is not wait time: D3's 3,257 s (time TE was the slowest) is the
  better "wait" figure. My source labels came from command text and left 80% of runs as "other".
- K1 (kill attempts on A, C, E; opus; scripts in scratchpad/k1/; not re-run):
  A RESTRICTED. The deny list does remove the tools: in sessions started after the deny file was
  written, 0 of the 101 names appear in any request (X2's 99 came from sessions started before it). The
  harm is live: in all 24 sessions checked the app's own instructions name 6 denied tools (start_session,
  show_pane, SendMessage and 3 others). A floor needs no new code: TE's `toolprune_protect` does it and TE
  gives the tools back at its next end-of-session pass (fold.py:150-160). Dead clauses: "give back when
  called" (a denied tool cannot be called); "protect all connectors" (it would protect almost all of the
  real saving, about 10-12 KB in Autotrade and in the home settings).
  C SURVIVES for TE's per-tool-call hook only: median 8.7 s per run, 11,892 s beyond the slowest other
  hook over 1,304 tool calls, measured while this mission's parallel sessions were running; the turn
  appears to wait for it. Caveman's hooks add nothing measurable beyond other plugins' hooks.
  E RESTRICTED to a report run on command, reading stored request records and hook timings; savings in
  reply behaviour stay UNASSESSED.
- K2 (kill attempts on B, D, F; opus; not re-run): B KILLED as a per-skill hide (Claude Code's
  skillOverrides has no effect on a plugin's skills; editing the plugin's files is lost at update); left:
  the global skillListingBudgetFraction; caveman's 19 unused descriptions shrunk to names = about 3.3 KB
  per session start; the listing actually sent is 33,379 B and caveman is 12.8% of it. D KILLED as a
  replacement of Concise: Concise (1,385 B) already has the short rule and "length by kind of question"
  and a per-turn reminder a custom style cannot carry; left: a measurement against Concise first; 3 short
  example replies fit the size law, 5 do not. F KILLED as a new piece: token-optimizer catches retry
  loops with no model (it would have missed 37 of 50 edit-and-fail turns); left: TE's own no-judge rule.
RECOUNT by script (lead): X1-X4 = 162 rows; PROPOSED 44, OBSERVED 11, EXECUTED 2, STERILE 34,
DEPRESSION 19, DECLINED 4, no child 48; every agent's own count agrees; no gaps, no repeated pairs.
DRAFT WRITTEN: xp/CROSS_BENCH_MISSION_2_DRAFT.md (English; 8 sections; 8 questions).
Final review batch: REF (opus hostile referee), NUM (sonnet number audit), RB (haiku rebuild check).
- RB: the draft extends CROSS_BENCH_MISSION_1.md and the protocol; no REDOES; shown 39 files (12 whole).
- NUM: 93 numbers checked, 88 matched, 5 corrected in the draft.
- REF FAILED the first version's headline and its timing evidence (xp/REF.md, read in full by me):
  the prune's removal of names IS a receipt; larger deny lists were never checked; hook durationMs is
  not run time and hook records are a selective sample (gate 2 withdrawn); every detached TE job goes
  through winspawn (fold at each SessionEnd, apply-pending, history import, repomap refresh, judge), so
  stopping the judge closes nothing; five worktree copies, not four; the "Concise does most of it" claim
  rests on a one-line system prompt, not the Concise style; Max's skillListingBudgetFraction is 0.03 by
  his own setting; the tool list is 77.7 KB per request (K1), not 0.83% of context.
- GATE 6 (lead, after REF): deny entries per checkout vs TE's record: C:/Autotrade 295 (13,976 B, recorded
  295); C:/Users/Max 199 (10,025, 199); C:/Autotrade.3 115 (3,694, 115); C:/GithubMaster 101 (3,328, 101);
  worktree multi-agent-system-design 115 (3,665, recorded 14); four other worktrees 101 each (recorded 0);
  entry-points worktree, autotrade.2, brain: no settings.local.json. TE recorded 724 entries in all.
SECOND VERSION of the draft written with errata E7-E12 and 10 questions. Agent runs in all: 47
(13 haiku, 20 sonnet, 14 opus). Sent to Max. Still open with Max: was the prune of app tools intended
(asked twice, unanswered); the 10 questions in the file. Nothing in any repo or settings file was changed;
the only change made was deleting the 23 te-spawn files on his word.
(superseded plan line follows) Next: merge X1-X6 into a shortlist; batch W2b = two kill attempts, three rival designs, one hostile referee;
then recount by script and draft the mission file (scratchpad, English).

Wave 1 results so far (each agent's file is xp/<ID>.md; figures are the agents' unless marked "re-run")
- H01: TE plugin 32 files; Claude Code loads 13 files, 19,226 bytes; other hosts 18 files, 61,854 bytes;
  README 59,957. lib/tokeneconomizer is a 21-byte stub whose target is absent.
- H03: caveman shows the model 20 skills (3,631 description bytes) + 3 agents (812). megacave and
  ultracave are hidden from the model. Visible skill bytes: terse modes 825, coding workflow 1,245,
  Cloud/gateway/measurement 1,561 (the agent's own split).
- H05: caveman's stats file ~/.claude/.caveman-history.jsonl: 11 sessions, 965 turns, 1,142,429 output
  tokens, 185,338,663 cache-read tokens; 64% of output unattributed to a mode; the code prints
  "Savings: unknown". CAVEMAN_DEFAULT_MODE=off is set, so caveman is off unless switched on.
  Per-session files: 28 off, 15 caveman.
- H11: TE knows 8 paths, 6 state folders; 34 sessions folded; about 141M effective tokens (TE's claim).

- H02: TE state. config.json is only {"history_import": true}. Ledgers: 174 session records, 13 with
  untool_applied (1,154 items in all), injected_chars 0 in every record, nudges 2 (one session, Autotrade.3).
  errors.log: 3 lines, all "sidecall claude: no reply (timed out after 180s)". bin/te is a shim that
  execs C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/TokenEconomizer-main/plugin/scripts/te:
  the engine's source is there, not in the plugin cache.
- H04: caveman is 23,136,916 bytes; a session reaches 236,065 automatically (1.02%: manifest, 6 hook
  files 152,755 bytes, 22 SKILL.md, 1 command, 3 agents), 133,020 more on command, 22,767,831 never.
  No MCP server is started for Claude Code. The three mode SKILL.md files are read at run time by the hooks.

Session was interrupted once (2026-11-17, evening) and resumed; H02 and H04 had written complete files.
Batch 2 launched after resume: H06 H07 H08 H09 H10 H12. Live gate GATE1 (tokens per Chinese character,
prediction written first: CJK >= 0.8 token/char, other 0.22-0.30) running as a background script -> xp/GATE1.txt.
Next batches: S01-S06; S07-S10, S12, S13; S14, S11 (claude-code-guide), O01, O02. Then wave 2 (opus).
doctorGHM at resume: starts/prototype/prototype.base on disk and not in PIECES.md (not this session's change; told Max).

GATE1 EXECUTED (once: S2). Script scanned 1,479 transcript files, 58,551 assistant messages; kept the 1,263
that are text only (no thinking, no tool call), >=200 chars, >=50 output tokens. Output in xp/GATE1.txt.
- Non-CJK text: median 0.363 output tokens per character (q1 0.344, q3 0.387), 0.362 per UTF-8 byte, n=1,260,
  9 model names. PREDICTED 0.22-0.30: WRONG, too low.
- CJK: only 3 messages contain any CJK (all claude-fable-5-2, none over 50% CJK). Least-squares fit on
  fable-5-2 (n=89): 1.641 tokens per CJK character, 0.384 per other character, R2 0.992. PREDICTED >= 0.8: held,
  but on 3 messages. Break-even implied: a wenyan reply must be under about 23% of the English character
  count to cost fewer tokens. Decider still owed: more text-only megacave messages, or a real token count
  of parallel texts.
- Side finding: 0.362 tokens per byte is 2.76 bytes per token. GithubMaster's bench assumes "about 4 bytes
  to a token" (STACKS.md), which would undercount by about 31% if input text tokenizes like this output text.
  Not checked on input text.

Batch 2 results
- H07 (token shares, all transcripts, de-duplicated by message id): 272 sessions, 58,592 assistant
  messages, 14.15B tokens. Cache reads 97.41%; output 0.38% (54.0M); output is 14.71% once cache reads
  are left out. GithubMaster folders: 19 sessions, output 0.95% (4.30M), 16.08% without cache reads.
  Median output per assistant message 380 (all), 677 (GithubMaster). Not re-run by me.
- H08 + my own read-only query of token-optimizer's trends.db (RE-RUN, agrees): savings_events 19 rows,
  693,512 tokens "saved", $1.0419. By kind: resume_lean 2 rows 652,454 (code labels it 'estimated');
  verbosity_steer_measured 7 rows 36,058 ($0.90); hint_followed 1 row 5,000; verbosity_steer 9 rows 0.
  Bash compression: 7 runs 30,378 -> 8,658 tokens; 484 runs skipped (0 saved); bash_coverage: 976 of
  1,173 commands 'not_read_only'. Token counts in its code are proxies (chars/3.3, bytes//4), not a
  tokenizer (H08, not re-read by me). Its own session_log: 63 sessions, 1,158,074,579 input tokens,
  8,101,390 output. So its recorded savings are about 0.06% of the input it recorded. No overhead ledger found.
  data/cache_health.json: wasted_tokens 36,886,863, "avoidable_behavioral_usd" 356.22 (its estimate of waste, not a saving).
- H10 (GithubMaster rules; not re-checked): the layout guard's master profile refuses any new .md outside
  templates and skeletons; sacred/ holds 2 files and new-files-and-folders.md governs autotrade.2;
  .claude/settings.json does not deny .mcp.json although checkupGHM.py:226-228 expects it (inferred, not run).
- H12: 15 plugins enabled for GithubMaster show the model 71 entries, 15,884 description bytes; caveman 28.2%.
- Owed from this: H14 "what fills the context" (bytes by source: tool results, assistant text, thinking,
  user, hook text) because output is under 1% of tokens but assistant text is re-read every later turn.

- H09 + my own check (RE-RUN, agrees): tokeneconomizer's toolprune writes permissions.deny into each
  checkout's .claude/settings.local.json (H09: denylist.py:240-262 in the SLOP source; not read by me).
  C:/GithubMaster/.claude/settings.local.json and this worktree's copy are byte-identical (sha 15e4b2d6d4d5):
  101 denied tool names, 3,328 bytes of names. They are: all 20 claude-in-chrome tools, 19 ccd_session_mgmt,
  13 ccd_sidebar, 6 ccd_host, 6 scheduled-tasks, 5 ccd_pr, 4 ccd_view, 4 ccd_window, 4 terminal,
  3 ccd_session (start_session, list_start_targets, move_to_cloud), 3 mcp-registry, 2 ccd_connectors,
  2 ccd_directory, 2 ccd_settings, and built-ins FetchInboxMessage, ListAgents, ListPlugins, ListSkills,
  SearchSkills, SendMessage, SendToProject, SendToProjectContext.
  SHARP EDGE: this session's own app instructions tell the model to call start_session, list_sessions,
  show_pane, ccd_pr get_status/bind_pr, ccd_settings, open_session_in and SendMessage. All are denied here.
  A prune by observed use removed rarely used tools that the harness still instructs the model to use.
  TE's status says "applied: -" for this worktree because the file was copied in, not written by TE:
  its record and the file disagree. User settings: outputStyle Concise; tokeneconomizer, caveman,
  token-optimizer all enabled at user level.
Batch 3 launched (sonnet): S01 S02 S16 S15 S03 S04. H06 (haiku, transcript tool census) still running.

Batch 3 results (sonnet; none re-checked by me yet unless marked)
- S04: caveman has 22 skills, 20 listed to the model. caveman/ultracave/megacave share only 4 exact
  lines (headings); their overlap is paraphrase, not counted. megacave/SKILL.md:14 "Token savings are
  small and noisy; never claim them" (seen by me earlier). 5 Caveman Cloud skills: 28,173 B on disk,
  928 B listed, need gateway.caveman.so and an account; caveman-learn 11,515 B needs the caveman CLI.
  6 workflow skills 4,635 B, no savings claim. Only numeric claims: "33.2% fewer tokens"
  (caveman-help:29, data unchecked), cavecrew "1/3 the tokens" (cavecrew:23, no method).

- S01: TE README (59,957 bytes, 916 lines, read whole) states NO measured saving for any mechanism.
  Only cost figure: one Hermes judge call "about 14k effective tokens" (R:536-538) against a ~1,500-token
  judge prompt (R:881). Defaults: microskills, repomap, history_import OFF; toolprune auto and loopguard
  nudge are the "on" values. With defaults the only model calls are loopguard's judge and redirect writer
  (Haiku via `claude -p`); toolprune makes none. Facts block capped at 150 tokens, repomap at 2,048.
  README admits it does not cover whether a redirect changes a real model's course. It says "no call is
  sent file contents or your prompts" while the fact proposer reads command lines, error lines, file names.

- S03: caveman hooks. Mode off (this PC's default): SessionStart prints "OK" (2 bytes, activate.js:425),
  0 bytes per prompt and per subagent; SessionEnd still appends a stats line; node starts 3 times per
  session plus once per subagent. Fresh-install default is "caveman" (config.js:205). Only 3 rule texts
  exist (caveman, ultracave, megacave); lite/full -> caveman, ultra -> ultracave, wenyan names -> megacave.
  Injected per session start and per subagent: caveman 4,548 bytes, ultracave 2,368, megacave 2,708.
  Per prompt a one-line reminder: 409, 427, 385 bytes. Stats record observed output and cache-read
  counts only; "Savings: unknown" hard-coded (stats.js:346). No network code in src/hooks/*.js.
  Not read line by line: config.js:264-805, install and statusline scripts.

- S15: TE project evidence triage. No raw results in the tree (no csv/jsonl/row.json). Every headline
  figure (18.4-30.9% cost cut, 30 of 30 cells, Pass@1 up in 4 of 5) is DATA-ABSENT;
  docs/assets/results_overview.py:13-15 says the numbers are copied from the paper and "nothing here is
  computed from runs in this repository". README says 277 SWE-Bench tasks; the project's code and tests
  say the published run was 229 (277 = 229 + 49 - 1): CONTRADICTED. The plugin's own overhead has no
  experiment; sidecall is untested; experiments used the agent's own model, not the cheap side model.
  Only overhead number: about 25k tokens in one staged run (n=1). Micro-skills showed no saving in the
  one reported test. Security-benchmark results (6-20%) not reproducible here.

- S16 (RE-CHECKED in code by me: tokeneconomizer/plugin/config.py:156-173): defaults toolprune="auto",
  toolprune_evidence=10 prompts, toolprune_min_sessions=2, toolprune_sessions=5, toolprune_quiet_minutes=60,
  toolprune_protect=[] (the user's own never-prune list, names or patterns such as mcp__headroom__*),
  microskills="off" (max 4 facts, 150 tokens), repomap="off" (2,048 tokens), loopguard="nudge".
  S16 (not re-checked): a tool is denied once it was in the catalog and never called (subagents
  included) for 2+ sessions and 10+ prompts, or 5+ sessions; written after 60 min idle; given back by
  `te toolprune restore`; a fixed 43-name protected list; NO guard for tools the host prompt refers to;
  none of GithubMaster's 101 denied names is protected; the user-level (C:/Users/Max) file has 199 TE
  rules. Sidecall = haiku via `claude -p`, 180 s timeout; loopguard's judge is its only trigger here.
  No mechanism measures its own benefit.
- S02 (not re-checked except where marked): the engine is Python source in the SLOP repo, the plugin
  cache holds only shell scripts; no download, no integrity check. Every tool call starts sh then
  python, imports about 60 modules and rewrites a session JSON (hooks.json has no matcher).
  errors.log's three lines are the loopguard judge timing out; successful judge calls cost about
  9.4k-10.2k effective tokens each. Tool deny lists applied in 11 GithubMaster sessions and 2 autotrade-3.
- SECURITY (RE-RUN by me, names and counts only, no value printed): TE's Windows fallback spawn
  (plugin/winspawn.py) writes the command AND THE FULL ENVIRONMENT to te-spawn-*.json in its state
  folder and is meant to remove it. 23 such files are left on disk (S02 said two): 12 under
  repos/autotrade-3-41a3b4af80/claude, 8 under repos/autotrade-d19ce79c66/claude, 3 under
  repos/githubmaster-1822d08cfc/claude (one of them empty). Dated 2026-11-14 to 2026-11-16. Each
  non-empty one holds 122-126 environment variables, 12-13 of them with secret-like names
  (KEY/TOKEN/SECRET/PASSWORD/AUTH). Asked Max whether to delete them; not touched.
Batch 4 launched (sonnet): S05 S06 S13 S07 S09 S10.
- H06 (transcript tool census, 1,479 files, 0 parse failures; not re-run): caveman is the only one of
  the three plugins ever invoked: 19 entries in 7 sessions (all projects), 15 in 5 sessions
  (GithubMaster): Skill caveman:caveman 11, cavecrew 1, ultracave 1; Agent cavecrew-reviewer 2;
  slash /caveman:caveman 4. Its other listed skills (6 workflow, 5 Cloud, learn, compress, explore,
  stats, commit, review, help, init) show 0 invocations. tokeneconomizer and token-optimizer: 0
  invocations of any command or skill (they act through hooks). GithubMaster top tools: Bash 2,945,
  Read 1,139, Edit 798; Skill 43; Agent 317 (lean-worker 189).
Batch 2 is complete (H06 H07 H08 H09 H10 H12). Batch 3 is complete (S01 S02 S03 S04 S15 S16).

Second interruption (2026-11-17 about 20:15). On resume Max answered "Yes, delete them": the 23
te-spawn-*.json files were deleted by exact name (permanent); 0 remain. The cause is untouched: TE's
Windows fallback spawn can write more. doctorGHM at this resume: guards/rebuild/rebuild.notice not in
PIECES.md; gate-sent-back.json and notice-ledger.jsonl untracked at the root (not this session's; told Max).
Batch 4 survivors: S05.md and S13.md complete; S09 was a placeholder; S06 S07 S10 absent.
Batch 4b launched: S06 S07 S09 S10 (re-run; S09 and S10 narrowed to GithubMaster transcripts) + S12 S14.
Still to launch: S11 (claude-code-guide), O01, O02, then wave 2.

- S13 (megacave and modes; read in full by me): the three rule texts are the three SKILL.md bodies
  (caveman 4,430 bytes / 9 rules, ultracave 2,248 / 6, megacave 2,589 / 6); legacy ids all map to these.
  ONE dataset separates the modes: evals/snapshots/results.json, claude-opus-5-5, 10 English prompts,
  one run per cell, skill text 3.1.0 (not the installed 4.1.0), replies only, no usage field, tokens
  approximated with OpenAI's tiktoken. Caveman's own published medians versus an "Answer concisely."
  control: caveman 3%, ultracave 35%, megacave 9% fewer output tokens (CLAIMED; tiktoken absent here, not
  recomputed). Recomputed by the agent from the same file, pooled characters versus that control:
  caveman -6.6%, ultracave -40.6%, megacave -63.1% characters but only -38.8% bytes. "Answer concisely."
  alone is -37.0% characters versus no instruction. Megacave replies are 25.5% CJK characters.
  No fidelity result per mode is committed; no input-cost measurement; benchmarks/results is empty.
  docs/HONEST-NUMBERS.md:36-39 itself says fixed overhead can exceed output savings.
- My inference from S13 + GATE1 (S2, rests on 3 CJK messages): pooled megacave reply 6,745 chars with
  1,718 CJK -> about 1.641*1718 + 0.384*5027 = 4,750 tokens; terse control 18,266 chars -> about 7,014;
  ultracave 10,843 -> about 4,164. So megacave about -32% and ultracave about -41% versus the terse
  control on these rates: megacave saves the most characters and fewer tokens than ultracave.

Added by Max mid-mission: megacave as a third subject; his own protocols as further subjects; read
articles on how LLM meaning forms and how far it can be nurtured in context (done: xp/READINGS.md);
run agents in batches (6 at a time).

Rules for this mission: no repo is changed; nothing installed, wired or committed; third-party hooks are not run.
