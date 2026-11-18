# REF: hostile referee of CROSS_BENCH_MISSION_2_DRAFT.md (2026-11-17)

Read-only. Re-derived from evidence files, TE source, caveman evals, settings files and GithubMaster transcripts.
Scripts were inline `python -B -`, nothing saved, nothing executed from either plugin. Harness model: claude-opus-5-5.
"D:n" = draft line n.

## 1. Grades

### Section 1, "The result"

1. "Neither tool has a receipt of benefit." **FAIL.**
   - The draft cites X6, which was written before K1. X6 sec. 2 itself names the test that would give T1 a receipt:
     are the denied names absent after the deny? K1 G-A1 ran that test. In fresh sessions 0 of the 101 names
     were listed, and K1 states: "T1's 3,328 B (GithubMaster) is a real byte receipt." The draft's own gate 3
     (D:49) and SHORTLIST.md:13-14 ("saving: 3,328 bytes of names") repeat the result. So the draft's
     "0 receipted" contradicts its own gate.
   - The larger receipt candidates are elsewhere, and I re-read them from disk.
     - C:/Autotrade/.claude/settings.local.json holds 295 denies (13,976 B).
     - C:/Users/Max/.claude/settings.local.json holds 199 (10,025 B).
     - TE's untool_applied.json records both, plus 115 in C:/Autotrade.3.
     - Nobody checked whether those names are absent in Autotrade sessions, but the mechanism is the same one K1
       verified.
   - Not reported anywhere: TE wrote 295 deny entries into C:/Autotrade, which Max's CLAUDE.md lists as
     "archived, read-only".
   - "7 cannot fire, 9 dormant, 3 harm" matches X6:32. "19 parts" was tallied by hand (X6:33).
2. "Its job, measured." **FAIL** on two clauses. The rest passes.
   - "1.4%" (S09:20) and "0.38%" (H07) pass.
   - "The Concise style ... does most of it" fails. I reproduced the caveman numbers from
     caveman/4.1.0/evals/snapshots/results.json: terse 18,266 chars against baseline 29,014 is -37.0%; caveman is
     -6.6%; ultracave -40.6%.
     - The tested arm is the one-line system prompt "Answer concisely." The evals README:11-15 and
       llm_run.py:137-146 (`--system-prompt-file`, `--setting-sources project`) show this.
     - In that test the system prompt REPLACES Claude Code's own system prompt. So the run had no Claude Code
       prompt and no output style.
     - Concise is a 1,385 B style plus a 94 B reminder each turn (K2). No measurement exists against Concise
       (K2:94-95, said in so many words). The claim moves the result from one prompt to another.
   - "Its tool list is 0.83% of context" fails. The 0.83% is `deferred_tools_delta` attachments only
     (X5:79; S09:41), and X5:79 says tool schemas are not in transcripts.
     - K1 then found `api-request-shape` records, with a tools list of 77.7 KB per request against a 33.6 KB
       system text.
     - So the tool list is not measured at 0.83%.
   - "Nothing trims single entries" contradicts row B. The native budget collapses single least-used entries
     to their names.
   - "Caveman adds 3 to 6%": the character figure is 6.6%. That is minor.
3. "Four agents ... came back with the same six children." **FAIL.**
   - SHORTLIST.md:3-4 says the children came "from several of them", not all four. Example: A's sources are
     X1, X2 and X3, not X4.
   - The agents were not independent. All four read the same FACTS.md.
   - The rest of the item ("three settings, one measurement, one report, one code-only cost") is the draft's
     own framing. Its C leg is undermined in row C below.
4. Megacave. **Ranking: PASS on caveman's own data. "Because ... 4.3 times": FAIL as a causal claim.**
   - 1.641 / 0.384 = 4.27. That comes from a three-parameter fit on 89 fable-5-2 messages, of which only 3
     contain CJK, all under 50% CJK (GATE1.txt:3-7).
   - The same file's all-model fit gives 1.527 / 0.416 = 3.7x. Against the 0.363 median the ratio is 4.5x. The
     factor depends on which fit is chosen.
   - The ranking itself rests on caveman's tiktoken counts (an OpenAI tokenizer) and on character counts, not on
     the 4.3x figure.
   - The two "properties" claims (hidden until called; "never claim them") pass (H03, megacave SKILL.md:14).
5. Max's rule. **PASS on wording.** C:/GithubMaster/loadout/kits/plugins/plugins.lean/install.py:10-11 matches.
   "Nothing below switches a plugin off" passes literally. See sec. 1(f) below for what it does instead.

### Section 4, "The children"

