# CROSS-BENCH mission 2 (2026-11-17): tokeneconomizer x caveman, with megacave and Max's protocols

Draft for discussion, run under `C:/SLOPprotocols/CROSS_BENCH_PROTOCOL.md`. Nothing is installed, wired
or committed and no repo or settings file was changed. One thing was changed on Max's word: 23 leftover
files holding his environment variables were deleted (section 5). This file and its working files are in
the session scratchpad, not in a repo.

This is the second version. A hostile referee (`REF.md`) failed the first version's headline and its
timing evidence; section 6 lists what it overturned.

```
CP-MISSION:
  A = the parts of tokeneconomizer (TE)      B = the parts of caveman (CV), megacave among them
  further subjects = Max's protocols (KERNEL, SPARK, COUNTERWEIGHT, rent ledger, drift detector,
                     loadout card), his hooklab L1-L8, six papers on how models hold and take on language
  overrides = A01=object, D14=exhaustive, D01=162, C17=2 (the two predictions locked before gate 1), I02=on,
              G09=terse, O01=addendum-only (nothing written to a repo)
  budget = one session, agents in batches of six      success = one file Max can discuss
```

Tags: **[me]** checked by the lead session itself; **[agent]** reported by one agent and not re-checked;
**[own]** a tool's claim about itself. Bytes are bytes, not tokens, unless a line says tokens.

## 1. The result

