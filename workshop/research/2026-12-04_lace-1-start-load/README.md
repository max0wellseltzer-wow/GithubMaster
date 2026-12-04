# Lace 1: start load, candidate cuts, and what was kept

Date: 2026-12-04. Branch: claude/optimistic-davinci-i016fd. Nothing was committed or pushed when this page was written (05:55 UTC). A later commit, f317a6c4, added this page and was pushed.

## Plain-English result

We looked at 6 candidate cuts (C1 to C6) to the text that Claude Code loads at the start of a session. Each cut was checked by
independent verifiers. Every candidate was refuted or left unproven, so the survivor list is empty and **no files
were changed**. No files changed, so no edit-driven change is expected. The re-measured numbers differ slightly (section 4). The biggest start loads come
from the Anthropic harness (built-in tool schemas and the base prompt), and we did not cut them (whether repo settings can remove them is untested).

## 1. Ranked table

Start tokens are input + cache_write + cache_read of the first request. Measured with claude-haiku-5-5 (startload
runs), except where marked estimate or guess. Hook bytes come from the runner. Token estimates from bytes use
2.62 bytes/token (calibration runs 18/19). The brief's values were used as given. Where a row cites a run, that run
is in the startload results file the brief names; this pass did not re-read every one of them.

| Rank | Piece | Tokens or bytes | How often loaded | Ours or not ours | Source | Verdict |
|---|---|---|---|---|---|---|
| 1 | Built-in tool schemas, 35 tools (all but Skill) | 20,745 tok | every session with default tools | Not ours (harness) | run 05 minus run 04 | Not ours |
| 2 | Floor: irreducible system prompt + base | 3,520 tok | every session | Not ours | run 03 | Not ours |
| 3 | Task + Workflow tools in GithubMaster (Task includes its 11-agent list); subset of row 1 | +11,395 tok | GithubMaster sessions | Not ours (harness schemas) | run 07 minus run 31 | Not ours; not a removal target here |
| 4 | Assay tools + skills residual (default set, derived) | 22,612 tok | every assay session | Not ours (harness) | run 15 minus floor minus CLAUDE.md minus hooks minus MCP residual | Not ours |
| 5 | Skill tool + listing, 47 skills | 1,906 tok | sessions with Skill tool (assay; not GithubMaster or brain) (disputed: GithubMaster settings deny Skill, but transcripts show Skill calls from /home/user sessions and none from assay) | Tool: not ours. Listing size: ours | run 01 minus run 05 | Not ours for the tool |
| 6 | User settings and plugins (29 more skills, 47 vs 18; plus commands, agents) | 5,294 tok in empty dir; 0 in GithubMaster | sessions where user settings enable plugins (both caveman plugins are disabled in /root/.claude/settings.json now, so the source of the 29 is not pinned down) | Ours | run 01 minus run 06; run 11 = run 07 | C4 refuted (3 of 3) |
| 7 | Brain start hooks (all SessionStart and UserPromptSubmit) | +3,705 tok measured; hook bytes 6,715 (or 8,967 if fractal.py is live) | every brain session | Ours | run 13 minus run 14; hookbytes | C2 refuted (3 of 3); C3 refuted (2 of 3, 1 did not refute) |
| 8 | GithubMaster start hooks | +1,812 tok | every GithubMaster session | Ours | run 09 minus run 23 | Not picked (graph_map known-good) |
| 9 | Assay start hooks (session_guard --start, 2,531 B) | +1,042 tok | every assay session | Ours | run 15 minus run 16 | Keep |
| 10 | GithubMaster graphify MCP (13 tool schemas) | +877 tok | GithubMaster sessions | Ours | run 07 minus run 09 | C5 split (1 refuted, 1 not refuted); see section 2 |
| 11 | Brain CLAUDE.md (869 B) | +501 tok | brain sessions | Ours (required file) | run 26 minus run 25 | Keep |
| 12 | Assay CLAUDE.md (828 B) | +449 tok | assay sessions | Ours (required file) | run 27 minus run 25 | Keep |
| 13 | Assay MCP residual (server failed; Windows path) | +235 tok | assay sessions | Ours (unexplained) | run 15 minus run 17 | Not picked; fix or drop .mcp.json separately |
| 14 | SubagentStart hook, brain subagent_start.py | 4,275 B per subagent (about 1,630 tok, estimate) | every subagent start | Ours | runhooks / hookbytes | C1 refuted (2 of 3, 1 cost-only non-refutation) |
| 15 | SubagentStart hook, GithubMaster subagent_start.py | 3,313 B per subagent (about 1,264 tok, estimate) | every subagent start | Ours | runhooks | C1 (same entry; see section 2) |
| 16 | GithubMaster project skills (measured in a copy) | +2,270 tok | project skill names are listed in real GithubMaster sessions (32 of 37 transcripts at a later check); bodies load on invocation | Ours | run 28 minus run 25 | Listed in real sessions |
| 17 | Sure-quality preset (GithubMaster and brain preset.txt) | cost measured per run, not start tokens; candidate's single-run figures $0.32 vs $0.28; exams.txt sonnet means $0.53 (n=9) vs $0.62 (n=112) | every session in both repos | Ours | loadout/presets/use/sure-quality.json; preset.txt | C6 refuted (3 of 3) |
| 18 | Brain cave_hook SessionStart (micro rules) | 479 B JSON envelope, 396 B injected text (about 151-183 tok at 2.62 B/token, estimate; the hook docstring guesses 90) | every brain start except resume | Ours | runhooks; cave.json | C3 refuted (2 of 3, 1 did not refute) |
| 19 | Compaction hooks | brain 678+646+153 B; GithubMaster 787+646 B per compaction | per compaction | Ours | runner | Keep |
| 20 | Fractal-memory hooks (not wired in active settings) | 0 now; 622 tok plus 80 per matching prompt if wired | none | Ours | fractal-memory README; archived settings | Not active |