- **A: PARTLY FAIL.**
  - The mechanism passes. `_Protected.__contains__` uses fnmatch on the patterns (adapter.py:62-73).
    `protect=ctx.config.toolprune_protect` is passed in at fold.py:472. fold.py:150-160 restores only entries TE
    recorded.
  - "Gives back every deny it recorded" is conditional, and the draft does not say so. The give-back happens only:
    - when a fold runs for THAT checkout, after a live session ends;
    - not in shadow mode (fold.py:155);
    - not for imported sessions;
    - and only for the host-class patterns, not for the 295/199 records.
  - A checkout that never gets another session never gets its tools back.
  - "Four GithubMaster worktrees hold such copies": FAIL. Five do.
    - dazzling-einstein, github-masters-installation, githubmaster-docs-cleanup and graphify-meaning-storage
      each hold 101 with 0 recorded.
    - multi-agent-system-design holds 115, of which TE recorded only 14. The other 101 are unrecorded
      (O02:95-97; re-read by me).
- **B: PASS on sizes** (3,316 B, 33,379 B, 12.8% are K2's, one session).
  - **UNDECIDABLE** that the native budget drops the "least-used" first: K2 did not resolve the priority function.
  - Omitted: Max's user settings already set `skillListingBudgetFraction` to 0.03, three times the default
    (settings.json:4; D2:13, 48).
  - D2:54 says it would have to fall to about 0.005 before anything is dropped, if the window is 1M.
- **C: FAIL on its evidence.**
  - Token-optimizer's PostToolUse hook has matcher `Bash|PowerShell|Read|Glob|Grep|Agent|Edit|Write|...|mcp__.*`
    (its hooks.json). So it runs beside TE on almost every tool call.
  - Yet my de-duplicated scan of GithubMaster transcripts (341 files incl. subagents, 9,554 unique hook records)
    found:
    - 893 TE PostToolUse runs;
    - only 204 calls where a sibling hook has a record;
    - on those 204, TE was the slowest in only 8;
    - TE's median duration there is 0.62 of the sibling's.
  - So K1's "alone on 1,050 calls / 11,892 s beyond the slowest other hook" counts calls where the sibling simply
    left no record. K1's own caveat says quiet hooks may get no record.
  - durationMs is not this hook's own run time. Caveman's SubagentStart has a median of 81 s against a 30 s
    timeout (K1:78-79).
  - My TE run count (893) and K1's (1,304) and gate 2's (577 total, 520 PostToolUse) disagree. None reproduces
    another.
  - "Caveman's hooks add nothing measurable": FAIL. K1 itself measured 125 s and 130 s beyond other hooks. It
    reasoned them away; it did not find them absent.
  - "No setting removes it": PASS (controller.py: `loopguard == "off"` returns {} only after python has started).
- **D: PASS** for Concise at 1,385 B with a reminder each turn. That is from a minified binary, so it is
  inference grade.
  - "Three examples fit, five do not": UNDECIDABLE. The size law is a single-run pilot with nothing measured
    between 6.4 KB and 49 KB.
- **E: PARTLY FAIL.**
  - "Transcripts already log every hook run" is false: token-optimizer gets 204 records on roughly 893 tool calls
    (above). The report would read a selective sample.
  - The rest passes (K1 found api-request-shape).
- **F: PASS on code, with a hole.**
  - `loopguard.gate_min_turns` is a pinnable key (config.py:133). controller.py:363 keeps
    max(gate_min_turns, min_turns), and the plugin sets gate_over_envelope=False. So a huge value never wakes
    the judge, while the backstop (rules.py:137-144) stays.
  - K2 says the opposite ("there is no setting for it today"), and the draft does not reconcile the two.
  - "37 of 50" and "7,944 B / 0.04%" are agent figures and were not re-run.
- **G: PASS.**

### Sec. 1(a)-(f) attacks, summarised

- (a) Tool prune removal IS a receipt (K1 G-A1, gate 3, SHORTLIST:13-14). Autotrade and home hold larger,
  unverified ones. TE also wrote into the archived C:/Autotrade.
- (b) The comparison is between different prompts (see item 2).
- (c) Gate 2 seconds are sums of overlapping, selectively recorded durationMs under load. Draft D:55-57 still
  quotes K1's 11,892 s as if it were wait time.
- (d) n=3, all under 50% CJK, one model. The factor ranges 3.7-4.5 by fit.
- (e) Yes, but only at a future fold of each recorded checkout, not in shadow mode, and never for the 5 worktree
  copies.
- (f) Breaches of the rule and capability losses in section 8:
  - Q2 removes the judge, a capability. Its second reason is false. Every detached TE job goes through
    `ctx.spawn` -> winspawn (context.py:88-89):
    - fold at every SessionEnd (fold.py:552);
    - toolprune apply-pending (fold.py:394);
    - history import (history.py:480);
    - repomap refresh (repomap.py:187);
    - judge (judge.py:104).
    So the judge is not "one of the two jobs that can leave environment files". Turning it off leaves the
    env-dump path open on every session end. The same error is in D:104-105 ("the loop judge or the history
    import").
  - Q4 overturns a setting Max chose (0.03) without saying so. It is motivated by token cost alone. The cut is
    global, so it may collapse descriptions of GithubMaster pieces' own skills and of caveman:caveman, the one
    much-used caveman entry. That could be "getting in the way of a GithubMaster piece", and it removes
    auto-invocation for those skills.
  - Q6's "matcher in hooks.json" option removes the loop guard on unmatched calls and edits a third-party
    plugin; the next update overwrites it.
  - Q1 removes no capability.

## 2. Numbers not found or not reproduced

- D:22 "0 are receipted": contradicted by K1:18 and gate 3.
- D:29 "0.83%": this is deferred_tools_delta, not the tool list (X5:79; K1:10 gives 77.7 KB of tools per
  request).
- D:36 "4.3 times": reproduces only from the fable-5-2 fit. The all-model fit gives 3.7.
- D:47 "1,263": the non-CJK n is 1,260 (GATE1.txt:2). Minor.
- D:48 "4,199 hook records", "577 runs", "4,772 s": from MISSION_STATE:175-178 (lead), not reproduced. My scan of
  the same 24 GithubMaster files found 6,723 raw hook records, and 9,554 de-duplicated with subagents.
- D:56 "8.7 s", "11,892 s", "1,304 tool calls": K1, not reproduced. I get 893 runs, median 7.79 s, and on calls
  with a recorded sibling TE is slowest in 8 of 204.
- D:81 "four GithubMaster worktrees": five.
- D:114 "4 were ever invoked of 23 listed entries": not reproducible.
  - ultracave was invoked, but it is hidden, so it is not a listed entry.
  - X5:27 says 3. K2 says 19 of 21 listed entries were never invoked, which leaves 2.
  - K2 counts 21 entries listed, not 23.
- D:124-125 E2 "7 slash commands, 670 bytes": K2:19 measured 865 B in the listing actually sent. The erratum is
  itself wrong.
- D:142 "44 agent runs (12 haiku; 19 sonnet ...; 13 opus)": no evidence file lists them. UNDECIDABLE.
- D:158 "$2.70": D3's estimate, labelled as such.
- D:26 "3 to 6%": the character figure is 6.6%.

## 3. Unstated assumptions

- Only a behaviour change counts as a "receipt"; bytes removed from the request do not (X6's own definition says
  "a documented ... save", which bytes satisfy).
- Bytes of context (S09, "each item counted once") stand in for cost. This ignores re-sending on each request
  and the price difference between cache reads and writes (97.4% of tokens are cache reads, H07).
- The caveman eval (claude -p, its system prompt replaced, settings isolated, 10 dev prompts, tiktoken) carries
  over to interactive sessions with the Concise style on.
- durationMs is the hook's own wall time, hook records are complete, and the sum or excess over siblings is wait
  time.
- The 4 cross agents were independent, although they were fed the same FACTS.md and the same SHORTLIST framing.
- Text tagged [agent] is right where it was not re-run, including where two agents contradict each other
  (K2 vs D2 on the judge setting; H12 vs K2 on TE's listing bytes).
- The desktop app's tools stand in for "a GithubMaster piece". The draft never shows that TE gets in the way of
  a GithubMaster piece, which is what the rule actually tests.
- TE's fold will run again in each affected checkout, so the toolprune_protect give-back will happen.
- Output-token rates (GATE1) apply to megacave text and add up linearly per character class.
- The rule applies only to switching off a whole plugin, so degrading parts or settings for token cost is
  allowed.
- K2's inferences from the minified Claude Code binary are correct.

## 4. STRONGEST SURVIVING ATTACK

The draft's headline, "neither tool has a receipt", sits on X6, a classification that K1 explicitly
overturned. The draft's own gate 3 and SHORTLIST record the reversal: TE's deny really removes 3,328 B of names
in GithubMaster. Larger deny lists (13,976 B in C:/Autotrade, which TE wrote into an archived repo, and
10,025 B at home) were never checked.

The surviving "only a code change can fix it" child (C) rests on hook timings that do not hold up:
- Token-optimizer's PostToolUse matcher covers almost every tool, yet it is recorded on only 204 of about 893
  TE-hooked calls.
- Where both are recorded, TE is the slower one 8 times in 204.
- durationMs exceeds hook timeouts, so it is not the hook's own run time.
- Three scripts give three different TE run counts.

Section 8's Q2 justifies switching off the judge partly by the env-dump risk. But every TE detached job,
including the fold at every session end, goes through the same winspawn path. Stopping the judge leaves the leak
open while removing a capability.