1. **One part of the two tools has a receipt on this PC, and it is the part that also does harm.** TE's
   tool prune really removes tools from the session: 101 names (3,328 bytes) in GithubMaster, none of
   them in this session's tool list [me]. It wrote 724 deny entries in all [me]: 295 into `C:/Autotrade`
   (13,976 bytes), 199 into the home folder (10,025), 115 into `C:/Autotrade.3`, 101 into GithubMaster, 14
   into one worktree. Among GithubMaster's 101 are tools this app tells the model to use. The other 18
   parts of the two tools have no receipt: 7 cannot fire as configured, 9 are dormant, 2 more do harm
   [agent X6, classed before the prune's effect was confirmed].
2. **Caveman's job is small here, and nobody has measured it against what is already on.** Reply prose is
   1.4% of what enters GithubMaster's context [agent S09]; output is 0.38% of all tokens on this PC
   [agent H07]. Caveman's only dataset compares its modes with a one-line system prompt, "Answer
   concisely.", which replaced Claude Code's whole system prompt in that test: that line alone removed
   37.0% of characters, caveman 6.6% more, ultracave 40.6% more [agent S13; re-derived by the referee].
   Max's sessions run the "Concise" output style, a different and longer text. Whether caveman adds
   anything on top of Concise is UNMEASURED.
3. **The cross did not produce a third plugin.** Four agents crossed 162 pairs, each working alone from the
   same fact sheet, and two more computed ceilings and the residue; six candidate children (A to F) came
   back from several of them, with a verdict on megacave (G). After two kill attempts and the referee,
   what stands is: one setting that gives the app's tools back, one measurement to run before any style
   changes, one on-command report (the only new code worth writing first), and two open costs nobody has
   measured properly (TE's hook on every tool call; the tool list itself).
4. **Megacave** removes the most characters and, on caveman's own figures, fewer tokens than ultracave (9%
   against 35%) [own]. One Chinese character cost about 3.7 to 4.5 times an ordinary character here,
   depending on the fit, from only 3 messages [me]. What megacave gives the children is two properties,
   not its register: it is hidden until called, and its text says "Token savings are small and noisy;
   never claim them."
5. **Max's rule** (as worded in `loadout/kits/plugins/plugins.lean/install.py:10-12` [me]): a plugin stays
   on unless it gets in the way of a GithubMaster piece, and its token cost is never by itself a reason to
   switch it off. Nothing below switches a plugin off. Two of the questions change a plugin's setting;
   each says what capability that removes.

## 2. The gates that were run

| Gate | What | Predicted | Got | Grade |
|---|---|---|---|---|
| 1 | output tokens per character, 1,263 text-only messages [me] | other text 0.22-0.30; CJK >= 0.8 | other text median 0.363 over 1,260 messages (WRONG, too low); CJK 1.53 to 1.64 by fit, on 3 messages | S2; the CJK figure S3 |
| 2 | hook run time in GithubMaster transcripts [me] | none written first | DOES NOT HOLD: see below | void |
| 3 | is TE's deny list really in force [me] | not written first | 101 names in `C:/GithubMaster/.claude/settings.local.json`; none is in this session's tool list; in sessions started after the file was written, 0 of 101 appear in any request [agent K1] | S1 |
| 4 | token-optimizer's own savings ledger [me] | none | 19 events, 693,512 tokens, $1.04, against 1,158,074,579 input tokens it recorded (0.06%) | S1 for what the ledger holds; the figures are its own estimates |
| 5 | recount of the cross tables by script [me] | agents' own counts | 162 rows, every count agrees | S1 |
| 6 | deny entries per checkout against TE's own record [me] | none | table in section 5 | S1 |

**Gate 2 is withdrawn as evidence of time cost.** I summed `durationMs` over hook records and reported TE
at 577 runs and 4,772 s. The referee showed why that cannot be used: the field exceeds the hooks' own
timeouts (caveman's SubagentStart shows a median of 81 s against a 30 s limit), so it is not the hook's own
run time; hook records are a selective sample (token-optimizer's hook covers almost every tool yet has a
record on 204 of about 893 TE-hooked calls); three scripts gave three run counts (577, 893, 1,304); and
where a sibling hook is recorded, TE was the slowest in 8 of 204. All of it was taken while this mission's
agents loaded the PC. What stands is structural, from code: TE's hook has no matcher, so every event
starts a shell and then python [agent S02, O02].

Side finding of gate 1: 0.362 tokens per byte is 2.76 bytes per token. GithubMaster's bench assumes "about
4 bytes to a token" (`STACKS.md`). If input text tokenizes like this output text, the bench undercounts
tokens by about 31%. Not checked on input text.

## 3. The 162 pairs

| Agent | Scope | Rows | PROPOSED | OBSERVED | EXECUTED | STERILE | DEPRESSION | DECLINED | no child |
|---|---|---|---|---|---|---|---|---|---|
| X1 | TE parts x CV parts C1-C5 | 35 | 8 | 2 | 0 | 7 | 2 | 1 | 15 |
| X2 | TE parts x C6-C9 and megacave | 49 | 4 | 4 | 1 | 10 | 11 | 1 | 18 |
| X3 | Max's protocols and hooklab x both tools | 46 | 18 | 4 | 0 | 8 | 3 | 2 | 11 |
| X4 | six papers x parts | 32 | 14 | 1 | 1 | 9 | 3 | 0 | 4 |
| all | | 162 | 44 | 11 | 2 | 34 | 19 | 4 | 48 |

Recounted by script from the four files; the rows themselves are in `X1.md` to `X4.md` beside this file.
A pair that yields nothing stays counted (invariant 11). X5 computed ceilings per lever and X6 classed
every part by rent; neither is a table of crosses.

## 4. The children, after the kill attempts and the referee

| | Child as first proposed | Verdict | What is left |
|---|---|---|---|
| A | The tool prune never denies a tool the app's instructions name | RESTRICTED [agent K1; referee] | No new code. TE's own `toolprune_protect` (empty by default [me, `plugin/config.py:167`]) takes patterns. With host-app patterns set, TE gives back the denies it recorded, but only when its end-of-session pass next runs for that checkout, not in shadow mode, and never for copies it has no record of. Dead clauses: "give back when called" (a denied tool cannot be called); "protect every connector" (that is where the larger deny lists are). |
| B | Never-used listing entries hidden until called, as megacave is | DECLINED by a setting Max already made | A plugin's single skill cannot be hidden in a way that survives its update [agent K2]. The native lever is the listing budget, and Max's user settings set it to 0.03, three times the default, so every description is listed by his choice; it would have to fall to about 0.005 before anything dropped [agent D2]. Sizes for reference: the listing really sent is 33,379 bytes, caveman 12.8% of it [agent K2, one session]. |
| C | A part with nothing to do starts no process | STRUCTURE STANDS, COST UNMEASURED [referee] | TE's hook starts a shell and python on every event and no setting stops that [agent D2; referee, `controller.py`]. What it costs in seconds is not known: gate 2 is void. Whether caveman's hooks cost anything is not established either way. |
| D | A custom output style replaces "Concise" | KILLED as a replacement [agent K2] | Concise (1,385 bytes, read from a minified binary, so inference grade) already has a short rule and "length by kind of question", and a per-turn reminder a custom style cannot carry. Left: a measurement against Concise first. |
| E | One rent ledger for both tools | RESTRICTED to a report run on command [agent K1; referee] | Request records in the transcripts hold each request's tool list and system text, so presence of a tool can be read exactly. Hook records are a selective sample and their durations are not run times, so hook cost needs its own meter (hooklab L5). Savings in reply behaviour stay unassessed. |
| F | Loop guarding without a second model process | KILLED as a new piece [agent K2] | Token-optimizer already catches retry loops with no model. TE's judge can be kept from waking by pinning `loopguard.gate_min_turns` while its model-free backstop stays [agent D2; confirmed in code by the referee, `config.py:133`, `controller.py:363`; K2 said no such setting exists and was wrong]. Loops recorded are small: runs of 3+ errors hold 7,944 bytes, 0.04% of context [agent D3, not re-run]. |
| G | Megacave | not a saver | Stays as it is: hidden, called by hand. |

Not taken forward, with the reason: microskills and repomap (off; 0 facts in 174 session records; "no
saving in the one reported test"; overlap native auto memory); cavecrew (3 invocations ever);
caveman-compress (0 invocations; sends file text to a model provider); a learned per-repo shorthand
(paper R5: it costs context every session and loses to existing word meaning).

## 5. Things found on the way that Max should know

**TE's deny lists, per checkout** [me, gate 6]:

| Checkout | Denied tool names | Bytes | TE's own record |
|---|---|---|---|
| `C:/Autotrade` (listed in Max's directory as archived, read-only) | 295 | 13,976 | 295 |
| `C:/Users/Max` | 199 | 10,025 | 199 |
| `C:/Autotrade.3` | 115 | 3,694 | 115 |
| `C:/GithubMaster` | 101 | 3,328 | 101 |
| worktree `multi-agent-system-design-2b34f0` | 115 | 3,665 | 14 |
| worktrees `dazzling-einstein-f7999e`, `github-masters-installation-b759c6`, `githubmaster-docs-cleanup-aed2de`, `graphify-meaning-storage-design-df8efc` | 101 each | 3,328 each | 0 |

- **TE removed tools this app relies on.** GithubMaster's 101 include `start_session`, `show_pane`, the PR
  tools, `SendMessage`, every claude-in-chrome tool, the terminal and scheduled-task tools [me]. Its rule:
  in the catalog and not called for 2 sessions and 10 prompts, or 5 sessions
  [me, `plugin/config.py:162-166`]. The session sees them as simply missing, with no explanation
  [agent O02]. In five worktrees the list is there and TE has no record of writing it, so its own
  restore command would not remove it there.
- **TE wrote the full environment to disk.** Every background job TE starts on Windows goes through one
  path: the session-end pass, applying a pending prune, the history import, the repo-map refresh and the
  loop judge [referee, `context.py:88-89`]. When Windows refuses the first way of starting the job, TE
  writes the command and every environment variable to `te-spawn-*.json` and relies on the child to delete
  it. 23 were left, each non-empty one with 12 to 13 secret-named variables [me; names counted, no value
  printed]. Deleted on Max's word. The cause is untouched and no setting closes it, so more can appear at
  any session end.
- **TE sends a digest out by default** while loopguard is on: through `claude -p` on haiku, to the
  session's own provider: the first 90 characters of each recent shell command, file basenames, grep
  patterns, tool names; no prompt text, no file contents [agent O01]. A judge call costs about 9.4k to
  10.2k tokens; 3 timed out at 180 s; that spend is not in its ledger [agent S02, O02].
- **TE's own numbers have no data behind them here.** Its README states no measured saving for any
  mechanism; the project's headline figures are copied from a paper with no raw results in the tree; the
  README says 277 tasks where its own code says 229 [agent S01, S15].
- **Caveman is 23 MB of which a session reaches 1.02%** [agent H04]. On this PC its mode is off by default
  [me], and no GithubMaster session ever had a mode on [agent S10]. Of its listed entries (21 or 23,
  sources differ) 3 were ever invoked in 1,479 transcripts: `caveman:caveman`, `cavecrew`,
  `cavecrew-reviewer`; hidden `ultracave` once [agent H06, K2]. Its own stats print "Savings: unknown"
  [agent S03].
- **The tool list itself was never sized.** The 0.83% of context I first gave for it is only the short
  notice of deferred tools. Request records show a tools list of 77.7 KB per request against 33.6 KB of
  system text [agent K1, one reading]. That is the largest thing nobody in this mission measured.
- **GithubMaster's doctor** reported, at this session's two resumes: `starts/prototype/prototype.base` and
  `guards/rebuild/rebuild.notice` on disk and not in `PIECES.md`; `gate-sent-back.json` and
  `notice-ledger.jsonl` untracked at the root. Not this session's doing; not touched.

## 6. Errata of this session (incident first)

- E1. I said TE had pruned 0 tools in GithubMaster. That was this worktree's status line only.
- E2. I gave TE's listing cost as 1,310 bytes, counting a folder Claude Code does not load. Two later
  readings: 670 description bytes over 7 commands [agent H12]; 865 bytes in the listing actually sent
  [agent K2].
- E3. I said megacave cost 385 bytes per prompt in this session. Caveman's hooks never switched a mode on
  here; the Classical Chinese replies were self-applied from the skill file.
- E4. I gave caveman's share of the listing as 28.2% (its share of description bytes among enabled
  plugins); of the listing actually sent it is 12.8% [agent K2].
- E5. Gate 1's prediction for ordinary text was wrong (0.22-0.30 predicted, 0.363 measured).
- E6. I repeated an agent's "two leftover spawn files"; my own count found 23.
- E7. The first version of this file opened with "neither tool has a receipt". My own gate 3 contradicted
  it: the prune's removal of names is a receipt. Caught by the referee.
- E8. I reported hook seconds (gate 2) as a result and told Max that TE's hook "ran for 4,772 seconds".
  The field is not run time and the sample is partial. Withdrawn.
- E9. I wrote that stopping the loop judge would close one of two ways environment files get left behind.
  Every background job TE starts uses that path; stopping the judge closes nothing.
- E10. I wrote "four worktree copies"; there are five. I wrote "4 of 23 entries invoked"; it is 3 listed
  entries plus one hidden mode.
- E11. I wrote that the Concise style "does most of" caveman's job. The test behind that used a one-line
  prompt, not the Concise style.
- E12. I recommended lowering the skill-listing budget without saying Max had set it to 0.03 himself.

## 7. Limits

- Most rows rest on one agent's reading; only the lines tagged [me] were re-checked. Where two agents
  disagreed and nobody settled it, the line says so. Agents reported their own model IDs (haiku, sonnet,
  opus 5.5); that is their statement, not proof.
- The four crossing agents all read the same fact sheet, written by me. Their agreement is not four
  independent confirmations.
- Bytes entering the context, each item counted once, stand in for cost throughout. That ignores
  re-sending on every request and the price difference between cache reads and writes.
- No correctness check exists for any terse mode: caveman's one dataset is 10 prompts, one run, an older
  rule text, an OpenAI tokenizer, a replaced system prompt. The papers read are about maths tasks and
  other models.
- The CJK token rate rests on 3 messages, none over 50% CJK, one model.
- What the Concise style contains was read from a minified program file by one agent.
- The mission's own cost was not measured. Agent runs, counted by me from this session's own launches and
  in no other record: 47 (13 haiku; 20 sonnet, of which 4 were re-runs after an interruption and 1 a
  documentation lookup; 14 opus). The session was interrupted twice.
- Protocol step 8: a small model read this file's first version against 39 existing files in
  `C:/SLOPprotocols` (12 whole, 27 by their first 1,500 characters) and answered that it extends
  `CROSS_BENCH_MISSION_1.md` and the protocol and redoes none [agent RB]. A sonnet agent checked 93 numbers
  of the first version against their sources: 88 matched, 5 were corrected [agent NUM]. This second
  version was not re-audited.

## 8. Questions

1. **Give the app's tools back.** Shall `toolprune_protect` be set to the host-app patterns (the app's own
   MCP servers, claude-in-chrome, terminal, scheduled tasks, plus the 8 built-in names)? This removes no
   capability. TE then restores what it recorded the next time its end-of-session pass runs in each
   checkout; the five worktree copies would have to be cleaned by hand. These are your settings files; a
   session cannot edit them. Recommended: yes.
2. **The other deny lists.** TE wrote 295 entries into `C:/Autotrade`, which your directory calls
   archived and read-only, 199 into your home folder and 115 into `C:/Autotrade.3`. Shall those stay until
   the report in question 5 shows which of them name tools you use? Recommended: yes, look before
   restoring; nobody checked them.
3. **The loop judge: leave it for now.** It has cost about 10k tokens a call for 2 nudges ever, and
   switching it off removes a capability and does not close the environment-file leak. Shall it stay as
   it is until the report shows whether its nudges changed anything? Recommended: yes.
4. **The environment-file leak.** No setting closes it. Is the TokenEconomizer source in
   `C:/SLOPGITREPOS_andOtherpeoplesFormats` yours to change, or someone else's to report to? This one
   needs your answer before anything can be recommended.
5. **First new code: the report.** Shall an on-command report (per plugin and per piece: what it put into
   requests, read from request records; what it changed; a rent class) be the first and only thing built,
   in GithubMaster, reusing hooklab L8 and the bench? Recommended: yes. Open inside it: its place
   (`loadout/stacks` beside the doctor, or `workshop/bench`), and whether it may read every project's
   transcripts. It should size the tool list first.
6. **Measure before any style change.** Shall the terse question be settled by one run first: the Concise
   style alone, Concise with ultracave, on the same prompts, with real token counts and a correctness
   read? One agent put a haiku run at about $2.70 (its estimate, not checked). Recommended: yes, and no
   style file until it is read.
7. **Your listing budget stays.** You set the skill-listing budget to 0.03, three times the default, so
   everything is listed. Shall it stay as you set it? Recommended: yes.
8. **TE's hook on every tool call.** Shall its cost be measured on an idle PC with a real meter (hooklab
   L5) before anything is decided about it? Recommended: yes.
9. **Megacave.** Shall it stay exactly as it is, a mode you call by hand, with no saving claimed for it?
   Recommended: yes.
10. **Where this lives.** Shall this file and its working files stay in the scratchpad until you name a
    place? Recommended: yes; a reboot can clear the scratchpad, so name one if you want them kept.
