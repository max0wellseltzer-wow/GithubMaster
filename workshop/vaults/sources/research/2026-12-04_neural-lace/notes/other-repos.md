# Ground note: other-repos (read-only pass, 2026-12-04)

Scope: /home/user/assay, /home/user/autotrade.2, /home/user/brain. Nothing was written there, committed, installed or run
except read-only listings and grep. Repo facts are `path:line`. Doc facts are `Q|` lines, quoted from the file.
The Claude Code hooks doc is the mirror copy under the lace docs folder; the other doc quotes are the repo files themselves.

## 1. What exists

### 1a. Start cost per repo (what a session pays before its first message)

| repo | file | bytes | loaded how | evidence |
|---|---|---|---|---|
| assay | /home/user/assay/CLAUDE.md | 828 | project rule file | `wc -c`, read |
| assay | /home/user/assay/README.md | 2258 | read on demand (CLAUDE.md tells the session to read it) | `wc -c`, read |
| assay | /home/user/assay/assay/README.md | 12861 | not loaded at start; the full reference | `wc -c`, read |
| autotrade.2 | (no CLAUDE.md) | 0 | sessions are told a CLAUDE.md here is Max's own | /home/user/autotrade.2/README.md:7 |
| autotrade.2 | /home/user/autotrade.2/README.md | 1813 | start hook prints the root README whole | /home/user/autotrade.2/tools/guard.py:79-94 |
| brain | /home/user/brain/CLAUDE.md | 869 | project rule file, "SAVE MODE" | `wc -c`, read |
| brain | /home/user/brain/brain/CLAUDE.md | 5531 | map of tools; nested, read on demand | `wc -c`, read |
| brain | /home/user/brain/brain/CONTEXT.md | 15436 | now/next; not printed by any start hook read | `wc -c`, read |

Start hooks that print (what a session receives as additionalContext, not what it reads):

| hook | cap in code | where |
|---|---|---|
| brain session_guard.py --start | CAP 3,000 per printed file; STARTUP_BUDGET 9,000 | /home/user/brain/.claude/hooks/session_guard.py:59, :61, :448 |
| brain fractal-memory session_start.py | core <= 2,500; total <= 4,000 bytes | /home/user/brain/fractal-memory/hooks/session_start.py:22, :26 |
| autotrade guard.py --start | none in start(): plan Goal/Scope/current step, root README, scope READMEs, newest handoff, whole | /home/user/autotrade.2/tools/guard.py:79-94 |
| assay hook.py (SessionStart) | one line; NOT INSTALLED | /home/user/assay/assay/hook.py:11 |

### 1b. Things, one row each

