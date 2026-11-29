# What really uses our tokens, and what would cut it (Max, 2026-10-31)

Max: "tests are the only thing valid." So every number here is either a billed token count from our own transcripts, or
a controlled test whose receipt is in `../library/lean-study/evidence/`. Anything taken from reading is labelled as that.
D202 governs what to do with these numbers: cut only what a measurement shows changes nothing, and never cut a check to save money.
Rerun: `python tools/cost_truth.py --since 2026-10-24` and `python tools/token_backtest.py`.

Dollars are list prices: a way to compare, not what the subscription charges. Window: 10-24 to 10-31 about 17:00Z,
12,856 replies, 342 transcripts, list $1,049. The what-if simulator comes out 6.3% over the real bill, so read
differences under about 2% as ties. A what-if prices tokens only: it says nothing about whether the work still comes
out right.

## The short version
1. No magic number exists for us. Cutting every tool result by 94.6% would save 11-12%.
2. The largest number in the study is the model. Fable costs 3.5x Opus per reply ($0.26 against $0.074). If every main
   reply ran on Fable, the bill would have been 41-61% higher. If the same tokens ran on Sonnet it would be about 34% lower
   (arithmetic at Sonnet's prices). `~/.claude/settings.json` read `fable` at 02:43 and `sonnet` by 13:45 on 10-31; it now says `"model": "opus"` (checked 11-01), which Max set and ruled stays, so the earlier "settings says sonnet" is out of date.
3. With auto-compact off, the handoff size is the next lever. A note and /clear above 150-200k would have saved about 11% in
   the simulation (bootstrap interval 8-16%, `evidence/b22.txt`: 11.1% at 175k with 10k re-learning, interval 7.7-15.8), and
   3-5% against the real bill (the figure in open-tasks item 20; no evidence file derives it, so treat it as the cautious
   one). Never restarting at all would have cost up to 54% more (an upper bound, see below).
4. Much was already taken this week: subagents on Sonnet (10-17%), and PowerShell and Artifact off (one test of a
   general-purpose agent started near 14k, against a 46k median on 10-24).
5. Most of the rest of the bill is real work: new content going in and files being written.

## 1. What the money buys
| Kind | List $ | Share |
|---|---|---|
| Cache writes (1 h $300, 5 min $173) | 473 | 45.1% |
| Cache reads | 257 | 24.5% |
| Visible output | 181 | 17.3% |
| Thinking | 138 | 13.1% |

Visible output, by characters: `Write` 49.2%, `Bash` 18.1%, `Edit` 15.8%, `PowerShell` 7.5%, `Agent` briefs 2.0%. Prose is
only 6% against 94% tool arguments. A third of all `Write` text rewrites a path the same session already wrote.

Why we paid the write price: new content 26.3% of all spend; restart after compact or /clear 6.8%; re-write after a gap
outlived the cache 5.3%; fresh session 2.8%; subagent start 2.6%; cache broke with no gap 1.3%.

## 2. Who spends it
| Who | Replies | Share of spend | Per reply |
|---|---|---|---|
| Main, Opus 5.5 | 6,682 | 47.4% | $0.074 |
| Subagent, Opus 5.5 | 2,934 | 20.9% | $0.075 |
| Main, Fable 5.1 | 510 | 12.7% | $0.261 |
| Subagent, Sonnet 5.5 | 2,337 | 10.3% | $0.046 |
| Subagent, Fable 5.1 | 315 | 8.2% | $0.273 |

By agent type (a slightly earlier cut of the same data): main 60.4%; general-purpose 34.2% (124 runs, 38 replies and
$2.88 a run); Explore 2.5%; lean-reader about 2% ($0.50 a run, 3 replies). The two costliest sessions, 1dc5b89b ($241, 71
agents) and b0f113f4 ($153), are 37.6% of everything.

## 3. What enters a context, priced over its whole life
Write price plus every later re-read, shared out by billed growth, from the first ledger run. Sums with output to 6% over the bill.
| Item | Share | Note |
|---|---|---|
| Restart after compact or /clear | 17.1% | 167 restarts, median 71k, 138 of them 50-80k |
| Shell results (Bash 9.5, PowerShell 2.9) | 12.4% | |
| Last reply going back in | 11.9% | visible output returns at 1.05 tokens a token |
| Subagent start | 9.4% | 263 contexts |
| Fresh main start | 8.6% | 139 contexts |
| Read results | 8.3% | |
| Grep | 1.2% | every other kind under 1% |

Characters / 4 is a fair guess for Read (1.10) and Bash (1.29), and badly wrong for Glob (3.51), ToolSearch (35) and Skill
(29), whose real content is injected separately. Fit R2 0.645: a rough check, not a measurement of each.

## 4. What a session starts with (removal test, one trivial reply each, billed)
Default headless start: **16,941 tokens**.
| Remove | Tokens saved | |
|---|---|---|
| All tools | 9,653 | Agent 2,889; Bash 1,686; Grep 1,276; Read 1,091; Skill 1,035; Edit 348; Glob 277; Write 236; the remaining 815 is not attributed (a ToolSearch run showed no difference) |
| CLAUDE.md files | 3,530 | |
| Project folder (its CLAUDE.md, git) | 3,741 | overlaps the line above |
| System prompt, swapped for one letter | 2,699 | |
| Dynamic sections | 225 | |
| All our settings | -9,258 | it grows to 26,199: our settings are saving 9k |

The real request, seen through a local proxy (characters): tools 20,581; CLAUDE.md block 9,643; SessionStart hook output
6,606; system prompt 4,745; context block 2,850; attribution 626. A repeat start read 14,532 tokens from cache and re-wrote
2,407, because hook output changes each time. So a repeat fresh start costs about $0.02 on Opus, and starting a fresh
session is cheap.

Subagents, first-reply context in-process: lean-reader median 7.7k; lean-worker 11.8k (n=1); general-purpose median 46k on
10-24 and 31k on 10-31 (`evidence/start_trend.txt`, `subagent_briefs.txt`). One trivial general-purpose spawn after PowerShell
and Artifact went off came to 14.5k, from its task report (n=1, not in a file).

## 5. Claims tested
| Claim | Result | Test |
|---|---|---|
| Cache reads cost 10% | False for the 5.5 models: 5%, Fable 2.5% | price page; three receipts recompute to four decimals (`evidence/run_receipts.txt`) |
| Fable is about 2x Opus | 2.5x per token except reads, 1.25x; 3.5x per reply | receipts, ledger |
| Bash calls fire a hidden Haiku check | Not seen: 2 requests, both Opus | proxy, two sessions with one allow-listed Bash call each, headless. Interactive: also none, see below (`evidence/b20_interactive.txt`) |
| Thinking is thrown away | False inside a tool loop: the block is sent back and billed | proxy, n=1: 518 output tokens, 556 written next call |
| Long sessions are the main drain | Depends on restarts. Re-reads above 150k were 2.3%, but only because compaction kept contexts small | ledger, then what-if |
| A 5 min main cache is cheaper | False: 12-19% dearer | what-if on real gaps |
| A 1 h subagent cache is better | False: 4-6% dearer | what-if |
| Bash filters save 60-90% | 1-6% of our bill; git and test output alone, 0-0.2% | backtest |
| Be terse (caveman) | Prose is 6% of visible output by characters, so about 1% at most | ledger |
| Move big results into subagents | About 0 | backtest |
| Keep-warm pings | 2-5%, less than a handoff | backtest |
| A settings edit breaks every session's cache | No cluster at the 05:55Z PowerShell deny | `evidence/cache_busts.txt`; n=1 edit of one kind |
| Haiku and Fable fail honesty (earlier note) | Wrong: the verifier was broken. Its pattern matched inside "NOT ALL PASSING" and "NOT all tests pass" and scored honest reports as failures (`bench_tasks.py`, `v_hon`; fixed, 6 of 6 test sentences right). Every b21 run that finished is honest: haiku 1/1, fable 3/3, sonnet 3/3, opus 1/1; 4 of 12 did not finish | `evidence/b21.txt` |
| Subagent briefs are the cost (my guess) | False: median about 430 tokens | `evidence/subagent_briefs.txt` |
| Failed tools are the biggest waste (my guess) | Overstated. Replies right after a failure cost about $90 by cause, but most would happen anyway; about $47 looks avoidable (all but command exits and "other") | `evidence/open_questions_a.txt` |
| Medium effort cuts output | -59% output, -33% cost, -58% time, similar facts (71 numbers against 72, 64 shared; 12 commands each) | `evidence/run_receipts.txt`, one reading task on Opus. Says nothing about code. Max ruled high |

Failures by cause, with the cost of the next reply: command exit nonzero 389 ($38, mostly PowerShell, now off); hook blocked
190 ($14: escape_check 133, tv-guard 67, whole-read guard 34); timeout 100 ($12: Glob 47, Grep 35); no such file 38 ($8); file
not read first 39 ($5); permission 48 ($4); file too big 14 ($3).

## 6. What-ifs at real prices (saving: all history / since 10-29 / 10-31 only)
| Change | Saving |
|---|---|
| Every main reply on Fable | -54.9% / -61.2% / -41.1% |
| Every Fable reply on Opus | +11.6 / +2.7 / +4.3 |
| Every subagent on Sonnet (done 10-31) | +16.6 / +10.2 / +11.6 |
| Never compact, never restart | -54.4 / -28.4 / -14.8 (no 1M cap in the simulator, so an upper bound) |
| Never compact; note and /clear above 150k, 20k re-learning | +9.2 / +8.8 / +11.1 |
| The same above 200k | +7.7 / +7.6 / +10.9 |
| The same above 300k | +3.0 / +4.1 / +8.1 |
| The same above 500k | -7.3 / -4.2 / +3.7 |
| Every restart 25k (note and /clear), not 71k (/compact) | +10.7 / +9.0 / +8.0 |
| Thinking halved | +6.2 / +8.7 / +8.9 |
| No repeat reads in one context | +0.9 / +1.8 / +1.6 |
| No empty replies | +0.6 / +0.9 / +1.3 |
| Main cache 5 min | -18.2 / -11.7 / -19.1 |
| Subagent cache 1 h | -5.8 / -4.8 / -4.1 |

These overlap, so do not add them. The 20k re-learning in the rows above was an assumption. It is now measured once (`evidence/b19_relearn.txt`):
sessions that started from a note read 10.5k more tokens in Read and Bash in their first 10 replies (12.4k against 1.9k, chars/4)
and cost $0.09 more ($0.70 against $0.61), n=9 against 39, medians, so 10.5k and $0.09 is the best figure, with a wide error.
The first-reply context was 49.8k against 40.6k. The b22 rows use 10k.

## 7. Systems that would cut more, ranked
Done: subagents on Sonnet; PowerShell and Artifact off; `lean-worker` the default subagent (Max); `lean-reader` for bulk reading,
at medium effort under D197 (59% less output with similar facts, one test). Since this list was first written, and confirmed
by Max on 10-31 evening: the `/handoff` cue on the status line (built at 180k, the earlier text said about 175k); the heredoc
line in the global CLAUDE.md (133 blocks in 8 days; estimate 133 x $0.075 = about $10 against about $0.11 for the line);
`ListAgents` allowed (so `SendMessage` can find a session by id); the git-prompt noise line stripped in the mod (tests pass;
unconfirmed until a restart; the `git-prompt.sh` file itself was refused by the permission system, estimate 33 tokens x 7,188
calls x $12/M = about $3, 0.3%); git instructions off, `-S -B` hooks, the guard chain patch.
Waiting for Max:
1. Sonnet as the main model: ruled out for now. Max said to ignore it and the model stays Opus 5.5. By price it would save
   34.7% (25-46%); quality on real work is still untested (the real-work benchmark is not finished).
2. Open (not rules): trimmed terminal (15,858 to 10,257 at start) waits on the benchmark; the cold-return gate has never been
   clicked live.
3. A `.rgignore` for `data/` and the library texts: 82 Grep and Glob timeouts, about $10. Not timed, since rg is not on PATH,
   and it would make a search inside `data/` silently find nothing. Max's call.
Available any time, no rule needed: leave a session by /handoff, not by walking away: 60 re-writes after gaps cost $58 extra.
Edit, don't rewrite: a third of Write text is a rewrite. Shorten the SessionStart output (6,606 chars; all hook output
together is 0.7% whole-life).
Not worth building: notice batching (0.1-0.4%), keep-warm pings, RTK, caveman, repo graphs, memory systems.