Per-session totals (from the brief, measured with haiku): GithubMaster 20,719 (run 07); brain 13,866 (run 13);
assay 27,858 (run 15); empty dir 26,152 (run 25).

Repeat cost: start text is re-read on each cached turn. Using the measured brain start of 13,866 tokens times 30
turns gives up to about 416k reads if every turn re-reads the full start (estimate). The brief's 2,397 x 30 = 72k
example has no source in this folder and does not match the measured start.

## 2. What was cut, and why (verifier votes)

**Nothing was cut.** The survivor list is empty. Every candidate below went to verifiers, and the verifiers' reasons
are the brief's REJECTED list. The votes below count those verifier results.

| Candidate | Votes | Why it was not cut |
|---|---|---|
| C1: SubagentStart hook (subagent_start.py) | 2 refuted, 1 could not refute on cost alone | Only hook that gives generic subagents the house rules and card index; workflow prompts (RULES string) and agent bodies carry their own rules. The live probe in benchGHM depends on it. A saved-bytes figure (about 1.2k to 1.6k tokens, estimate) was weighed against a correlational cost-per-right signal that favors keeping it (piece-costs README: 0.42 with vs 0.54 without). Removing the entry is reverted by the subagents.base install. The measured brain envelope was 4,265 to 4,307 B, not 4,275 B. |
| C2: Brain SessionStart session_guard --start | 3 refuted | The 5,908 B output is three parts: house rules (about 570 to 780 B), README (about 2.2 KB), and the newest handoff (about 3.1 KB). Removing the entry drops the handoff and README delivery. The handoff is 9 days old by filename. state_packet offers handoffs under 7 days, but tests file mtime, not the filename date (disputed: it may also offer this handoff on a fresh checkout), so this hook may not be the only path. The candidate did not count this. |
| C3: Brain SessionStart cave_hook --start (micro) | 2 refuted, 1 did not refute | Measured 479 B envelope (396 B text). The UserPromptSubmit entry emits nothing (modes = micro). Commit e463d513 records Max's explicit choice ("I choose A"), so removal reverses a decision. The benefit is unmeasured. The 183-token figure is an estimate. |
| C4: Two GithubMaster plugins on (tokeneconomizer, token-optimizer) | 3 refuted | The two plugins are not installed in this container, so they load nothing here (speed-waves.md row 29; installed_plugins.json lists only caveman). The 0/10 quality result is one run's checks in a time window that also fails arms with no plugin. The late check (phase 2) was RIGHT 9 of 9. Setting the switch to false is the safe form, because deleting the key lets the installer re-add it. |
| C5: GithubMaster graphify MCP server | 1 refuted, 1 could not refute | The live entry is in /root/.claude.json (not /home/user/.claude.json as the candidate said). Zero graphify MCP tool calls in 28 transcripts (at the time of the run; later same-day transcripts hold 31 calls in 11 files, so recheck). Breakage check passes (graphify.nomcp selftest OK). Cost is split: sonnet -22% on the median (b3-nomcp, n=5; mean -7%, 4 of 5 pairs cheaper, so not established) but FINDINGS.md lesson 3 shows +3% neutral (a different haiku recall test); haiku shows no cost saving. The safe path is the graphify.nomcp kit. |
| C6: Sure-quality preset in GithubMaster and brain | 3 refuted | Cost gap does not reproduce as one figure from exams.txt (sonnet, per right): headroom -2% ($0.825 vs $0.842, n=2 vs 8), wide-exam +21% ($0.565 vs $0.467, n=3 vs 31). The earlier 0% and +27% figures were not found. The candidate's own numbers ($0.32 vs $0.28; "15 runs all RIGHT") did not reproduce: exams.txt has 13 sure-quality rows, 3 of them 0/1 right. Max's 2026-11-29 ruling made it the default for quality. Reverting needs Max's sign-off. |

