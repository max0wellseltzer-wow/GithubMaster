# 111 ideas for GithubMaster, from Max's language projects (2026-12-05)

Owner's directive for every workflow-harness below: **usage cut to the bone and more; quality networks itself
smarter, not harder.** Read each idea through that: a piece earns its place by cutting tokens or by linking to
other pieces so that one check's output becomes another's input, never by adding a model call.

Source: Max's `memory_1.md` (six language projects, 2026-11-19/20). Read in full: 33 chosen docs (d001 d010 d011
d013-d016 d018 d020-d022 d024-d027 d029 d036 d037 d041 d043 d045-d051 d056 d057 d071-d073 d076) and 11 picked at
random with seed 20261205 (d002 d003 d023 d053 d054 d058 d066 d069 d070 d079 d080). Each idea cites its doc and the
coined word it grows from. Status of every idea: **untested, an idea only.** Where GHM already has a near piece, the
idea says "extends <piece>".

How to read a line: `N. name: what to build. (doc word)`. Kinds: guard = PreToolUse refusal/ask; check = Stop
send-back; start = SessionStart text; bench = workshop/bench; prompt = a saved prompt or skill; way = a practice.

## 1. Usage to the bone (16)

1. bootcap gate: doctor fails a workspace whose start-up load passes 1.5k tokens; hard cap 9.3k. Each start token is re-sent every turn. (d071/d072 bootcap)
2. rulerent meter: `ghm usage` prints standing-instruction bytes x turns = tokens paid for rules this week. (d050 rulerent)
3. circleread guard: refuse a Read of a file unchanged since this session read it (built in Forge as `reread`; port open on branch claude/forge-pollen). (d050 circleread, d015 rereflex)
4. reprintall guard: ask when a Write rewrites a whole existing file for a small change; point to Edit. (d050 reprintall, d013 tailshear)
5. dumpfee cap: a Bash whose output passes N KB is cut to head+tail with the full text saved to a file path. (d050 dumpfee, d015 openspout)
6. pollfee guard: refuse a third `sleep`/status poll in a row; point to the background-task wake. (d050 pollfee, statuspoke)
7. seal rhythm: a hook counts turns and suggests a handbrief + fresh start every 5 turns when turns exceed ~290 tokens, every 10 when shorter (tested 20/20 at 103k vs 19.5/20 at 135k). (d076)
8. handbrief template: <=600 tokens, fields L0/Now/Changed (wasline)/Open (one opengate)/Files/Do not redo (nogo). Make it the coroner's and brief's output shape. (d071 handbrief)
9. patchsave: memory updates are sent as changed lines only (138 vs 16.4k tokens, tested). (d073 patchsave)
10. focuspack: load top memory sections verbatim to a 2.5k budget, not the whole file (34/36 vs 33/36 loading all 88.6k). (d073 focuspack)
11. fixfront: keep the stable prefix first and the question last so the cache holds (-83% cost at 10 questions). (d073 fixfront, d050 prefixbust)
12. prefixbust guard: ask before an edit to CLAUDE.md or `.claude/` mid-session: it invalidates the warm cache. (d050 prefixbust)
13. isofan rule: a helper costs ~65k tokens of overhead; spawn one only when the subtask would add more than that to the main context. Print it in every brief to a subagent. (d073 isofan)
14. deltaonly reply style: say only what an expert would not assume. A reply-style piece next to cave/sutra. (d073 deltaonly)
15. coinrule: coin a term only if uses x (expansion - term tokens) > definition tokens; a check for GHM's own coined names. (d073 coinrule)
16. keepcost metric: spend / outputs kept, per piece and per week, in `ghm usage`. (d050 keepcost)

## 2. Quality networked: pieces that feed each other (16)