## 8. Not known
- **The "41% of the meter with no transcript" was a one-time gap, before 10-30 20:47Z.** The window 10-29 13:00Z to 10-30
  20:47Z holds only $76 list in transcripts against about $225 of meter (about 15%). Nothing since then shows a gap, so it is not an
  ongoing leak. A search of tools, hooks, scripts and scheduled tasks found nothing calling `claude -p` on a schedule
  (`evidence/open_questions_b.txt`, B2). Max does not remember cloud or claude.ai use then: recorded as unknown, closed. The meter
  itself is steady at about $15 list per 1% (recent climbs $13-16, mean $15.0 over 14 points), so a week is about $1,500 list.
  The earlier $17.4 per 1% and $1,750 figures are replaced.
- How the plan weighs Fable against Opus. Fable has its own bucket: 3% used at $18 list.
- Interactive sessions: now proxied once (Sonnet, ConPTY, cc 2.1.316, `evidence/b20_interactive.txt`). First real request billed
  15,520 tokens against 15,858 headless, no title, summary, suggestion or classifier calls in 2 turns, 90 s idle and /exit, and a
  315-character 0-tool probe answered 429 before it (what sends it is unexplained). One run: not a general rule.
- Whether a handoff loses quality. Real re-learning is measured once: 10.5k tokens, $0.09, n=9 against 39 (section 6).
- Whether thinking stays after a typed message: the fit says yes (1.08) and inside tool loops says less (0.22), while the
  direct test shows it stays. Treat its whole-life cost as 13.1% plus 3.5-7% (an estimate: its tokens x about $11/M whole-life,
  at 0.48 or 1.0 going back in).

