# Skill routing: what matches a task to a skill, agent, brace or tool today, and what it costs

Scope: read-only pass over /home/user/skill-maestro, /home/user/maestro-companions, /home/user/brain/skill-library/librarian,
/home/user/brain/skill-library (count only), /home/user/science-personas, <repo>/.claude/skills,
<repo>/loadout/kits/limit/skills, <repo>/loadout/kits/find/route. Also read the brain's
fractal-memory brace matcher and hook, and the live hook wiring in two settings files. Commands run: triage and whisper
(read-only, --no-ledger), find.py (timed; cache written to a scratch TMPDIR), and a fastembed import check. Nothing
installed, committed or benched.

## What exists

| name | what model work it replaces or avoids | Claude Code event or command it runs on | mechanism in one line | measured effect (source) | evidence |
|---|---|---|---|---|---|
| skill-maestro `triage` | deciding whether a task needs a skill sheet at all | `score` / `triage` CLI; the SKILL.md tells the model to run it first | regex: open-work words -> FULL; GT-card ids with a spec -> SKIP; a question about skills or <=8 words -> QUICK; else FULL | 4 probe prompts gave FULL, FULL, QUICK, FULL in 0.21 s wall. Claimed "~9,000 tokens saved per skip", no measurement shown | maestro.py:3065-3113 ; maestro.py:3551 ; SKILL.md:58-62 |
| skill-maestro `whisper --hook` (concert.py) | choosing names for a prompt, one line in context | UserPromptSubmit hook (snippet only; OFF until owner pastes it) | purpose_rank over the prepared index, then pick_count (1-22 by size), prints WHISPER line + NEXT STEP | 0.24 s wall for a prompt, self-reported 0.06 s; not wired in the two settings files read (see Limits) | concert.py:4-5 ; concert.py:396-423 ; concert.py:506-512 ; concert.py:515-537 |
| skill-maestro `score` sheet (meaning + words) | FULL-task reading, ranking of ~1-22 picks | `score` CLI, invoked by the model | fuses meaning-vector rank (bge-small-en-v1.5 via fastembed, cosine) with word ranks by reciprocal rank fusion, k=60 | held-out at pool 66/79, top-3 36/79, top-1 23/79 (v20.1.1 entry); the v20.0.18 entry says 25/79 and 38/79 on the same key (mismatch, see Surprises). Sheet costs ~400-600 tokens (SKILL.md) | CHANGELOG.md:8 ; CHANGELOG.md:11 ; SKILL.md:62 ; meaning.py:5-7 ; meaning.py:52 ; meaning.py:182-187 ; meaning.py:607-613 |
| skill-maestro `phase.py`, `personal.py`, `hindsight.py` | the learned tilt: which skills this machine reached for | inside score; hindsight counts whispers | votes from this machine's history (phase = skills reached after the current session's skills; personal = rated skills on similar prompts) | 26/26 phase selftest, 32/32 hindsight selftest (CHANGELOG line 8, not rerun) | phase.py ; personal.py ; hindsight.py:82 ; CHANGELOG.md:8 |
| skill-maestro `listing.py` | the start-context listing of every skill description | SessionStart hook runs `apply --quiet` (per its docstring) | sets skillOverrides so non-core skills are name-only; core list in listing_core.txt | estimate: ~12,979 tokens per session start for 817 skills, against ~122,556 if all described (4 chars/token estimate, NOT measured as tokens) | listing.py:1-22 ; CHANGELOG.md:18 |
| librarian `find.py` (brain skill-library) | finding one of 4,731 custom skills by task words | Bash call the model makes, after a SKILL.md tells it to | three rankers fused by 1/(60+rank): word overlap (name x3 + desc), BM25 over name+desc, BM25 over the first 4,000 bytes of body; prefix stems of 5 chars | timed here on 4,735 folders: 1.45 s cold, 0.57 s warm (this run). Accuracy: a comment says top-8 on 45 real pairs, 19 with bodies vs 17 without, "provisional" | find.py:7 ; find.py:26-27 ; find.py:38-39 ; find.py:42-68 ; find.py:96-104 ; find.py:97-98 |
| librarian SKILL.md | the model's own search steps | read by the model when a skill is named | 5-step procedure: find library, run find.py, Read top SKILL.md, `--name` for /name, mark [found] as untrusted | not measured | brain/skill-library/librarian/SKILL.md:9 |
| skills.base `skills_start.py` (GithubMaster kit) | the model's search for a skill it needs, by a pinned list | SessionStart hook | prints one line per pinned skill (name + description cut at 120 bytes), total cap 1,500 bytes, plus a "lamp" line naming find.py | "a median run -32%, 4 of 5 right, against no line, 5 v 5" (5 trials, in the code's own comment) | skills_start.py:3-8 ; skills_start.py:22 ; skills_start.py:44-47 ; skills_start.py:52-58 |
| skills.shelf (GithubMaster kit) | skill names the model never uses, costing listing tokens | installer writes skillOverrides "user-invocable-only" into settings | takes skills listed in transcripts and never used (not kept by CLAUDE.md or .claude/*.md) out of the listing; owner keeps /name | headless haiku start, 42 listed skills: 39,298 -> 38,168 input tokens (-1,130, 2.9%), one run; in-repo settings file -1,149. Cloud behaviour NOT known | install.py:1-22 (docstring, line 20 holds the numbers) |
| skills.forced (GithubMaster kit) | a language's rules being applied because the model chose to | SessionStart hook (also SubagentStart via subagents.base, not read) | cat every .claude/forced/*.md, cut at 6,000 bytes each, total 16,000 | not measured in this pass | forced_rules.py:21-22 ; forced_rules.py:27-30 ; install.py:60 |
| skills.cap (GithubMaster kit) | a skill body too big to read whole | a check run by the model or a gate, not a hook | body byte count over 8,192; tool-name wording outside code | not measured | skill_cap.py:28 ; skill_cap.py:1-19 |
| route.allowance (GithubMaster kit) | a subagent's reply length and tool-call count | SubagentStart (context) and SubagentStop (one log line) | injects "at most 12 lines... stop after 25 tool calls" as additionalContext; logs type, id, token counts | about 300 bytes of context per subagent; "asked, not enforced" (its own docstring) | route.allowance/allowance.py:29-32 ; route.allowance/install.py:20-22 ; install.py:43-44 |
| route.card (card_patch.py) | a helper's card text re-derived by the lead | not a hook; a helper calls `apply` | refuses a patch unless every named path is git-tracked, text <=200 chars, no line break | "Not measured" (its own docstring) | card_patch.py:6-19 ; card_patch.py:41-58 |
| subagent_start.py (brain .claude/hooks) | a subagent starting without house rules | SubagentStart | runs the workspace's SessionStart hooks and hands their output to the subagent; per-type selection (FOR_TYPE) | not read further | brain/.claude/hooks/subagent_start.py:1-15 ; :171-185 |
| prompt_brace.py + fz.py `brace` (brain fractal-memory) | re-deriving steps for a repeated task type | UserPromptSubmit hook (prompt_brace.py); `fz.py brace "TASK"` by the model | bag of words: count of prompt words in the `@when` line of each .brace; injects @do/@check/@stop lines if score >= 2; 6 braces, 2,955 bytes | a dry run with "fix the bug in the login handler" matched fix-bug.brace (score 2); no precision measured | brain/fractal-memory/hooks/prompt_brace.py:8-16 ; brain/fractal-memory/fz.py:194-204 ; brain/CLAUDE.md:6 |
| skill-finder `find_skill.py` (maestro-companions) | the same as librarian, for the skill-finder skill | Bash by the model | TF-IDF weighted word overlap, name boost | not measured here (not run) | skills/skill-finder/find_skill.py:1-6 |
| route-audit / route_rank (maestro-companions) | nothing at run time: a test of the router | a check the owner runs | feeds each skill's own body pitch to the router and reports confusions | route_rank.py:3 says 26 skills never reach the router's top 5 for their own pitch (2026-10-15) | skills/route-audit/route_audit.py:1-5 ; skills/skill-health/route_rank.py:3 |
| GithubMaster `.claude/skills` (20 folders) | the model reading a skill it does not need | SessionStart listing (all 20 described) | the repo's own short list; everything else via librarian | the README says every listed skill costs context on every request (no number) | GithubMaster/.claude/skills/README.md:4 |
| GithubMaster settings skillOverrides | listing cost of anthropic-skills and some custom skills | settings.json read at start | sets "user-invocable-only" per skill | not measured here | GithubMaster/.claude/settings.json:437-446 |
| science-personas | nothing: 14 expert-persona skills, text only | a skill the model picks | none; no scripts, no matcher | not measured | science-personas/README.md:3 |
| maestro-companions | nothing: 70 companion skills chosen by ledger evidence | installed skill set | no matcher of its own; picked by skill-maestro | README says 70; not measured | maestro-companions/README.md:3 |

Counts (measured now): 4,731 SKILL.md files in 4,735 folders of /home/user/brain/skill-library (`ls */SKILL.md | wc -l`).
The librarian docstring says "~2,500" and the GithubMaster README says "~2,580": both are stale against disk.

## Mechanisms worth copying

1. Triage by regex before any scoring, zero model tokens. maestro.py:3100-3113 is the whole rule. Open-work words
   (TRIAGE_OPEN, maestro.py:3065) beat everything, a card id with a spec gives SKIP, a skills-question or a <=8-word
   prompt gives QUICK. Evidence: 4 probes, 0.21 s wall, correct on the probes run (see table). A lace can reuse this
   verbatim as the first hook step.
2. One-line whisper that names the winner and an action. concert.py:528 and :536 print
   `NEXT STEP: if /<name> fits this prompt, call the Skill tool with skill "<name>" before working; otherwise go ahead`.
   The model is told only the winner and a yes/no fit check, not the library. Number of names follows the task size
   via pick_count (concert.py:396-407; maestro.py:588). Timed 0.24 s wall with words only.
3. Index with a stamp, rebuilt only when it changes. find.py:44-46 stamps the cache with (count, max mtime, path,
   catalogue mtime); load_index returns the cache on a match (find.py:48-53). Cache lives in the temp dir (find.py:26).
   Cost on this 4,731-skill library: 0.57 s warm.
4. Three cheap rankers fused by rank, not by score. find.py:96-104 sums 1/(60+rank) over three lists. This avoids tuning
   weights across scales. skill-maestro does the same with rrf_k=60 (meaning.py:607-613; dial M06 in maestro_dials.md).
5. Name weighting: find.py:92 counts a name hit x3 (`3 * len(want & name_st)`), NAME_WEIGHT=3 (find.py:27 region).
6. A rejected idea with its reason written next to the code: find.py:97-98 says a usage-weighted variant was rejected
   because it "only pushed skill-maestro up"; maestro.py:2395-2399 strips asking words ("is there a skill for")
   because they matched every self-describing skill (16% of the library took 38% of the pool). Keep this habit: it is
   the fairness rule in references/FAIRNESS.md ("depends on how well it fits the task, and on nothing else").
7. Shelving instead of deleting. skills.shelf writes `"skillOverrides": {"<name>": "user-invocable-only"}` only for
   skills listed, never used and not named in CLAUDE.md or .claude/*.md (install.py:1-12). The owner keeps /name.
   Measured -1,130 tokens on one headless run (install.py:20).
8. Hook output that carries its own cost line. Each hook's output says its size and seconds: "WHISPER (0.06s, QUICK,
   2 by task size)" (concert.py:535), and the whisper hook caps itself: HOOK_ASK = 1.2 s (concert.py:505).
9. Subagent allowance as context, not as enforcement: allowance.py:29-32 gives the rule as text and install.py:22 says
   "The allowance is asked, not enforced." Copy the honesty; do not claim a cap nothing counts.

## Limits and traps

- Meaning ranking needs a non-stdlib model. meaning.py:5-7 embeds each skill with fastembed (BAAI/bge-small-en-v1.5).
  SKILL.md:14 says "Pure Python 3.10+, standard library only", and the fastembed import check here printed `fastembed False`
  (numpy True). Without fastembed, `rank` returns None and only the word readings run (meaning.py:22). So the
  documented "standard library only" is true for triage and whisper, not for the full meaning reading. The lace
  constraint on models is NOT IN CONTEXT here: ask before copying the meaning path.
- The model is still the judge, and the code's top pick is often wrong. O1_RERANK says the right skill is in the pool
  46 of 58 times but in the top 3 only 12-13 times. Held-out top-1 is 23-25 of 79 (about 30%), top-3 36-38 of 79
  (about 46%), pool 66 of 79. A lace that hands the model only one winner, with no fit check, would be wrong about
  70% of the time at top-1 on the probes. NEXT STEP keeps a yes/no judgment for this reason.
- Scale and speed traps: find.py caches in the temp dir, so a cloud reset rebuilds it (find.py:26). Each call stats
  every SKILL.md to make the stamp (find.py:46), which is part of the 0.57 s warm time.
- Body truncation: find.py reads only 4,000 bytes of each SKILL.md (find.py:57). Body BM25 sees the head only.
- Cold start was a trap: the v20.1.2 entry says a first `at once` run took 557 s, 540.5 s in rank_anywhere polling for a
  helper that could never start (CHANGELOG.md:7). Fixed in that version; any new helper needs the same no-wait path.
- Hooks are not wired in the files read. The whisper hook is OFF until the owner pastes it (concert.py:4-5).
  /home/user/brain/.claude/settings.json wires only cave_hook.py on UserPromptSubmit (settings.json:331-337; cave at line
  336); prompt_brace.py is not referenced in that file. /root/.claude/settings.json has no UserPromptSubmit. What the
  owner's PC runs is NOT IN CONTEXT.
- skillOverrides and plugin skills: skill-shelf's docstring says "Public reports say plugin skills ignore skillOverrides"
  (install.py:22); the cloud honouring of repo overrides is "Not known" (install.py:27 region). Kill test:
  a Skill call that fails on a shelved name.
- Refusals: a shelved skill that a session needs is seen only as /name (install.py docstring).
- The GithubMaster skills kit says the lamp line helps: "a median run -32%" on 5 trials (skills_start.py:44). Too few to
  rely on; say so in the lace note.
- The brace matcher is a bag of words with a threshold of 2 (prompt_brace.py:16). A prompt like "the bug" (2 words)
  matches fix-bug; no false-positive rate exists. Brace steps are text the model follows, so a wrong brace costs
  attention, not just tokens.
- Ideas tried and dropped on evidence, as recorded in the repos: a usage-weighted skill ranker (find.py:98); asking
  words that favour self-describing skills (maestro.py:2395-2399); skill-finder's 1-22 fixed top-3 (concert.py:399-401,
  the 2026-10-24 change).
- Tool choice (Bash vs MCP) is not routed by any file read: NOT IN CONTEXT.
- Agent (subagent_type) choice by code: no matcher found. route.allowance and subagent_start.py act after the choice
  is made (subagent_start.py:171-185 picks hook text by agent type, not the agent).

## Gaps for the lace

1. Skill choice from a prompt, 0 model tokens, winner only. Today: triage (regex) plus whisper (words + meaning) print
   1-22 names; the model still reads the sheet. Idea: run triage then `whisper --stdin --no-ledger` in a UserPromptSubmit
   hook and inject one line `WHISPER ... NEXT STEP` with the top-1 only when the top-1 margin over top-2 passes a
   threshold measured on the probe files (skill-maestro/skills/skill-maestro/probes_*.tsv, evals/). Evidence needed: the
   top-1 precision at each margin, measured with `maestro.py eval` (dial M-rows; not run here).
2. Brace choice without bag-of-words. prompt_brace.py:16 uses a count >= 2. Idea: score with the same fuse() as
   meaning.py:607 (bge vectors or word ranks) and require margin, then inject the brace body. Needs a labelled set of
   prompt-to-brace pairs; none found in these repos.
3. Agent choice. No code picks a subagent type from the prompt. Idea: a table keyed by TRIAGE verdict and task words,
   written in the same shape as allowance.py, injected at SubagentStart is already possible, but the choice itself is
   missing. NOT IN CONTEXT whether the brain has an agent table; grep found none in the files read.
4. Tool choice. No code found in these repos. The brain's hooks (rtk_guard.py, session_guard.py) were not read: a
   separate reader should check them for tool routing.
5. Listing cost is an estimate. CHANGELOG.md:18 estimates 12,979 tokens per start at 4 chars/token. Idea: count the
   real listing with the Claude Code API token counter (not run here) before the lace trusts the number.
6. Accuracy of librarian find.py is unmeasured. Only the comment at find.py:97-98 (45 pairs, provisional). Idea: run
   find.py over the probe files used by skill-maestro (probes_real.tsv, probes_heldout.tsv in skill-finder) and record
   top-1/top-3 per ranker, so the fuse weights are chosen by numbers and not by comment.
7. Count drift: the librarian docstring (~2,500) and the GithubMaster README (~2,580) are stale against 4,731 on disk.
   The lace should read the count from the folder, not from prose.
8. One source of truth for "which skills are shelved": skillOverrides in settings.json (GithubMaster:437) is written
   by skills.shelf and read by Claude Code; nothing checks it against the listing at run time (skill-maestro listing.py
   check does this for its own file, listing.py:12-14).

## Surprises

- The librarian's "~2,500" is wrong by almost 2x against disk (4,731 SKILL.md).
- skill-maestro's two entries disagree on held-out top-1: 23/79 (CHANGELOG.md:8, v20.1.1, called "unchanged") and 25/79
  (CHANGELOG.md:11, v20.0.18). Not resolved here.
- The maestro's documented 9,000-token saving per SKIP (maestro.py:3551) has no measurement shown in the code read.
- The "standard library only" claim and the fastembed dependency sit in the same package (SKILL.md:14, meaning.py:5-7).
- No docs mirror path was found under /home/user (the brief's "docs mirror" is not a path I could locate); the Q-lines
  below cite the repos' own .md files.

Q| /home/user/skill-maestro/skills/skill-maestro/references/O1_RERANK_2026-10-22.md | The right skill is in the 40-pool 46 of 58 times but in the top 3 only 12-13 times.
Q| /home/user/skill-maestro/skills/skill-maestro/CHANGELOG.md | held-out maestro@1/@3/pool 23/36/66 of 79 against the finder's 18/26/58 and walk-forward 11/17/43 of 81 against 6/13/39
Q| /home/user/skill-maestro/skills/skill-maestro/CHANGELOG.md | Held-out with the fold: 25/79 top-1, 38/79 top-3, pool 66/79
Q| /home/user/skill-maestro/skills/skill-maestro/CHANGELOG.md | On the owner's library (817 skills seen, 738 name-only): ~12,979 tokens per session start (6.5%), against ~122,556 (61.3%) if every skill were described.
Q| /home/user/skill-maestro/skills/skill-maestro/CHANGELOG.md | The slow first run: `at once` took 557s, and a profile put 540.5 of its 545 seconds in meaning.py's `rank_anywhere`
Q| /home/user/skill-maestro/skills/skill-maestro/SKILL.md | FULL | open work: design, invent, explore, a vague card, a long task | the brief sheet (step 2) | ~400-600 tokens
Q| /home/user/skill-maestro/skills/skill-maestro/SKILL.md | Pure Python 3.10+, standard library only. Nothing leaves the machine; `--no-ledger` records nothing.
Q| /home/user/skill-maestro/skills/skill-maestro/references/FAIRNESS.md | The rule: a skill's chance of being picked depends on how well it fits the task, and on nothing else.
Q| <repo>/.claude/skills/README.md | Keep this set small: every listed skill costs context on every request.
Q| /home/user/brain/skill-library/librarian/SKILL.md | not load them, so they cost no tokens until one is read.
Q| /home/user/brain/CLAUDE.md | then follow its steps (the prompt hook injects them when they match).
Q| /home/user/maestro-companions/README.md | Seventy skills that go well with skill-maestro, chosen by evidence, not by theme
Q| /home/user/skill-maestro/README.md | v20 is the essentials only: 39 files, about 2.6 MB, most of it the cards