## 3. What was kept, and why

Everything in the table is kept. The reasons are the verifier reasons above, plus:

- Brain CLAUDE.md, assay CLAUDE.md: required files.
- Assay session_guard --start (2,531 B): rated Keep in the brief.
- Compaction hooks: Keep in the brief.
- Harness rows (1 to 5): not ours; repo settings already deny some harness tools by name, but the token effect is untested.

## 4. Before and after numbers

No files changed, so the repo state is the same. Both after numbers were measured in this pass with
`claude -p "say ok" --model haiku --output-format json`, run one at a time. The brief's start-load sweep (ranked table)
used startload/runner.py: prompt "Reply with the single word OK.", stream-json, --max-turns 1, first assistant message.

| Folder | Brief value (before) | This pass, cache state now (after) | Input-side total | Cost | Source |
|---|---|---|---|---|---|
| GithubMaster/workshop/bench | 20,719 (run 07, GithubMaster total) | 2 input + 21,011 cache_write + 0 cache_read = 21,013 | 21,013 | $0.0042044 | /tmp/claude-0/s/667418254141/scratchpad/after_bench_haiku.json |
| brain | 13,866 (run 13) | 2 input + 6,121 cache_write + 7,714 cache_read = 13,837 | 13,837 | $0.0013035 | /tmp/claude-0/s/667418254141/scratchpad/after_brain_haiku.json |

Differences from the brief are +294 (bench, different folder and cache state) and -29 (brain). These are within
the spread that cache warmth causes, so this pass cannot say whether either number moved.

The brief's bench figure (28,538 cache_write, $0.23) was not reproduced: this pass saw 21,011 and $0.0042 on haiku.
The brief did not name the model for that figure, so it may have been a different run or model. The C4 reviewer also
saw 4.4k to 5k cache writes from the GithubMaster root on haiku.

Savings: 0 tokens, $0 (no change made).

## 5. What is not ours (Anthropic harness) and cannot be cut here

- Built-in tool schemas, 35 tools: 20,745 tok (brief, run 05 minus run 04). The largest single start cost. We do
  not own it.
- Irreducible system prompt and base: 3,520 tok (run 03).
- Task and Workflow tool schemas: +11,395 tok in GithubMaster (run 07 minus run 31). Harness-provided.
- Skill tool plus listing: 1,906 tok for the tool (run 01 minus run 05). Only the listing size is ours.

Whether harness tools can be disabled from our settings was not tested in this pass. Treat that as an open question,
not as a cut.

## 6. Open questions

1. Brain fractal.py SessionStart: one report gives 2,252 B, another gives 0 (hookbytes worktree). The 8,967 B total
   fits the +3,705 tok delta better. Still unresolved; treat as likely live.
2. The 2.62 bytes/token calibration has no source file found by the C1 reviewer. Token figures from bytes stay
   estimates.
3. Graphify MCP: sonnet -22% median, -7% mean (b3-nomcp) vs lesson 3 +3% (different test). Needs a paired run with at least 6 runs per arm.
4. Sure-quality: piece-level start-load cost is unmeasured; the removal's saving is a guess until it is.
5. Plugins in GithubMaster: not installed in this container, so their start cost here is 0. On Max's PC this is
   unmeasured.
6. Subagent start hook: no paired A/B with and without the entry; quality effect unmeasured.
7. Cave micro: whether it keeps facts or saves output tokens is unmeasured.
8. Hook Stop costs (check_gate, idle_handoff) are not in these numbers.
9. The brief lists the graphify server under /home/user/.claude.json; the live entry is /root/.claude.json.
10. Repo state differs from the brief. GithubMaster now shows staged .claude/workflows/neural-lace.js and fixture,
    and modified loadout/kits/limit files and loadout/settings_merge.py. These were not touched by this pass. The
    brief's two staged files under 2026-12-04_lace-0-self-autopsy/ are not in the current status. The orchestrator
    should check before committing.
11. Haiku "say ok" in one run hung past its output in an earlier review (C4 reviewer, exit 124). This pass used
    `timeout 240` and both runs exited 0.

## Method notes

- One claude -p at a time; model claude-haiku-5-5 (`--model haiku`). Section 4 after runs: prompt "say ok", json output. The ranked table came from startload/runner.py (see section 4).
- No file edits, no commits, no pushes by this pass (the page was committed later as f317a6c4).
- Verifier results are the brief's REJECTED list; this pass did not re-run the verifiers' own tests.