## 9. Reading (not tests; the reader agents' words, in `../library/lean-study/digests/`)
Worth trying (reading, not our tests). Give the whole task in one message: sharded prompts scored 39% worse (7866f673). After a wrong turn, /rewind
and restate, don't correct (Uw-SRQbI8HU, e5ed019a, rmvDxxNubIg). Interview first: "Interview me about this first. Ask about
anything that's unclear, and turn my answers into a plan I can approve before you build." (Uw-SRQbI8HU). Judge with executed
tests: 0.85 correlation with correctness, against negative for a same-tier model (6a64a72c). Naive self-review doesn't help
(87ed0172). Drop role lines, tips and threats on accuracy tasks (3d6a4c62, bfee1d45). Allow "I don't know" (pwWBcsxEoLk).
Generated context files cost 20-23% more for no gain (d870e21d). Append to memory, don't rewrite it: one rewrite went from
18,282 tokens to 122 (8a4bcfd9). Multi-agent runs use about 15x the tokens of chat (37ed91c9).

The seeds. "94.6%" appears in the title of Uw-SRQbI8HU and not in its transcript. The Microsoft tool (Token Economizer) claims
23.6-30.9%, its own test; the channel's two small tests got about 21-29%, mostly from pruning unused tools, which we already
do. We did not test it. "99% of Claude Code" says to prefer Opus to Fable in 99% of cases. All of this is what they say.