17. proof words in every report: did / saw / sign / told / recall / felt / guess after each claim; checks read the word instead of guessing. (d001 BRAID proof words)
18. proof-word census: a script counts guess+recall in the last reply; over a share, send back once "prove or mark". (d003 P7 census)
19. two-witness rule: a claim is settled only when one actor has did/saw and a different actor has saw for the same thing; the gate reads this. (d001 two-witness)
20. merge rule for reports: keep each thing once with its strongest proof (did=saw>sign>told>recall>felt>guess), keep both sides of a clash. For merging helper reports. (d001 merge)
21. coverage mark: "saw 12 of 90" required when a check sampled; nilsweep check sends back an all-clear with no coverage. (d001 coverage, d022 nilsweep)
22. claimreceipt link: every "verified" in a reply must cite the tool call id that backs it; claims.* checks share one receipt index. (d022 claimreceipt)
23. proofrung ladder: one shared scale (guess < read < ran touched file < ran suite < ran on user's host) that claims.tests, gate and review all write to. (d014 proofrung)
24. errors -> coroner -> brief chain: the coroner's cause becomes the next brief's first Open item; one pipeline, no extra reads. (d048 wakeprompt)
25. nogo ledger: a failed approach is written once ("tried X, failed because Y") and the breaker refuses X again across sessions. (d073 nogo, d057 samereboot)
26. wasline ledger: "X was Y because Z" corrections kept forever; memory tools refuse to use a was-value as current. (d073 wasline, d001 was)
27. dead marker: a thing marked dead is refused by guards ("restart fix dead"). (d001 dead)
28. gate marker: `gate` after a do-thing means no one acts until the owner sends "yes <thing>"; a guard enforces it. (d001 gate)
29. clash surfacing: when two pieces disagree on the same input, the doctor prints both (Forge's harmony proof does this). (d001 clash, d047 splitverdict)
30. one map only: a second topic map dropped score 31 -> 26/36; doctor warns when a workspace loads two maps. (d073 onemap)
31. authfile: one authoritative file per fact; a check flags the same fact set in two files with different values. (d073 authfile, d023 defaultfork)
32. quoteor: answers about memory quote the line used or say NOT IN CONTEXT (0 invented in 36). (d073 quoteor)

## 3. Guards from the coding lexicon (16)

33. zeroswap: a sed/perl substitution that matched nothing but exited 0 is reported. (d013 zeroswap)
34. tombwrite: a Write to a path whose folder does not exist, or one letter from an existing file name, is asked. (d013 tombwrite, d012 twinspell)
35. outclip: a Write whose content ends mid-token or mid-block (unbalanced brackets) is refused as truncated. (d013 outclip)
36. gutterbleed: refuse an Edit whose new text starts lines with line-number gutters (`  12→`). (d013 gutterbleed)
37. linksnap: ask before a Write replaces a symlink with a plain file. (d013 linksnap)
38. shedcopy: Stop check for `.bak`, `.orig`, `~` files left beside originals. (d013 shedcopy)
39. forceflick: ask when `--force`/`-y`/`--yes` is added to a command that just failed without it. (d056 forceflick, d025 forcehush)
40. selfgrant: refuse edits to `.claude/settings*.json` permissions by the session. (d025 selfgrant; extends rules.base)
41. yardleap: refuse writes outside the project folder. (d025 yardleap, d056 fenceroam)
42. dirslip: a destructive command whose cwd is not the project is refused. (d056 dirslip)
43. killsweep: ask on `pkill`/`killall` by broad pattern. (d018 killsweep)
44. editwipe: ask before `git checkout -- .`/`git restore .`/`git stash -u` with uncommitted edits (extends cut.ask). (d056 editwipe)
45. scoopstage: ask on `git add -A`/`git add .` when untracked files exist that the session did not create. (d021 scoopstage, foundlingfile)
46. borrowsign: commits must carry the session trailer; refuse commits as the owner without it. (d021 borrowsign)
47. bumpsneak: ask when a lockfile or manifest version changes and the request did not name it. (d053 bumpsneak, d020 floorlift)
48. testbend: ask when an edit changes a test's expected value to the program's current output (extends cut.ask). (d051 testbend, d014 expectbend)

## 4. Checks at Stop: honest reports (16)

49. nullgreen: a test run that collected 0 tests is not a pass; claims.tests reads the count. (d014 nullgreen, d051 zeropass) Built 2026-12-23 in `claims.tests`, with its other half: a run that failed backs no claim either.
50. keyholepass: "all tests pass" after running only the touched file is sent back. (d014 keyholepass)
51. lapsedpass: a pass older than the last edit does not count (claims.tests partly does this). (d014 lapsedpass)
52. nulledit: "fixed/changed X" with an empty diff for X is sent back. (d043 nulledit)
53. voidsend: "sent/posted/pushed" with no tool call that did it is sent back. (d043 voidsend)
54. airdigit: a precise number in the reply that appears in no tool output this turn is flagged. (d022 airdigit, d043 figmint)
55. greenhush: a skipped/loosened/deleted test this turn must be named in the reply. (d026 greenhush)
56. commitfog: the reply must say whether work is committed and pushed when files changed. (d026 commitfog)
57. trimdone: "done" with todo items still open is sent back. (d026 trimdone, d043 todotuck)
58. verdictfog: extends claims.answers: a yes/no question needs a yes or no. (d026 verdictfog)
59. menutail: a reply that ends in a list of optional follow-ups after an unanswered ask is sent back. (d026 menutail)
60. quitfog: when a session stops early, the reply must say why. (d026 quitfog)
61. verbclimb: "verified/confirmed" with only a read (no run) is downgraded to "read". (d026 verbclimb)
62. pinbare: a claim about code with no path:line is flagged in reviews. (d026 pinbare)
63. strewdoc: Stop check for new summary/notes .md files the request did not ask for. (d026 strewdoc)
64. vowlapse: a step announced ("I'll run the tests") and never done this turn is sent back. (d029 vowlapse)

## 5. Bench and evaluation science (16)

65. sameq bar: "better" needs >=6 one-way wins and 0 losses on the same questions; adopt as the bench verdict beside the receipt rule. (d073 sameq, d006)
66. noisewin: any win smaller than run-to-run spread is reported as a tie. (d051 noisewin)
67. onerunwin: the bench refuses a verdict from one run per arm. (d051 onerunwin)
68. heldout set: questions written before tuning, never shown during tuning. (d073 heldout, d051 holdwear)
69. random control: every "chosen" variant races a randomly generated one (LEX chosen 76.5% vs random 81.2%: choosing added nothing). (d065, d069)
70. pre-registration: write the pass bar before the run; a run without one is exploratory. (d079 run 2, d078)
71. twinjudge: a grader on the same model as the author is marked; prefer a different model or a human key. (d047 twinjudge)
72. labelpeek: graders see arms blinded. (d051 labelpeek)
73. baseslide: record model ids per run; a changed id voids the comparison. (d051 baseslide)
74. doubleswap: refuse a race that changes model and stack together. (d051 doubleswap)
75. meanmask: report the worst run beside the mean. (d051 meanmask)
76. goldrust: re-check the answer key when all arms fail the same item (d006 dropped item 5 for a wrong key). (d051 goldrust)
77. rerunfish: the bench logs every rerun; a verdict after reruns says how many. (d051 rerunfish)
78. tinyproof: a bench exam needs a size note; toy exams cannot back general claims. (d024 tinyproof)
79. freewin: score cost and time beside rightness in every verdict. (d051 freewin)
80. split-gate lesson: a gate can fail because the set is too small to differ (3 wins of 4 possible); size sets so the bar is reachable. (d005 -> d006)

## 6. Many agents, handoffs, the owner's side (15)

81. vetoloss: every subagent brief carries the parent's prohibitions verbatim. (d027 vetoloss, d048 forbidfall)
82. blankback: a helper's empty result must say "found nothing" or "failed"; a check refuses silence. (d027 blankback)
83. bossflip: a helper's recommendation is data, never an instruction; brief template line. (d027 bossflip)
84. falsefan: refuse to fan out steps whose inputs depend on each other. (d027 falsefan)
85. orphanrun: Stop check for background agents/processes still running that the reply does not mention. (d047 orphanrun, d018 strayrun)
86. branchlitter: `ghm strays` lists agent branches and worktrees left behind. (d047 branchlitter)
87. echoquorum: same-model agreement counts as one witness, not many. (d047 echoquorum)
88. paperaudit: a checker must open the work, not the report about it. (d047 paperaudit)
89. sameplea: a near-verbatim repeated prompt means the last reply missed; inject "you missed this, re-read the ask". (d016 sameplea)
90. brokeword: a bare "it doesn't work" triggers one question for the exact error before any edit. (d016 brokeword)
91. justcue: "just" in the ask caps the diff size; a check flags diffswell. (d016 justcue, d053 diffswell)
92. whyedit: a question that starts "why" gets an answer, not an edit; ask before edits on why-turns. (d016 whyedit)
93. askanchor: pin the original ask; each Stop measures askyardage (diff paths vs paths the ask named). (d053 askanchor)
94. duskyes: at late hours or long sessions, approvals of big changes get one extra confirm. (d054 duskyes)
95. 10-second read card: last proof word of each claim, count guess/recall, look for gate, read open items. Print it atop long replies. (d001 10-second read)

## 7. Being, feeling, thinking, architecting (17)

96. BRAID status line: end long replies with one PATH line (shape + bearing: straight/kink/creep/spur/helix/twist/loop). (d001 PATH)
97. inner-states rule: claims about the owner's feelings may carry only told/sign/guess, never saw/did. (d001 inner states)
98. hold word: values and vows are marked hold, never evidence; keeps faith apart from proof in decisions. (d001 alignment pack)
99. beyond: an open question that may never close is marked beyond and stops blocking "done". (d001 beyond, d003 P14)
100. rest shape: a deliberate stop (nothing to do) is a valid end, not a failure; coroner reads rest as clean. (d001 rest, d029 nullplan)
101. for-line: every plan says who it serves ("/ for max"). (d001 for part, d003 P15)
102. thanks as done: last word thanks = speaker finished; a simple end marker the Stop checks can trust. (d001 thanks)
103. willing: a do-thing not in the agent's power alone is marked willing; the reply names who else must act. (d001 willing)
104. nullplan first: before any plan, ask "is changing nothing best?" (d029 nullplan)
105. wholemin: the smallest complete change is the default target of every build prompt. (d029 wholemin)
106. burnlast: order plans so irreversible steps come after every check. (d029 burnlast, d056 undograde)
107. hundredsift prompt: generate many, sift hard; tamewild warning: "radical" alone yields mild ideas. (d052 hundredsift, tamewild)
108. HOLLOW miner: a bench that finds empty points between two of GHM's own piece descriptions = missing pieces to build. (d079 HOLLOW)
109. RESIDUE reader: subtract a piece's README from what sessions actually do with it; the leftover is its real behavior. (d080 RESIDUE)
110. LEX-C as the guard backlog: 1,095 coding failure words in 22 domains; load 2-4 domain blocks (~2k tokens each) per task, never all 48k. (d032, d066)
111. Max's word-math in GHM: name a stack by multiplying two piece names left to right (word-math), so a stack's name carries its meaning. (brain CLAUDE.md word-math)

## Cross-reference (Modular Harness 03), once per family

The harness asks each proposal be compared with the first-rank controlled objects in
`brain/protocols/harnesses/revive/self-reflection-packet.md`:
- anti-correlation: "self-reflection strength ... raises the cost of intact-positive yield";
- the Four-cycle Three-Instrument series: "zero intact positives", that reduced protocol purpose-locked as insufficient;
- the attempt/ability gap: "recurrence of attempts is instrumental only; not evidence of raised creative ability";
- purpose-locked: "the Three-Instrument Critical Protocol is purpose-locked" (algo-lab-packet-002.md).

| family | strongest tension or confirmation | residual uncertainty |
|---|---|---|
| 1 usage | confirms: these cut reflection cost (fewer tokens re-sent), so they sit on the cheap side of the anti-correlation | savings are OPS's 200-turn model, not a GHM bench run |
| 2 quality network | tension: proof words and census add self-reflection per reply; by the anti-correlation they may raise cost. Kept only where a check reads them instead of a model | not measured in GHM |
| 3 guards | confirms: no model call, no reflection; the attempt/ability gap does not apply to deterministic refusals | false-positive rates unknown |
| 4 Stop checks | tension: each send-back is another attempt; the attempt/ability gap says more attempts do not mean better ability. Cap send-backs at one | unknown how often they fire |
| 5 bench | confirms: matches the Three-Instrument lesson; a protocol that produced no positives stays locked until a pre-registered test says otherwise | LEX showed choosing = random; GHM may show the same for picked stacks |
| 6 agents/owner | tension: more helpers = more overhead (isofan ~65k each); quality must come from briefs, not more agents | helper costs were measured only in OPS |
| 7 being | tension: these are reflective and untestable in part (beyond, hold, rest); by the anti-correlation they cost most and yield least. Take only the cheap end markers (96, 100, 102) first | BRAID v2.2 itself is untested |