| name | what model work it replaces or avoids | Claude Code event or command | mechanism in one line | measured effect (source) | evidence |
|---|---|---|---|---|---|
| assay `native.py` laws | a model judging "did this edit break what this file always kept true" | CLI `run`, `check`, `laws`; the gate `judge_file`; the hook is the intended caller | for each file, walk every first-parent version oldest to newest, ask yes/no questions per version, count streaks, pin each break to its commit | 19% / 25% / 25% of breaks later undone at LAW_AT 1 / 3 / 10; 421 to 275 alarms at 3 (code comment); 117 breaks, 3 undone for the rejected old-lines law (README) | /home/user/assay/assay/native.py:1-12, :38-50, :241, :278, :338, :447, :500, :612, :624 |
| assay `judge_file` (the one gate) | a second path that could disagree | every guard (check, diff, ci, hook, keep) | own laws with held >= LAW_AT; else family laws as negative held; returns [(law, held, note)] longest-held first | not measured | /home/user/assay/assay/native.py:612-633 |
| assay `hook.py` | model re-reading laws before an edit and after it | PreToolUse and PostToolUse on Edit|Write, SessionStart | advisory only: adds context, never blocks, prints nothing on error | not measured; "NOT INSTALLED by anything here" | /home/user/assay/assay/hook.py:1-30 |
| assay `commons.json` | model guessing what a file kind usually keeps | read inside `say` / `judge` notes | counts only (no path, content or column name) across 14 public repos | "every .json that stopped parsing ... was later undone" (assay/README.md:50) | /home/user/assay/assay/README.md:34-60 |
| assay second engine `assay.py` | model re-running cited read-only commands to see if they still answer the same | `run`, `explain`, `diff` | replays each command in notes at each past day; sorts into law, detector, counter, ratchet | prediction outcomes exist in ASSAY.md; NOT IN CONTEXT (not read) | /home/user/assay/assay/README.md:63-70 |
| autotrade `stop_check.py` | model re-running a repo's checks before finishing | Stop | runs CHECKS only if there is uncommitted or unpushed work; exit 2 sends the session back to fix | not measured | /home/user/autotrade.2/.claude/hooks/stop_check.py:1-18, /home/user/autotrade.2/.claude/settings.json:107 |
| autotrade `judge_check.py` | model reading a new code file to see if it redoes an old job | once at session end, via CHECKS; one call to `claude -p` with no tools | sends only docstrings and names of new files plus one line per existing file; verdict cached per content | "about 2,000 tokens of fixed cost and 2 seconds" (docstring, dated 2026-11-16) | /home/user/autotrade.2/.claude/hooks/judge_check.py:1-16, :108 |
| autotrade `dupes_guard.py`, `dupes_check.py`, `island_check.py` | model noticing duplicate code or new islands | PreToolUse (dupes_guard prints REFUSED), Stop (checks) | free checks for names, copied bodies and islands | not measured | /home/user/autotrade.2/.claude/hooks/dupes_guard.py:199, :259 |
| autotrade `tools/guard.py` | model reading the plan and README on its own; model straying outside scope; big file reads | SessionStart --start; PreToolUse Read, Edit, Write; PostToolUse | prints the plan's current step and READMEs at start; denies out-of-scope edits and whole reads over BIG_READ | not measured | /home/user/autotrade.2/tools/guard.py:1-12, :71-77, :79 |
| autotrade `rule_guard.py` | model writing rule files it was not asked to; silent drift in protected files | PreToolUse Edit|Write; Stop; SessionStart | silent when clean; a rule file may only be written by Max; protected files hashed at start, compared at stop | not measured | /home/user/autotrade.2/.claude/hooks/rule_guard.py:1-30 |
| autotrade `rtk_guard.py` | permission rules missed when a command is prefixed with `rtk` | PreToolUse Bash; SessionStart | strips a leading `rtk` from each part, then applies the deny and ask rules | not measured | /home/user/autotrade.2/.claude/hooks/rtk_guard.py:1-15 |
| brain `session_guard.py` | model reading rules, README and newest handoff by tool call | SessionStart --start; PreToolUse Read | prints RULES, README and newest handoff, each clipped to CAP | not measured here | /home/user/brain/.claude/hooks/session_guard.py:59-61, :101, :435, :448 |
| brain `fractal-memory/hooks/session_start.py` | model opening the big notes first | SessionStart (NOT in this repo's settings; see gaps) | repacks stale packs, prints the core and a list of braces | 96% fewer tokens for the core (estimate, chars/4) (fractal-memory/README.md:46-54) | /home/user/brain/fractal-memory/hooks/session_start.py:1-3, :22, :26 |
| brain `prompt_brace.py` + `braces/` | model re-deriving the steps of a repeat task | UserPromptSubmit (NOT in this repo's settings) | matches prompt words to a brace's @when line; needs >= 2 shared words; injects @do/@check/@stop, <= 900 bytes | not measured (README: "saves thinking only if its task really repeats") | /home/user/brain/fractal-memory/hooks/prompt_brace.py:1-2, :16 |
| brain `fz.py` (pack, peek, find, get, brace) | model loading whole notes | the model runs it by Bash, per CLAUDE.md step 2 | layered packs: core, then keyed nodes; `brace` picks a brace by TASK | core 10,113 B vs 244,067 B for 35 sources; whole .fzm 8% larger than sources (fractal-memory/README.md:46-54) | /home/user/brain/fractal-memory/fz.py:194 |
| brain `free.py mine` | a person noticing repeated tool chains | a command the user runs (zero Claude usage) | counts 3-to-5-step chains of tool names across transcripts, once per session; prints the top N | not measured (not run) | /home/user/brain/fractal-memory/free.py:93-114 |
| brain `free.py skill-rent` | skills that cost bytes on every request but are never used | a command the user runs | description bytes per skill vs `Skill` tool calls in 4 weeks; prints skillOverrides to paste | not measured (not run) | /home/user/brain/fractal-memory/free.py:67-92 |
| brain `free.py startup-cost` | a person guessing start load | a command | runs each SessionStart hook with `{}` and sums bytes | not measured (not run: it would run session_start.py, which can repack) | /home/user/brain/fractal-memory/free.py:33-50 |
| brain `ask.py` | model grepping the brain | a command, per CLAUDE.md "Ask" | passages of 6 lines, rare-word coverage >= 50%, else NOT IN THE BRAIN | not measured | /home/user/brain/brain/ask.py:1-12 |
| brain `cave_hook.py --prompt` | model re-deciding a per-prompt rule | UserPromptSubmit (wired) | returns additionalContext per prompt | not read (wired; /home/user/brain/.claude/hooks/cave_hook.py:129) | /home/user/brain/.claude/settings.json:331-341 |
| brain `pulse_brief.py` | model asking "what needs action" each session | SessionStart (NOT wired in repo settings) | prints only items that need action, reads only | not measured | /home/user/brain/brain/pulse_brief.py:1-3 |
| brain `_sleep/` and `dream.py` | a model reviewing 270+ memory files | run by hand | sleep replay: "676 transcripts, 139.5 s" (CONTEXT.md) | timing from CONTEXT.md; not verified | /home/user/brain/brain/_sleep/ (manifest, settled, roots) |
| brain ablation study | the question "does the memory pay" | none; offline study | full / pruned / minimal / none arms | memory questions: full 8/8, pruned 2/8, minimal 1/8, none 1/8; $0.030 vs $0.043 per memory question (one trial) | /home/user/brain/brain/library/ablation/RESULTS.md:26, :31 |

Counts: brain saved_prompts/templates has 22 prompts and an INDEX.md; brain brain/library has 27 entries; brain fractal-memory/braces has 6 braces (fix-bug, handoff, long-session, save-memory, save-tokens, search-notes).

## 2. Mechanisms worth copying

### 2a. Assay's law learning (native.walk and transitions), as an algorithm

Input: one file's versions, oldest first, first-parent only (`history`, /home/user/assay/assay/native.py:338-340).
For each version `cur` after the first, compute `transitions(prev, cur)`, a dict of questions with one right answer each,
`law -> (ok, note, lost)`. Examples from the code:
- `keeps_its_lines`: asked when prev.n >= 20; ok when cur.n >= 0.5 * prev.n (/home/user/assay/assay/native.py:45, :248).
- `never_doubles`: asked of records and tables only, when prev.n >= 20; ok when cur.n < 1.9 * prev.n (native.py:44, :251-253).
- `never_loses_a_line` and `append_only`: the Counter of non-blank lines that vanished (native.py:255-257).
- `header_stable` (native.py:261), `keeps_its_keys`, `vocabulary:COLUMN` (a column drawn from at most 12 values, native.py:41, :270).

Per law: a streak counter (`streak[law]`) rises by 1 on each ok version and resets to 0 on a fail. A law is recorded at
the end only if its streak >= LAW_AT = 3 (native.py:47, walk's last lines). A break is written when the law fails
after a streak of >= 1; the break dict holds path, law, held (the streak it broke), commit, at, subject, note, and
`named` (does the commit message name the file; this was tested and thrown out, see section 3).

Repair: a break stays open. On each later version, `repaired(law, lost, cur)` asks whether the thing that was lost is back:
- lines: at least 80% of the lost lines are present again (native.py:278, :282-283; the 0.8 rule is a deliberate choice).
- doubling: cur.n <= 1.2 * the size before the doubling.
- keys and headers: lost keys or the old header are back.
When repaired, the break records repaired commit, time and `hours` (how long it stood). That "hours it stood" is the
track record: nobody had to judge the break.

Regrow: a collapsed file that is as long again within 720 hours (REGROW_HOURS, native.py:72) is recorded as `regrown`
(walk, native.py:447-470).

### 2b. The calibration step (the part that makes the threshold defensible)

LAW_AT is not a guess. Its comment records the measured share of breaks later undone at each threshold: 19% at 1,
25% at 3, 25% at 10, and 43% at 20 on 23 breaks (native.py:47-48). The conclusion written beside it: a higher bar buys
fewer alarms, not better ones. This is the method to copy: for any new threshold, measure the share of alarms that were
later undone (repaired) at each candidate value, and write the table into the constant's comment.

### 2c. The one gate and the caveat dictionary

- `judge_file` is the single path (native.py:612, handoff decision 6). Every guard calls it. The lace should have one
  scoring function the same way.
- `CAVEAT` (native.py:55-69): each law has the commonest honest reason it breaks, e.g. "keeps_its_lines": "a file cut on
  purpose looks the same as a file emptied by accident". Printed beside each alarm. A transcript analogue: each habit
  alarm should print the commonest honest reason it breaks.
- `NOTICE` (native.py:46): a law with bad record (28 breaks, 0 undone) is demoted: recorded, not raised.
- `REJECTED` (native.py:50-53): ideas thrown out on evidence, kept by name so they are not rebuilt. Two entries, each
  with its numbers. The lace should keep the same kind of list.

### 2d. Advisory-only hooks (assay hook.py docstring, autotrade rule_guard, brain session_start)

- Assay hook: "It never blocks and never fails" and "A hook that can break a session is worse than no hook."
  (/home/user/assay/assay/hook.py:1-8). Errors print nothing and exit 0.
- Autotrade rule_guard: "no output at all when clean, so they add no tokens to a session" (rule_guard.py:1-4).
  Silence on the clean path is the cheap path.
- Brain prompt_brace: "prints nothing if none match" (prompt_brace.py:1-2). A match costs about 900 bytes at most.

### 2e. Paid judgement is kept to one call (autotrade judge_check)

Once per session end, only for new code files of MIN_LINES or more, one call to `claude -p --model MODEL` with no tools,
no hooks, no plugins, no project settings; verdict cached per content in the git folder; if the command is missing, the
check passes (judge_check.py:1-20, :108-118). This is the one place in the three repos where a model call is wired to a
hook. The docstring says free checks cannot see "the same job written again under new names"; only reading can.

### 2f. Brain: transcript mining that exists

`free.py mine` (/home/user/brain/fractal-memory/free.py:93-114) is the only transcript-learning code in the three repos:
- each tool_use becomes a step word: the tool name, plus the first word of a Bash command after `cd`/`export`/env assignments are stripped;
- for n in 3, 4, 5, the set of n-grams in each session is taken (a set, so one count per session);
- chains of more than one distinct step, most common first, are printed as brace candidates.
It counts sessions, not occurrences, and has no minimum and no outcome. It is a candidate list for a person, not a law.

### 2g. Brain: the brace format as a reflex answer

A brace is `@when` (keywords), `@do` (steps), `@check`, `@stop` (fractal-memory/braces/*.brace). The hook needs at least
2 shared words with @when (prompt_brace.py:16) and injects at most 900 bytes. This is the mechanism for the lace's
"reflex answered by code": the model is handed the steps instead of re-deriving them. Note the brace text itself says
"ASK MAX FIRST" for memory saves (save-memory.brace), i.e. a judgement rule stays in the brace, not in code.

## 3. Limits and traps

- Breaks are often intended. Assay's own handoff: "My first hypothesis, that a broken long-held law is usually a mistake.
  In this repo most were Max's rulings." (/home/user/assay/docs/handoffs/2026-11-13_1050_bd7c30a0.md, "Tried and thrown out").
  A transcript habit that breaks may be a deliberate change; label the break, do not treat it as an error.
- Dead ideas, with their numbers: a law on a file's oldest lines (117 breaks on 15 repos, 3 undone); the commit message
  naming the file as a decision signal (26% undone when named, 25% when not); doubling for documents and code (11 breaks,
  1 undone); lost headings as an alarm (28 breaks, 0 undone) (native.py:50-53; assay/README.md "Tried and thrown out").
- Hard constraints from assay: first-parent history only (a renamed file restarts); files over MAXBYTES = 2,000,000 are
  skipped whole (native.py:37); a file needs MIN_VERSIONS = 4 (native.py:38). Law names are interfaces: renaming one
  breaks old laws.json files (handoff, decision 1).
- Assay's commons carries counts only, by design (handoff decision 5). Privacy is a constraint the lace must keep too.
- Hook drift: CLAUDE.md in brain says the core "is printed at start by session_start.py", and fractal-memory/README.md
  says `free.py wire` adds the two hooks. In /home/user/brain/.claude/settings.json neither session_start.py nor
  prompt_brace.py is wired (the SessionStart list is at :159, UserPromptSubmit at :331 and names only cave_hook.py and
  readyGHM.py). The brain's CLAUDE.md fallback ("if it is not, run fz.py peek") covers the gap by hand. Whether
  ~/.claude/settings.json wires them is NOT IN CONTEXT.
- CONTEXT.md says pulse.ps1 runs at every session start "a SessionStart hook in ~/.claude/settings.json". That user-level
  file is not in these repos; NOT IN CONTEXT whether it is wired.
- Token numbers in fractal-memory are estimates (chars/4), not API counts (fractal-memory/README.md "Measured" section).
  Phrase-zip saved about 1.4% on those notes; the win is layered loading, not compression.
- Ablation evidence is thin: one trial; 105 of 216 runs have a result; 106 runs failed in 86 seconds with no recorded
  cause (RESULTS.md, "Half the study is missing"). Its own note: "Treat every difference below as 'one run each', not as
  settled." The pruned arm lost facts that lived in old notes (2 of 8 memory answers).
- Hooks doc: "A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are
  capped at 10,000 characters" (Q| below). The start hooks above are well under it (3,000 and 4,000 bytes).
- Settings deny list (brain): Skill, TaskCreate, WebFetch and others are denied at /home/user/brain/.claude/settings.json:128,
  :132, :136. A lace that needs these tools must not assume they are present.
- Autotrade stop hook: the docstring says "Claude Code caps a Stop hook at 8 consecutive continuations, so a check that
  cannot pass does not loop forever" (/home/user/autotrade.2/.claude/hooks/stop_check.py:1-9). Not verified here.
- Autotrade guard: the Read deny for whole files over BIG_READ means a session that needs a big file must page it;
  this is enforced by code, not by the model's choice (/home/user/autotrade.2/tools/guard.py:71-77).

## 4. Gaps for the lace

1. Learning session habits from transcripts with an outcome. No code in the three repos labels a session as good or bad.
   Idea: take the assay unit (a version becomes a session, in time order, main thread only, which mirrors first-parent)
   and a habit as a question with one right answer per session (for example "did the session re-read a README it had
   already been given"). Keep a streak; break when it fails; repaired when a later session goes back to the habit.
   [IMAGINED: the transfer; assay's evidence is for files, not sessions.]
2. A threshold for habits, measured. `free.py mine` uses no minimum count (free.py:103-113). Idea: copy assay's LAW_AT
   method: replay past sessions at candidate thresholds and record the share of alarms later undone before writing the
   number into the constant.
3. Repair detection for habits. Assay can say "undone after N hours" because git records the undo. The transcripts
   record the undo only if the session says so. Gap: a cheap detector for "the user reverted or re-asked" (NOT IN CONTEXT:
   no reading of this exists in the repos).
4. Start-load measurement per session. startup-cost exists (free.py:33) but nothing writes its numbers. Idea: append one
   line per SessionStart (bytes printed per hook, session id) to a history file, the way assay appends to history.jsonl.
5. Brace hit tracking. prompt_brace.py never records whether it matched or whether the steps were followed. Idea: log
   (brace, prompt hash, matched words) and the session's next verdict, then apply gap 2 to braces.
6. Wiring check. The brain's docs name hooks that the repo's settings do not wire (session_start.py, prompt_brace.py,
   pulse_brief.py). Idea: a free check, like autotrade's filing_check, that fails when a named hook is not in settings.
7. Cross-repo commons for habits. Assay's commons.json shares counts across 14 repos, with no path or content. No
   equivalent exists for session habits. Idea: share brace hit counts only, under the same no-content rule.
8. Read-once ledger. Autotrade guard denies big reads; the brain has no ledger of which files a session has already read
   in this session outside what state_packet.py does (NOT IN CONTEXT: state_packet.py not read).
9. Judgement that stays with the model: autotrade's judge_check is the only model call wired to a hook, and it is for
   rebuilds under new names. Keep the model there; everything else in the three repos is code.

## Strands the lace should reuse (short list)

- assay native.walk + transitions + repaired: the law/break/repair loop, per file, with hours-it-stood.
- assay judge_file: one gate; NOTICE, CAVEAT and REJECTED as data, not prose.
- autotrade guard.py --start and deny-once: scope and read-first enforced by code, silent when clean.
- brain prompt_brace + braces: a reflex answer injected per prompt, under 900 bytes.
- brain free.py mine: the transcript-chain step extractor, reusable as the habit detector's input.

## Quotes (doc facts)

Q| /home/user/assay/docs/handoffs/2026-11-13_1050_bd7c30a0.md | **First-parent history only**, and a renamed file starts again as a new file. Changing either changes every count.
Q| /home/user/assay/docs/handoffs/2026-11-13_1050_bd7c30a0.md | The crucible showed the share of breaks later undone is flat from 3 to 10, so 3 buys fewer alarms, not better ones.
Q| /home/user/assay/assay/README.md | Before editing a record or a rules file: `assay.py laws PATH`. Before committing: `assay.py check`. A broken law is
Q| /home/user/assay/assay/README.md | A law is guarded once it has held three versions. A column is asked to be unique only when it has twenty values.
Q| /home/user/autotrade.2/README.md | A CLAUDE.md here, if any, is Max's own; sessions do not write one.
Q| /home/user/brain/CLAUDE.md | Repeat task? `python3 fractal-memory/fz.py brace "TASK"`, then follow its steps (the prompt hook injects them when they match).
Q| /home/user/brain/fractal-memory/README.md | Token numbers are chars/4 ESTIMATES, not API counts.
Q| /home/user/brain/brain/library/ablation/RESULTS.md | **105 runs have a result, all from the first trial. 111 have none.**
Q| /home/user/brain/brain/CONTEXT.md | pulse.ps1 runs at every session start (a SessionStart hook in ~/.claude/settings.json); sleep runs by hand.
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters:
Q| <mirror>/https___code_claude_com_docs_en_hooks_md | The `additionalContext` field passes a string from your hook into Claude's context window.