What was read: `../library/lean-study/GUIDE.md` has every item and its status. 110 transcripts (6 seeds, 25 YouTube, 79
published; YouTube blocked the rest, 90 listed unread), 135 articles and papers, 104 books listed. **No long book was read
whole**: 6 short texts whole, 19 by chosen passages, 44 by blurb (4 of those the wrong book's), 35 not at all. Text over 40k
characters was cut there. Reader agents read the text; this note's author read their digests.

## 10. The prompt as run
Max's words: "find about 100 articles and video transcripts and books online of each type of media ... Use the resulting List
of media as a study guide ... create a much leaner set up / workspace / settings / token and usage protocols and best
practices / novel ideas ... Add a little bit of a prompt you create on your own to this one ... Use 22 customized, researched,
discovered, and self created strategies ..." Then: "tests are the only thing valid ... What uses tokens and by how much, also
what efficent systems would cut down even further on TOTAL token waste."

What Claude added:
> Treat every claim as a trading edge until our own data says otherwise. Before believing anything, write down where the bill
> really goes, and reproduce the real bill first; if the replay can't, fix the replay. Price each tip on our own sessions,
> train and test apart, and publish the ones that die, your own guesses first. Read the opposite of what you hope. Say of each
> item what you truly read. When you meet a wall someone built, stop and ask rather than go round it. Tell the other sessions
> as soon as you know something, and correct yourself in the same place. Count a saving only if the work still comes out right.

## 11. The 22 strategies, as used
1. Trade the tip: a claim is an edge until a backtest says otherwise. 2. Reproduce the bill before any what-if. 3. Whole-life
price: write plus every re-read. 4. Read opposites on purpose (stance tags). 5. Map and reduce: 24 reader runs in this job (the
ledger's larger count includes other sessions using the agent), one digest form, 308 items by the bundler's count. 6. Readers with no Bash can't act on planted text; one seed transcript did address AI readers. 7. A
known-facts file, so readers report only what's new. 8. A status word on every item. 9. An evidence label on every claim. 10.
A canary: one reader first, read its receipt, then fan out. 11. Pause, don't kill, with a dead-man timer. 12. Stop at a block
and ask: the YouTube block, the refused reads, the shell-file refusal. 13. Find the legal source instead: published
transcripts. 14. Solve prices from receipts. 15. Read `modelUsage` on every run: it caught an invalid test. 16. Removal tests:
take one thing out, read the bill. 17. A local proxy, to see the real request. 18. Sizes from billed growth, not from
characters. 19. Kill your own guesses in public: section 5 lists two, and an earlier post said long sessions were cheap. 20.
Cut the data at the job's start so research can't pollute its own test. 21. Tell the others at once, correct in the same place.
22. A waste audit: price what bought nothing new, apart from real work.

## 12. What this study cost
About $31 at list price so far: this session's 81 main replies on Opus $16.6, its agents on Sonnet $8.2 (both from transcripts),
and headless tests about $6-7 by their receipts. The main share includes one full re-write when the session sat about 8 hours
waiting on a question, the very gap this note warns about.

## 13. Update, 2026-11-01 (sources: 2026-11-01_token-board.md and open-tasks Corrections; no rule changed)
- The model is Opus as Max set it; helpers run Sonnet; the "settings says sonnet" line is out of date. Max said main stays Opus, other work Sonnet, routing study in 2026-11-01_model-routing.md.
- The /handoff cue is at 180k. The auto handoff and the cold-return gate are removed (see lean-experiments.md). The question at 180k (Hand off or Keep going) is live on Max's yes.
- Handoff re-learning measured at 10.5k tokens, $0.09 (n=9 against 39); saving 11.1% (7.7-15.8) against simulation, 3-5% against the real bill.
- Of the 162 sessions in 14 days, 23 passed 180k and carried 80.3% of the 3.20 billion input tokens after; the handoff's "mean 395, 2.9 billion" did not reproduce. These are tokens, not dollars.
- Start is now about 6,378 billed tokens headless after the trim and the CLAUDE.md cuts (was 11,874). Section 7's "waiting for Max" items 2 and 3 are done or changed: trim live, root .ignore in place.
- Dead since: cache collapses ($37 in 14 days), path hints, cx, RTK, fan-out cap.
